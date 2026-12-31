"""Étape 4 bis : décisions prises sur la validation (août-septembre) et figées dans models/decision.json AVANT le test.

- modèle retenu : meilleure AUC de validation ;
- calibration : p -> sigmoïde(a * logit(p) + b), ajustée par modèle (ne change pas le classement des vols) ;
- seuil d'alerte : F1 maximal ; - classe Élevé : risque calibré d'au moins 25 % (un vol sur quatre)."""
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
import config as c
from models import NAMES

HIGH = 0.25
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
def calibrate(p, d): return (1 / (1 + np.exp(-(d["a"] * logit(np.asarray(p, "float64")) + d["b"])))).astype("float32")
def risk_class(p, d): return np.select([p >= d["high"], p >= d["threshold"]], ["Élevé", "Moyen"], "Faible")

def main():
    out = {}
    for n in NAMES:
        v = pd.read_parquet(c.DATA / f"val_{n}.parquet"); y = v.target.to_numpy()
        lr = LogisticRegression(C=1e6).fit(logit(v.p.to_numpy("float64")).reshape(-1, 1), y)
        d = dict(a=float(lr.coef_[0, 0]), b=float(lr.intercept_[0])); q = calibrate(v.p, d)
        pr, re, th = precision_recall_curve(y, q); f1 = 2 * pr * re / np.maximum(pr + re, 1e-12); i = int(np.argmax(f1[:-1]))
        near = th[f1[:-1] >= f1[i] - 0.005]
        d.update(threshold=round(float(th[i]), 3), high=HIGH, auc=json.loads((c.MODELS / f"{n}.json").read_text(encoding="utf-8"))["auc_validation"],
                 f1=round(float(f1[i]), 3), plateau=[round(float(near.min()), 3), round(float(near.max()), 3)], alert_share=round(float((q >= th[i]).mean()), 3), high_share=round(float((q >= HIGH).mean()), 3))
        out[n] = d; print(n, d)
    out["best"] = max(NAMES, key=lambda n: out[n]["auc"]); print("retenu :", out["best"])
    (c.MODELS / "decision.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

if __name__ == "__main__": main()
