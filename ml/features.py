"""Étape 2 : variables. Liste blanche stricte et taux historiques sans fuite."""
import numpy as np
import pandas as pd

ALLOWED = ["month", "day_of_week", "hour", "period", "airline_key", "origin_key", "dest_key", "distance", "scheduled_time",
           "rate_route", "rate_origin", "rate_hour"]
# Le mois est autorisé, mais octobre-décembre n'existent pas dans l'entraînement : un modèle à arbres les traite comme septembre.
# Il est donc retiré du modèle (voir backtest.py et resultats.md).
FEATURES = [f for f in ALLOWED if f != "month"]
CATEGORICAL = ["period", "airline_key", "origin_key", "dest_key"]
FORBIDDEN = ["departure_delay", "arrival_delay", "taxi_out", "taxi_in", "air_time", "elapsed_time", "is_diverted", "is_on_time", "delay_minutes"]
LABELS = {"month": "Mois", "day_of_week": "Jour de la semaine", "hour": "Heure prévue", "period": "Moment de la journée", "airline_key": "Compagnie",
          "origin_key": "Aéroport d'origine", "dest_key": "Aéroport de destination", "distance": "Distance", "scheduled_time": "Durée prévue",
          "rate_route": "Taux historique de la route", "rate_origin": "Taux historique de l'origine", "rate_hour": "Taux historique de l'heure"}
SMOOTHING = 100  # un groupe de 100 vols pèse autant que la moyenne générale

def keys(df):
    return {"rate_route": df["origin_key"].to_numpy("int32") * 1000 + df["dest_key"].to_numpy("int32"),
            "rate_origin": df["origin_key"].to_numpy("int32"), "rate_hour": df["hour"].to_numpy("int32")}

class HistoricalRates:
    """Taux de retard par route, origine et heure, appris sur la période d'entraînement seulement, lissés vers la moyenne.

    transform()              : un seul taux par groupe, pour l'entraînement comme pour le test (méthode retenue).
    transform_other_months() : taux des autres mois. Écarté : pour un même aéroport il varie selon le mois exclu, donc il
                               trahit le mois et inverse le sens de l'effet (voir backtest_rates.py)."""
    def fit(self, df):
        self.months = sorted(int(m) for m in df["month"].unique()); y, m = df["target"].to_numpy("int64"), df["month"].to_numpy()
        self.n, self.s, self.N, self.S = {}, {}, np.bincount(m, minlength=13), np.bincount(m, weights=y, minlength=13)
        for name, k in keys(df).items():
            size = 1_000_000 if name == "rate_route" else 1000
            self.n[name] = np.stack([np.bincount(k[m == i], minlength=size) for i in self.months]).astype("float32")
            self.s[name] = np.stack([np.bincount(k[m == i], weights=y[m == i], minlength=size) for i in self.months]).astype("float32")
        return self
    def _rate(self, s, n, prior): return ((s + SMOOTHING * prior) / (n + SMOOTHING)).astype("float32")
    def transform(self, df):
        prior = self.S.sum() / self.N.sum()
        return {name: self._rate(self.s[name].sum(0), self.n[name].sum(0), prior)[k] for name, k in keys(df).items()}
    def transform_other_months(self, df):
        m, out = df["month"].to_numpy(), {}
        for name, k in keys(df).items():
            r = np.empty(len(df), "float32"); st, nt = self.s[name].sum(0), self.n[name].sum(0)
            for j, i in enumerate(self.months):
                prior = (self.S.sum() - self.S[i]) / (self.N.sum() - self.N[i]); x = m == i
                r[x] = self._rate(st - self.s[name][j], nt - self.n[name][j], prior)[k[x]]
            out[name] = r
        return out

def matrix(df, rates):
    x = df[[f for f in ALLOWED if not f.startswith("rate_")]].copy()
    x["scheduled_time"] = x["scheduled_time"].fillna(x["distance"] / 8 + 40).astype("float32")  # un seul vol concerné
    for name, r in rates.items(): x[name] = r
    x = x[ALLOWED]
    assert not set(x.columns) & set(FORBIDDEN) and x.notna().all().all()
    return x

def undo_weight(p, w):
    """Une classe positive pondérée par w multiplie la cote par w : on la redivise pour retrouver une vraie probabilité."""
    p = np.asarray(p, "float64"); return p / (p + (1 - p) * w)
