"""Étape 4 : entraînement. Usage : python train.py logreg|rf|lgbm

1. apprend sur janvier-juillet, prédit août-septembre (validation : nombre d'arbres, choix du seuil) ;
2. réapprend sur janvier-septembre avec les mêmes réglages et enregistre le modèle dans models/."""
import sys, time, json
import joblib
import pandas as pd
from sklearn.metrics import roc_auc_score
import config as c, models as m
from features import HistoricalRates, matrix

def data(df, months, sample):
    d = df[df.month.isin(months)]; r = HistoricalRates().fit(d); y = d.target.to_numpy()
    i = m.stratified(y, sample or len(y)); d = d.iloc[i]
    return r, matrix(d, r.transform(d)), y[i]

def main(name):
    t = time.time(); full = name == "lgbm"; sample = None if full else c.SAMPLE_ROWS
    df = pd.read_parquet(c.DATA / "flights.parquet", filters=[("month", "in", c.TRAIN_MONTHS)])
    make = {"logreg": m.logreg, "rf": m.forest, "lgbm": m.Lgbm}[name]
    r, x, y = data(df, c.FIT_MONTHS, sample); val = df[df.month.isin(c.VAL_MONTHS)]; xv, yv = matrix(val, r.transform(val)), val.target.to_numpy()
    k = make(); k.fit(x, y, (xv, yv)) if full else k.fit(x, y); p = k.predict(xv)
    pd.DataFrame(dict(flight_id=val.flight_id.to_numpy(), target=yv, p=p)).to_parquet(c.DATA / f"val_{name}.parquet", index=False)
    info = dict(model=name, version=c.MODEL_VERSION, auc_validation=round(float(roc_auc_score(yv, p)), 4), fit_rows=len(y)); print(info, flush=True)
    del x, y, xv, val
    r, x, y = data(df, c.TRAIN_MONTHS, sample); del df
    k = make(rounds=k.rounds) if full else make(); k.fit(x, y)
    info.update(train_rows=len(y), rounds=getattr(k, "rounds", None), pos_weight=round(k.w, 3), seconds=round(time.time() - t))
    joblib.dump(dict(model=k, rates=r, info=info), c.MODELS / f"{name}.joblib", compress=3)
    (c.MODELS / f"{name}.json").write_text(json.dumps(info, indent=2), encoding="utf-8"); print(info)

if __name__ == "__main__": main(sys.argv[1])
