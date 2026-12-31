"""Validation glissante (janvier-septembre) : comment calculer les taux historiques des vols d'entraînement ?
- autres mois : chaque vol reçoit le taux des mois autres que le sien ; - période entière : un seul taux par groupe ; - sans taux.
Écrit data/backtest_taux.csv. "sens_origine" : corrélation entre le taux d'origine et son effet SHAP (attendue positive)."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import config as c, models as m
from backtest import FOLDS
from features import FEATURES, HistoricalRates, matrix

if __name__ == "__main__":
    df = pd.read_parquet(c.DATA / "flights.parquet", filters=[("month", "in", c.TRAIN_MONTHS)]); out = []
    for fold, (fit, val) in enumerate(FOLDS, 1):
        d = df[df.month.isin(fit)]; r = HistoricalRates().fit(d); y = d.target.to_numpy(); i = m.stratified(y, 600_000); d = d.iloc[i]; y = y[i]
        v = df[df.month.isin(val)].sample(300_000, random_state=c.SEED); xv, yv = matrix(v, r.transform(v)), v.target.to_numpy()
        for lab, rates, f in (("autres mois", r.transform_other_months(d), FEATURES), ("période entière", r.transform(d), FEATURES), ("sans taux", r.transform(d), [k for k in FEATURES if not k.startswith("rate_")])):
            k = m.Lgbm(f, rounds=300).fit(matrix(d, rates), y); p = k.predict(xv); s = np.nan
            if "rate_origin" in f: q = xv[f].iloc[:10_000]; s = np.corrcoef(q["rate_origin"], k.est.predict(q, pred_contrib=True)[:, f.index("rate_origin")])[0, 1]
            out.append(dict(pli=fold, variante=lab, auc=roc_auc_score(yv, p), ecart=abs(p.mean() - yv.mean()), sens_origine=s))
    o = pd.DataFrame(out).round(4); o.to_csv(c.DATA / "backtest_taux.csv", index=False); print(o.to_string(index=False)); print(o.groupby("variante").mean(numeric_only=True).round(4))
