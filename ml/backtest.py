"""Validation glissante dans la période d'entraînement : comment traiter le mois, jamais vu en test ?
Usage : python backtest.py lgbm|logreg  -> data/backtest_<modele>.csv. N'utilise que janvier-septembre.

Pour chaque pli, on apprend sur le passé et on prédit les deux mois suivants. Le seuil (F1 maximal) est choisi sur un pli puis
appliqué au pli suivant, comme entre validation et test."""
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_recall_curve, roc_auc_score
import config as c, models as m
from features import ALLOWED, HistoricalRates, matrix

FOLDS = [([1, 2, 3, 4], [5, 6]), ([1, 2, 3, 4, 5], [6, 7]), ([1, 2, 3, 4, 5, 6], [7, 8]), ([1, 2, 3, 4, 5, 6, 7], [8, 9])]
NO_MONTH = [f for f in ALLOWED if f != "month"]

def neutral(k, x, months):
    """Moyenne des prédictions comme si le vol avait lieu dans chacun des mois appris."""
    return np.mean([k.predict(x.assign(month=np.int8(i))) for i in months], axis=0)

if __name__ == "__main__":
    name = sys.argv[1]; df = pd.read_parquet(c.DATA / "flights.parquet", filters=[("month", "in", c.TRAIN_MONTHS)]); g = np.random.default_rng(c.SEED); out, last = [], {}
    for fold, (fit, val) in enumerate(FOLDS, 1):
        d = df[df.month.isin(fit)]; r = HistoricalRates().fit(d); y = d.target.to_numpy(); i = m.stratified(y, 600_000); d = d.iloc[i]; x, y = matrix(d, r.transform_other_months(d)), y[i]
        v = df[df.month.isin(val)].sample(300_000, random_state=c.SEED); xv, yv = matrix(v, r.transform(v)), v.target.to_numpy()
        make = (lambda f: m.Lgbm(f, rounds=300, num_threads=5)) if name == "lgbm" else m.logreg
        a, b = make(ALLOWED).fit(x, y), make(NO_MONTH).fit(x, y)
        for lab, p in (("avec le mois", a.predict(xv)), ("sans le mois", b.predict(xv)), ("mois neutralisé", neutral(a, xv, fit))):
            pr, re, th = precision_recall_curve(yv, p); f = 2 * pr * re / np.maximum(pr + re, 1e-12); t = th[np.argmax(f[:-1])]
            out.append(dict(modele=name, pli=fold, test=f"{val[0]}-{val[1]}", variante=lab, auc=roc_auc_score(yv, p), predit=p.mean(), observe=yv.mean(), f1_max=f.max(), f1_seuil_pli_precedent=f1_score(yv, p >= last[lab]) if lab in last else np.nan,
                            alertes=(p >= last[lab]).mean() if lab in last else np.nan)); last[lab] = t
    o = pd.DataFrame(out).round(4); o.to_csv(c.DATA / f"backtest_{name}.csv", index=False); print(o.to_string(index=False)); print(o.groupby("variante")[["auc", "f1_max", "f1_seuil_pli_precedent"]].mean().round(4))
