"""Étape 4 : les trois modèles. Chacun gère le déséquilibre ; predict() rend une vraie probabilité (poids annulé)."""
import numpy as np
import pandas as pd
import config as c
from features import FEATURES, CATEGORICAL, undo_weight

NAMES = {"logreg": "Régression logistique", "rf": "Random Forest", "lgbm": "LightGBM"}
LGBM = dict(objective="binary", metric="auc", learning_rate=0.08, num_leaves=63, min_data_in_leaf=1000, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1,
            lambda_l2=10.0, cat_smooth=50, cat_l2=50, max_bin=255, num_threads=c.N_JOBS, seed=c.SEED, verbosity=-1, deterministic=True, force_row_wise=True)

def stratified(y, n, seed=c.SEED):
    """Indices d'un échantillon de n vols avec la même part de retards."""
    if n >= len(y): return np.arange(len(y))
    g = np.random.default_rng(seed); out = [g.choice(np.flatnonzero(y == k), round(n * np.mean(y == k)), replace=False) for k in (0, 1)]
    return np.sort(np.concatenate(out))

class Sk:
    """Modèle scikit-learn, classes équilibrées (class_weight)."""
    def __init__(self, est, features=FEATURES): self.est, self.features = est, features
    def fit(self, x, y): self.w = float((y == 0).sum() / (y == 1).sum()); self.est.fit(x[self.features], y); return self
    def predict(self, x): 
        p = [self.est.predict_proba(x[self.features].iloc[i:i + 200_000])[:, 1] for i in range(0, len(x), 200_000)]
        return undo_weight(np.concatenate(p), self.w).astype("float32")

def logreg(features=FEATURES, C=0.1):
    from sklearn.compose import ColumnTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    cat = [f for f in features if f in CATEGORICAL + ["month", "day_of_week", "hour"]]; num = [f for f in features if f not in cat]
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", dtype="float32"), cat), ("num", StandardScaler(), num)])
    return Sk(make_pipeline(prep, LogisticRegression(C=C, class_weight="balanced", max_iter=300)), features)

def forest(features=FEATURES, trees=150, leaf=100, depth=None):
    from sklearn.ensemble import RandomForestClassifier
    return Sk(RandomForestClassifier(trees, min_samples_leaf=leaf, max_depth=depth, max_features=4, class_weight="balanced", n_jobs=c.N_JOBS, random_state=c.SEED), features)

class Lgbm:
    def __init__(self, features=FEATURES, rounds=1000, **params): self.features, self.rounds, self.params = features, rounds, {**LGBM, **params}
    def fit(self, x, y, valid=None):
        import lightgbm as lgb
        self.w = float((y == 0).sum() / (y == 1).sum()); cat = [f for f in CATEGORICAL if f in self.features]
        d = lgb.Dataset(x[self.features], y, categorical_feature=cat, params=dict(max_bin=255, min_data_in_leaf=self.params["min_data_in_leaf"])); kw = {}
        if valid: kw = dict(valid_sets=[d.create_valid(valid[0][self.features], valid[1])], callbacks=[lgb.early_stopping(50, verbose=False)])
        self.est = lgb.train({**self.params, "scale_pos_weight": self.w}, d, self.rounds, **kw)
        if valid: self.rounds = self.est.best_iteration
        return self
    def predict(self, x): return undo_weight(self.est.predict(x[self.features], num_threads=c.N_JOBS), self.w).astype("float32")
