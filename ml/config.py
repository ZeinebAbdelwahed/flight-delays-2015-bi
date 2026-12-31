"""Paramètres communs du pipeline."""
import os
from pathlib import Path
from dotenv import load_dotenv

ML = Path(__file__).resolve().parent
DATA, MODELS, FIGURES = ML / "data", ML / "models", ML / "figures"
for d in (DATA, MODELS, FIGURES): d.mkdir(exist_ok=True)
load_dotenv(ML / ".env")

MODEL_VERSION = "1.2.0"  # 1.0.0 : avec le mois ; 1.1.0 : sans le mois ; 1.2.0 : taux historiques uniques par groupe (voir archives/)
SEED = 42
N_JOBS = min(10, os.cpu_count() or 4)

# Découpage chronologique
FIT_MONTHS = list(range(1, 8))     # janvier-juillet : apprentissage pendant les réglages
VAL_MONTHS = [8, 9]                # août-septembre : réglages et choix du seuil
TRAIN_MONTHS = FIT_MONTHS + VAL_MONTHS
TEST_MONTHS = [10, 11, 12]         # jamais utilisés avant evaluate.py
# Échantillon stratifié pour les modèles gourmands en mémoire (LightGBM apprend sur tout)
SAMPLE_ROWS = 1_000_000
EXPECTED_ROWS = 5_714_008          # vols opérés non déroutés

def connect(write=False, **kw):
    """Compte en lecture seule par défaut ; write=True uniquement pour remplir fact_delay_prediction."""
    import pymysql
    k = "DB_WRITE_" if write else "DB_"
    return pymysql.connect(host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]), user=os.environ[k + "USER"],
                           password=os.environ[k + "PASSWORD"], database=os.environ["DB_NAME"], charset="utf8mb4", **kw)
