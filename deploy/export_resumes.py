"""Exporte une fois, depuis MySQL (compte en lecture seule), les petits résumés lus par l'application Streamlit.

Usage : python deploy/export_resumes.py     (MySQL démarré, ml/.env renseigné)
Les définitions sont celles du modèle Power BI : ponctualité et retards sur les vols PROGRAMMÉS (opérés + annulés)."""
import sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "ml"))
import config as c

OUT = ROOT / "app" / "data"
MONTH = "f.date_key DIV 100 MOD 100"  # date_key = AAAAMMJJ
SQL = {
    "compagnies": "SELECT airline_key, airline_code AS code, airline_name AS nom FROM dim_airline WHERE airline_key > 0",
    "aeroports": "SELECT airport_key, airport_code AS code, city AS ville, state AS etat FROM dim_airport WHERE airport_key > 0",
    "heures": "SELECT hour AS heure, MIN(period) AS moment FROM dim_time GROUP BY hour",
    "vols": f"""SELECT f.airline_key, {MONTH} AS mois, SUM(f.flight_count) AS operes, SUM(f.is_on_time = 1) AS a_l_heure, SUM(f.is_delayed_15 = 1) AS en_retard
                FROM fact_flight_performance f GROUP BY 1, 2""",
    "annulations": f"""SELECT f.airline_key, {MONTH} AS mois, r.cancel_reason_name AS motif, SUM(f.cancelled_count) AS annules
                       FROM fact_cancellations f JOIN dim_cancel_reason r USING (cancel_reason_key) GROUP BY 1, 2, 3""",
    "causes": f"""SELECT f.airline_key, {MONTH} AS mois, k.delay_cause_name AS cause, SUM(f.delay_minutes) AS minutes
                  FROM fact_delay_causes f JOIN dim_delay_cause k USING (delay_cause_key) GROUP BY 1, 2, 3""",
    "risque": f"""SELECT p.airline_key, p.date_key DIV 100 MOD 100 AS mois, CAST(p.risk_class AS CHAR) AS classe, COUNT(*) AS vols,
                         SUM(p.delay_probability) AS somme_risque, SUM(f.is_delayed_15 = 1) AS en_retard
                  FROM fact_delay_prediction p JOIN fact_flight_performance f USING (flight_id) GROUP BY 1, 2, 3""",
    "durees": """SELECT airline_key, origin_airport_key AS origin_key, dest_airport_key AS dest_key, distance, scheduled_time, COUNT(*) AS vols
                 FROM fact_flight_performance WHERE is_diverted = 0 AND scheduled_time IS NOT NULL GROUP BY 1, 2, 3, 4, 5""",
}
INTS = ["airline_key", "airport_key", "origin_key", "dest_key", "mois", "heure", "operes", "a_l_heure", "en_retard", "annules", "minutes", "vols", "distance", "scheduled_time"]

def read(name):
    t = time.time()
    with c.connect() as cn, cn.cursor() as cur:
        cur.execute(SQL[name]); d = pd.DataFrame(cur.fetchall(), columns=[x[0] for x in cur.description])
    print(f"  {name:<12}{len(d):>8,} lignes lues ({time.time() - t:.0f} s)", flush=True)
    return d.astype({k: "int64" for k in INTS if k in d})

def routes(d):
    """Une ligne par route et compagnie : distance la plus fréquente et durée prévue médiane."""
    k = ["airline_key", "origin_key", "dest_key"]
    d = d.sort_values(k + ["scheduled_time"]); cum = d.groupby(k)["vols"].cumsum(); total = d.groupby(k)["vols"].transform("sum")
    out = d[cum * 2 >= total].groupby(k)["scheduled_time"].first().rename("duree")
    dist = d.groupby(k + ["distance"])["vols"].sum().reset_index().sort_values("vols").groupby(k)["distance"].last()
    return pd.concat([dist, out, d.groupby(k)["vols"].sum()], axis=1).reset_index().astype("int32")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex: d = dict(zip(SQL, ex.map(read, SQL)))
    d["routes"] = routes(d.pop("durees"))
    d["risque"]["somme_risque"] = d["risque"]["somme_risque"].astype("float64")
    # totaux attendus : ceux du tableau de bord Power BI (validation.md)
    v, a = d["vols"], d["annulations"]
    assert (v.operes.sum(), a.annules.sum(), d["causes"].minutes.sum(), d["risque"].vols.sum()) == (5_729_195, 89_884, 62_651_867, 1_414_962)
    for n, x in d.items():
        x.to_parquet(OUT / f"{n}.parquet", index=False); print(f"  {n}.parquet : {len(x):,} lignes, {(OUT / f'{n}.parquet').stat().st_size / 1024:.1f} Ko")

if __name__ == "__main__": main()
