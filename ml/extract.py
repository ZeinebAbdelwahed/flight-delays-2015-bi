"""Étape 1 : extraction depuis flights_dw (vols opérés, non déroutés) vers data/flights.parquet.

Seules les colonnes connues avant le départ et la cible sont lues : les colonnes interdites
ne quittent jamais la base. is_diverted sert uniquement de filtre."""
import time
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import config as c

SQL = """SELECT f.flight_id, f.date_key, d.month, d.day_of_week, t.hour, t.period, a.airline_key, o.airport_key, p.airport_key,
                f.distance, f.scheduled_time, f.is_delayed_15
         FROM fact_flight_performance f
         JOIN dim_date d ON d.date_key = f.date_key
         JOIN dim_time t ON t.time_key = f.scheduled_dep_time_key
         JOIN dim_airline a ON a.airline_key = f.airline_key
         JOIN dim_airport o ON o.airport_key = f.origin_airport_key
         JOIN dim_airport p ON p.airport_key = f.dest_airport_key
         WHERE f.flight_id >= %s AND f.flight_id < %s AND f.is_diverted = 0"""
COLS = ["flight_id", "date_key", "month", "day_of_week", "hour", "period", "airline_key", "origin_key", "dest_key",
        "distance", "scheduled_time", "target"]
TYPES = dict(flight_id="int32", date_key="int32", month="int8", day_of_week="int8", hour="int8", period="int8", airline_key="int8",
             origin_key="int16", dest_key="int16", distance="int16", scheduled_time="float32", target="int8")
PERIODS = {"Nuit": 0, "Matin": 1, "Après-midi": 2, "Soirée": 3}

def part(bounds):
    from pymysql.cursors import SSCursor
    chunks = []
    with c.connect(cursorclass=SSCursor) as cn, cn.cursor() as cur:
        cur.execute(SQL, bounds)
        while rows := cur.fetchmany(100_000):
            df = pd.DataFrame(rows, columns=COLS)
            df["period"] = df["period"].map(PERIODS)
            chunks.append(df.astype(TYPES))
    return pd.concat(chunks, ignore_index=True) if chunks else None

def main():
    t0 = time.time()
    with c.connect() as cn, cn.cursor() as cur:
        cur.execute("SELECT MIN(flight_id), MAX(flight_id) FROM fact_flight_performance"); lo, hi = cur.fetchone()
    step = (hi - lo) // 12 + 1
    ranges = [(x, x + step) for x in range(lo, hi + 1, step)]
    with ProcessPoolExecutor(3) as ex:
        df = pd.concat([p for p in ex.map(part, ranges) if p is not None], ignore_index=True)
    assert len(df) == c.EXPECTED_ROWS, f"{len(df)} lignes au lieu de {c.EXPECTED_ROWS}"
    assert df["flight_id"].is_unique and df.drop(columns="scheduled_time").notna().all().all()
    df = df.sort_values(["date_key", "flight_id"], ignore_index=True)
    df.to_parquet(c.DATA / "flights.parquet", index=False)
    print(f"{len(df):,} vols, {df.memory_usage().sum() / 1e6:.0f} Mo en mémoire, retard {df.target.mean():.4f}, {time.time() - t0:.0f} s")

if __name__ == "__main__":
    main()
