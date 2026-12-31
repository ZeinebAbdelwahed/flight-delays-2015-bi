"""Contrôles anti-fuite. Lancer : python test_features.py"""
import numpy as np, pandas as pd
import extract, features as f

def fake(n=4000, seed=0):
    g = np.random.default_rng(seed)
    return pd.DataFrame(dict(month=g.integers(1, 4, n), hour=g.integers(0, 24, n), origin_key=g.integers(1, 6, n), dest_key=g.integers(1, 6, n), target=g.integers(0, 2, n)))

def test_forbidden_columns_never_read():
    select = extract.SQL.split("FROM")[0]
    assert not [x for x in f.FORBIDDEN if x in select] and not set(f.ALLOWED) & set(f.FORBIDDEN)

def test_train_rate_ignores_own_month():
    d = fake(); a = f.HistoricalRates().fit(d).transform_other_months(d)
    e = d.copy(); e.loc[e.month == 2, "target"] = 1 - e.loc[e.month == 2, "target"]; b = f.HistoricalRates().fit(e).transform_other_months(e)
    x = (d.month == 2).to_numpy()
    for k in a: assert np.allclose(a[k][x], b[k][x]) and not np.allclose(a[k][~x], b[k][~x])

def test_rate_matches_hand_computation():
    d = fake(); r = f.HistoricalRates().fit(d).transform_other_months(d)["rate_origin"]; i = 7
    o = d[(d.month != d.month[i])]; g = o[o.origin_key == d.origin_key[i]]
    assert abs(r[i] - (g.target.sum() + f.SMOOTHING * o.target.mean()) / (len(g) + f.SMOOTHING)) < 1e-6

def test_rates_never_use_test_flights():
    d = fake(); past, future = d[d.month < 3], d[d.month == 3]; r = f.HistoricalRates().fit(past); a = r.transform(future)
    b = r.transform(future.assign(target=1 - future.target))
    g = past[past.hour == future.hour.iloc[0]]; hand = (g.target.sum() + f.SMOOTHING * past.target.mean()) / (len(g) + f.SMOOTHING)
    assert all(np.array_equal(a[k], b[k]) for k in a) and abs(a["rate_hour"][0] - hand) < 1e-6

def test_undo_weight():
    p = np.array([.1, .3]); w = 4; q = w * p / (w * p + 1 - p); assert np.allclose(f.undo_weight(q, w), p)

if __name__ == "__main__":
    for n, t in list(globals().items()):
        if n.startswith("test_"): t(); print("ok", n)
