"""Étape 6 : écrit le risque prédit des vols de test dans la table MySQL fact_delay_prediction.

1. recalcule le risque avec le modèle figé et vérifie qu'il est identique à celui de l'évaluation ;
2. remplit une table provisoire, la contrôle, puis la met en service d'un seul coup (relançable sans doublon).

Seule fact_delay_prediction est créée ou remplacée ; les autres tables sont seulement lues.
Pas de clé étrangère : elle empêcherait Talend de vider et recharger les tables existantes. Les clés sont contrôlées ici."""
import json, time
from datetime import datetime
import joblib
import numpy as np
import pandas as pd
import config as c
from features import matrix
from threshold import calibrate, risk_class

TABLE, NEW = "fact_delay_prediction", "fact_delay_prediction_new"
DDL = f"""CREATE TABLE {NEW} (
  flight_id BIGINT NOT NULL,
  date_key INT NOT NULL,
  scheduled_dep_time_key SMALLINT NOT NULL,
  airline_key INT NOT NULL,
  origin_airport_key INT NOT NULL,
  dest_airport_key INT NOT NULL,
  delay_probability DECIMAL(9,8) NOT NULL COMMENT 'risque calibré d''arriver avec 15 min de retard ou plus',
  risk_class ENUM('Faible','Moyen','Élevé') NOT NULL,
  model_version VARCHAR(20) NOT NULL,
  scored_at DATETIME NOT NULL,
  PRIMARY KEY (flight_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Risque de retard prédit avant le départ (ml/integrate.py)'"""
DIMS = dict(date_key=("dim_date", "date_key"), scheduled_dep_time_key=("dim_time", "time_key"), airline_key=("dim_airline", "airline_key"),
            origin_airport_key=("dim_airport", "airport_key"), dest_airport_key=("dim_airport", "airport_key"))

def score():
    dec = json.loads((c.MODELS / "decision.json").read_text(encoding="utf-8")); best = dec["best"]; b = joblib.load(c.MODELS / f"{best}.joblib")
    assert b["info"]["version"] == c.MODEL_VERSION, f"modèle {b['info']['version']}, attendu {c.MODEL_VERSION} : relancer train.py"
    df = pd.read_parquet(c.DATA / "flights.parquet", filters=[("month", "in", c.TEST_MONTHS)])
    p = calibrate(b["model"].predict(matrix(df, b["rates"].transform(df))), dec[best]); out = pd.DataFrame(dict(flight_id=df.flight_id.to_numpy(), p=p, risk=risk_class(p, dec[best])))
    ref = pd.read_parquet(c.DATA / "test_predictions.parquet"); m = out.merge(ref, on="flight_id", suffixes=("", "_eval"), validate="one_to_one")
    assert len(m) == len(out) == len(ref) and np.abs(m.p - m.p_eval).max() < 1e-6 and (m.risk == m.risk_eval).all(), "scores différents de l'évaluation"
    return out.sort_values("flight_id")

def main():
    t0 = time.time(); d = score(); print(f"{len(d):,} vols scorés, identiques à l'évaluation ({time.time() - t0:.0f} s)", flush=True)
    one = lambda q, a=None: (cur.execute(q, a), cur.fetchone())[1]
    with c.connect(write=True) as cn, cn.cursor() as cur:
        cur.execute("CREATE TEMPORARY TABLE tmp_score (flight_id BIGINT PRIMARY KEY, p DECIMAL(9,8), risk VARCHAR(10)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4")
        rows = list(zip(d.flight_id.tolist(), d.p.round(8).tolist(), d.risk.tolist()))
        for i in range(0, len(rows), 20_000): cur.executemany("INSERT INTO tmp_score VALUES (%s, %s, %s)", rows[i:i + 20_000])
        cn.commit(); print(f"scores envoyés ({time.time() - t0:.0f} s)", flush=True)
        cur.execute(f"DROP TABLE IF EXISTS {NEW}"); cur.execute(DDL)
        cur.execute(f"""INSERT INTO {NEW} SELECT s.flight_id, f.date_key, f.scheduled_dep_time_key, f.airline_key, f.origin_airport_key, f.dest_airport_key, s.p, s.risk, %s, %s
                        FROM tmp_score s JOIN fact_flight_performance f ON f.flight_id = s.flight_id ORDER BY s.flight_id""", (c.MODEL_VERSION, datetime.now().replace(microsecond=0)))
        cn.commit(); print(f"table provisoire remplie ({time.time() - t0:.0f} s)", flush=True)
        cur.execute(f"ALTER TABLE {NEW} " + ", ".join(f"ADD KEY idx_{k} ({k})" for k in DIMS))
        # contrôles avant mise en service
        n, lo, hi, days = one(f"SELECT COUNT(*), MIN(date_key), MAX(date_key), COUNT(DISTINCT date_key) FROM {NEW}")
        assert n == len(d), f"{n} lignes au lieu de {len(d)}"
        assert lo // 100 % 100 == c.TEST_MONTHS[0] and hi // 100 % 100 == c.TEST_MONTHS[-1], (lo, hi)
        for k, (dim, pk) in DIMS.items(): assert one(f"SELECT COUNT(*) FROM (SELECT DISTINCT {k} k FROM {NEW}) x LEFT JOIN {dim} ON {pk} = k WHERE {pk} IS NULL")[0] == 0, f"clés {k} absentes de {dim}"
        cur.execute(f"SELECT risk_class, COUNT(*), AVG(delay_probability) FROM {NEW} GROUP BY risk_class"); db = {r: (k, float(a)) for r, k, a in cur.fetchall()}
        for r, g in d.groupby("risk"): assert db[r][0] == len(g) and abs(db[r][1] - g.p.astype("float64").mean()) < 1e-6, (r, db[r])
        # mise en service
        old = one("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = %s", (TABLE,))[0]
        cur.execute((f"RENAME TABLE {TABLE} TO {TABLE}_old, " if old else "RENAME TABLE ") + f"{NEW} TO {TABLE}")
        if old: cur.execute(f"DROP TABLE {TABLE}_old")
    print(f"{TABLE} : {n:,} vols, {days} jours ({lo} à {hi}), version {c.MODEL_VERSION} ({time.time() - t0:.0f} s)")
    for r in ("Faible", "Moyen", "Élevé"): print(f"  {r:<7}{db[r][0]:>9,} vols, risque moyen {db[r][1]:.4f}")

if __name__ == "__main__": main()
