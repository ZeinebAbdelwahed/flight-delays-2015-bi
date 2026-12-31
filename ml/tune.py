"""Réglages sur la validation (août-septembre), sans jamais lire octobre-décembre.
Usage : python tune.py lgbm|sklearn  -> data/tuning_<groupe>.csv"""
import sys, time
import pandas as pd
from sklearn.metrics import roc_auc_score
import config as c, models as m
from features import ALLOWED, HistoricalRates, matrix

def load():
    df = pd.read_parquet(c.DATA / "flights.parquet", filters=[("month", "in", c.TRAIN_MONTHS)])
    fit, val = df[df.month.isin(c.FIT_MONTHS)], df[df.month.isin(c.VAL_MONTHS)]
    r = HistoricalRates().fit(fit); i = m.stratified(fit.target.to_numpy(), c.SAMPLE_ROWS)
    x = matrix(fit, r.transform_other_months(fit)).iloc[i]; y = fit.target.to_numpy()[i]
    return x, y, matrix(val, r.transform(val)), val.target.to_numpy(), val.month.to_numpy()

NO_MONTH = [f for f in ALLOWED if f != "month"]; NO_RATES = [f for f in ALLOWED if not f.startswith("rate_")]
GRID = {"lgbm": {"63 feuilles": lambda: m.Lgbm(ALLOWED), "15 feuilles": lambda: m.Lgbm(ALLOWED, num_leaves=15), "31 feuilles": lambda: m.Lgbm(ALLOWED, num_leaves=31), "255 feuilles": lambda: m.Lgbm(ALLOWED, num_leaves=255),
                 "31 feuilles, sans mois": lambda: m.Lgbm(NO_MONTH, num_leaves=31), "31 feuilles, sans taux historiques": lambda: m.Lgbm(NO_RATES, num_leaves=31)},
        "sklearn": {"LR C=0,1": lambda: m.logreg(ALLOWED), "LR C=0,01": lambda: m.logreg(ALLOWED, C=0.01), "LR C=0,1 sans mois": lambda: m.logreg(NO_MONTH),
                    "RF feuille 100": lambda: m.forest(ALLOWED, trees=60), "RF feuille 500": lambda: m.forest(ALLOWED, trees=60, leaf=500), "RF feuille 500 sans mois": lambda: m.forest(NO_MONTH, trees=60, leaf=500)}}

if __name__ == "__main__":
    g = sys.argv[1]; x, y, xv, yv, mv = load(); out = []
    for name, make in GRID[g].items():
        t = time.time(); k = make(); k.fit(x, y, (xv, yv)) if g == "lgbm" else k.fit(x, y); p = k.predict(xv)
        out.append(dict(essai=name, auc=roc_auc_score(yv, p), auc_aout=roc_auc_score(yv[mv == 8], p[mv == 8]), auc_sept=roc_auc_score(yv[mv == 9], p[mv == 9]),
                        predit=p.mean(), observe=yv.mean(), arbres=getattr(k, "rounds", ""), secondes=round(time.time() - t))); print(out[-1], flush=True)
    pd.DataFrame(out).to_csv(c.DATA / f"tuning_{g}.csv", index=False)
