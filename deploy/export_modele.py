"""Copie le modèle final (LightGBM 1.2.0) et ses taux historiques dans deploy/app/model/.

ml/models/lgbm.joblib dépend du code de ml/ et garde les taux mois par mois (72 Mo en mémoire). On enregistre donc
le même modèle au format natif de LightGBM et les taux finaux dans un petit tableau. Les résultats sont identiques (deploy/verifier.py)."""
import json, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "ml"))
import config as c

OUT = ROOT / "app" / "model"

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    b = joblib.load(c.MODELS / "lgbm.joblib"); k, r = b["model"], b["rates"]
    d = json.loads((c.MODELS / "decision.json").read_text(encoding="utf-8"))
    assert b["info"]["version"] == c.MODEL_VERSION and d["best"] == "lgbm"
    k.est.save_model(str(OUT / "lgbm.txt"))
    prior = r.S.sum() / r.N.sum(); rows, default = [], {}
    for name in r.n:
        n, rate = r.n[name].sum(0), r._rate(r.s[name].sum(0), r.n[name].sum(0), prior); i = np.flatnonzero(n)
        rows.append(pd.DataFrame(dict(taux=name, cle=i.astype("int32"), valeur=rate[i])))
        default[name] = float(rate[np.flatnonzero(n == 0)[0]])  # groupe jamais vu : moyenne générale
    pd.concat(rows, ignore_index=True).to_parquet(OUT / "taux_historiques.parquet", index=False)
    p = dict(version=c.MODEL_VERSION, variables=k.features, poids=k.w, a=d["lgbm"]["a"], b=d["lgbm"]["b"], seuil_moyen=d["lgbm"]["threshold"],
             seuil_eleve=d["lgbm"]["high"], taux_par_defaut=default, retard_moyen=float(prior))
    (OUT / "parametres.json").write_text(json.dumps(p, indent=2, ensure_ascii=False), encoding="utf-8")
    for f in sorted(OUT.iterdir()): print(f"{f.name:<28}{f.stat().st_size / 1024:>9.1f} Ko")

if __name__ == "__main__": main()
