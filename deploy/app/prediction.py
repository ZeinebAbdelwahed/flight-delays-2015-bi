"""Calcul du risque de retard : mêmes étapes et mêmes types de nombres que ml/ (features.py, models.py, threshold.py)."""
import json
from pathlib import Path
import lightgbm as lgb
import numpy as np
import pandas as pd

MODEL = Path(__file__).resolve().parent / "model"
PERIODS = {"Nuit": 0, "Matin": 1, "Après-midi": 2, "Soirée": 3}
TYPES = dict(day_of_week="int8", hour="int8", period="int8", airline_key="int8", origin_key="int16", dest_key="int16", distance="int16", scheduled_time="float32",
             rate_route="float32", rate_origin="float32", rate_hour="float32")

class Predictor:
    def __init__(self, folder=MODEL):
        self.p = json.loads((folder / "parametres.json").read_text(encoding="utf-8"))
        self.model = lgb.Booster(model_str=(folder / "lgbm.txt").read_text(encoding="utf-8"))
        t = pd.read_parquet(folder / "taux_historiques.parquet")
        self.rates = {n: g.set_index("cle")["valeur"] for n, g in t.groupby("taux")}

    def features(self, d):
        """d : day_of_week, hour, period, airline_key, origin_key, dest_key, distance (miles), scheduled_time (min)."""
        x = d.copy()
        keys = dict(rate_route=x["origin_key"].astype("int32") * 1000 + x["dest_key"].astype("int32"), rate_origin=x["origin_key"], rate_hour=x["hour"])
        for n, k in keys.items(): x[n] = k.map(self.rates[n]).fillna(self.p["taux_par_defaut"][n])
        return x.astype(TYPES)[self.p["variables"]]

    def predict(self, d):
        """Rend (probabilité calibrée, classe de risque, variables utilisées)."""
        x = self.features(d); q = self.model.predict(x, num_threads=1 if len(x) < 1000 else 0).astype("float64")
        q = (q / (q + (1 - q) * self.p["poids"])).astype("float32")                        # annule la pondération des retards
        z = np.clip(np.asarray(q, "float64"), 1e-6, 1 - 1e-6)
        r = (1 / (1 + np.exp(-(self.p["a"] * np.log(z / (1 - z)) + self.p["b"])))).astype("float32")  # calibration
        return r, np.select([r >= self.p["seuil_eleve"], r >= self.p["seuil_moyen"]], ["Élevé", "Moyen"], "Faible"), x
