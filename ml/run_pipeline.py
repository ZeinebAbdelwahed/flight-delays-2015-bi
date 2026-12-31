"""Relance le pipeline dans l'ordre et s'arrête à la première erreur.

python run_pipeline.py                      extraction -> évaluation (n'écrit rien dans MySQL)
python run_pipeline.py --depuis evaluate    reprend à une étape
python run_pipeline.py --integrer           ajoute l'écriture de fact_delay_prediction"""
import argparse, subprocess, sys, time
from pathlib import Path

STEPS = [("extract", ["extract.py"]), ("tests", ["test_features.py"]), ("backtest", ["backtest.py", "lgbm"]), ("backtest_taux", ["backtest_rates.py"]),
         ("train_logreg", ["train.py", "logreg"]), ("train_rf", ["train.py", "rf"]), ("train_lgbm", ["train.py", "lgbm"]),
         ("threshold", ["threshold.py"]), ("evaluate", ["evaluate.py"])]

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--depuis", choices=[n for n, _ in STEPS]); a.add_argument("--integrer", action="store_true"); a = a.parse_args()
    steps = STEPS[[n for n, _ in STEPS].index(a.depuis) if a.depuis else 0:] + ([("integrate", ["integrate.py"])] if a.integrer else [])
    for name, cmd in steps:
        t = time.time(); print(f"--- {name}", flush=True)
        if subprocess.run([sys.executable, "-W", "ignore", *cmd], cwd=Path(__file__).parent).returncode: sys.exit(f"Arrêt : échec de l'étape {name}")
        print(f"    terminé en {time.time() - t:.0f} s", flush=True)
