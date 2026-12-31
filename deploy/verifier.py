"""Contrôles avant déploiement : l'application donne-t-elle les mêmes prédictions que le pipeline ?

Usage : python deploy/verifier.py     (nécessite ml/data/, donc un pipeline déjà lancé)"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "app"))
from prediction import Predictor

ml = ROOT.parent / "ml" / "data"
ref = pd.read_parquet(ml / "test_predictions.parquet")
d = pd.read_parquet(ml / "flights.parquet", filters=[("month", "in", [10, 11, 12])]).set_index("flight_id").loc[ref.flight_id].reset_index()
d["scheduled_time"] = d["scheduled_time"].fillna(d["distance"] / 8 + 40)
k = Predictor(); p, risk, _ = k.predict(d)
diff = np.abs(p - ref.p.to_numpy())
print(f"{len(d):,} vols de test : écart maximal {diff.max():.1e}, probabilités identiques {np.mean(diff == 0):.4%}, classes identiques {np.mean(risk == ref.risk.to_numpy()):.4%}")
i = np.sort(np.random.default_rng(42).choice(len(d), 5, replace=False))
one = [k.predict(d.iloc[[j]])[0][0] for j in i]  # un vol à la fois, comme dans l'application
print(pd.DataFrame(dict(flight_id=d.flight_id.iloc[i].values, pipeline=ref.p.iloc[i].values, application=one, classe_pipeline=ref.risk.iloc[i].values, classe_application=risk[i])).to_string(index=False))
assert diff.max() == 0 and (risk == ref.risk.to_numpy()).all() and np.array_equal(np.array(one), ref.p.iloc[i].to_numpy())
print("OK : prédictions identiques")
