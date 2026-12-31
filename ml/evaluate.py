"""Étape 5 : évaluation sur octobre-décembre (toute la période). Écrit figures/*.png, resultats.md et data/test_predictions.parquet."""
import json
import joblib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve, roc_auc_score, roc_curve
import config as c
from features import CATEGORICAL, FEATURES, LABELS, matrix
from models import NAMES
from threshold import calibrate, risk_class

NAVY, RED, ORANGE, GREY, BLUE = "#1F3A5F", "#C00000", "#E8742A", "#A6A6A6", "#4A90C2"
COLORS = {"lgbm": NAVY, "rf": ORANGE, "logreg": GREY}
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlecolor": NAVY, "axes.titlelocation": "left", "figure.dpi": 150})
fr = lambda v, n=3: f"{v:.{n}f}".replace(".", ","); pct = lambda v, n=1: f"{100 * v:.{n}f} %".replace(".", ","); num = lambda v: f"{int(v):,}".replace(",", " ")
def save(fig, name): fig.tight_layout(); fig.savefig(c.FIGURES / f"{name}.png"); plt.close(fig)

def scores(y, p, t):
    f = p >= t; tp, fp, fn = int((f & (y == 1)).sum()), int((f & (y == 0)).sum()), int((~f & (y == 1)).sum()); tn = len(y) - tp - fp - fn; P, R = tp / max(tp + fp, 1), tp / (tp + fn)
    return dict(precision=P, rappel=R, f1=2 * P * R / max(P + R, 1e-12), exactitude=(tp + tn) / len(y), alertes=f.mean(), tn=tn, fp=fp, fn=fn, tp=tp)

def main():
    dec = json.loads((c.MODELS / "decision.json").read_text(encoding="utf-8")); best = dec["best"]
    df = pd.read_parquet(c.DATA / "flights.parquet", filters=[("month", "in", c.TEST_MONTHS)]).reset_index(drop=True); y = df.target.to_numpy(); P, res = {}, {}
    for n in NAMES:
        b = joblib.load(c.MODELS / f"{n}.joblib"); x = matrix(df, b["rates"].transform(df)); P[n] = calibrate(b["model"].predict(x), dec[n])
        res[n] = dict(auc=roc_auc_score(y, P[n]), ap=average_precision_score(y, P[n]), brier=brier_score_loss(y, P[n]), **scores(y, P[n], dec[n]["threshold"])); print(n, {k: round(float(v), 4) for k, v in res[n].items()}, flush=True)
        if n == best: rates_auc = roc_auc_score(y, x["rate_hour"]); sample = x.sample(20_000, random_state=c.SEED); booster = b["model"].est
        del b
    p, d = P[best], dec[best]; t = d["threshold"]; base = y.mean(); cls = risk_class(p, d)
    df.assign(p=p, risk=cls)[["flight_id", "p", "risk", "target"]].to_parquet(c.DATA / "test_predictions.parquet", index=False)
    days = pd.DataFrame(dict(day=df.date_key, y=y, **{n: P[n] for n in NAMES})); per_day = np.array([[roc_auc_score(g.y, g[n]) for n in NAMES] for _, g in days.groupby("day")]); w = list(NAMES)
    wins = {n: int((per_day[:, w.index(best)] > per_day[:, w.index(n)]).sum()) for n in NAMES if n != best}
    # --- figures
    fig, ax = plt.subplots(figsize=(6, 5.2))
    for n in NAMES: a, b, _ = roc_curve(y, P[n]); ax.plot(a, b, color=COLORS[n], lw=2, label=f"{NAMES[n]} (AUC {fr(res[n]['auc'])})")
    ax.plot([0, 1], [0, 1], "--", color="#CCCCCC", lw=1, label="Hasard (AUC 0,500)"); ax.set(xlabel="Fausses alertes (part des vols sans retard)", ylabel="Rappel (part des retards détectés)", title="Courbe ROC, test octobre-décembre"); ax.legend(frameon=False); save(fig, "roc")
    fig, ax = plt.subplots(figsize=(6, 5.2))
    for n in NAMES: a, b, _ = precision_recall_curve(y, P[n]); ax.plot(b[::200], a[::200], color=COLORS[n], lw=2, label=f"{NAMES[n]} (AP {fr(res[n]['ap'])})")
    ax.axhline(base, ls="--", color="#CCCCCC", label=f"Hasard ({fr(base)})"); ax.set(xlabel="Rappel", ylabel="Précision", ylim=(0, .7), title="Précision et rappel, test octobre-décembre"); ax.legend(frameon=False); save(fig, "precision_rappel")
    fig, axs = plt.subplots(1, 3, figsize=(12, 4))
    for ax, n in zip(axs, NAMES):
        r = res[n]; m = np.array([[r["tn"], r["fp"]], [r["fn"], r["tp"]]]); s = m / m.sum(1, keepdims=True); ax.imshow(s, cmap="Blues", vmin=0, vmax=1)
        for i in (0, 1):
            for j in (0, 1): ax.text(j, i, f"{num(m[i, j])}\n{pct(s[i, j])}", ha="center", va="center", color="white" if s[i, j] > .55 else NAVY, fontsize=11)
        ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Prédit à l'heure", "Prédit en retard"], yticklabels=["À l'heure", "En retard"], title=NAMES[n]); ax.spines[:].set_visible(False); ax.tick_params(length=0)
    save(fig, "matrices_confusion")
    v = pd.read_parquet(c.DATA / f"val_{best}.parquet"); yv, q = v.target.to_numpy(), calibrate(v.p, d); g = np.arange(.05, .45, .005); s = [scores(yv, q, k) for k in g]; fig, ax = plt.subplots(figsize=(7, 4.6))
    for k, lab, col in (("precision", "Précision", ORANGE), ("rappel", "Rappel", BLUE), ("f1", "F1", NAVY)): ax.plot(g, [z[k] for z in s], color=col, lw=2, label=lab)
    ax.axvline(t, color=RED, ls="--", label=f"Seuil retenu : {pct(t)}"); ax.axvspan(*d["plateau"], color=RED, alpha=.08, label="F1 à moins de 0,005 du maximum"); ax.set(xlabel="Seuil de risque", title="Choix du seuil sur la validation (août-septembre)"); ax.legend(frameon=False); save(fig, "choix_seuil")
    fig, ax = plt.subplots(figsize=(5.6, 5.2)); cal = pd.DataFrame(dict(p=p, y=y)); cal["g"] = pd.qcut(cal.p, 20, duplicates="drop"); a = cal.groupby("g", observed=True).mean(); top = max(a.max()) * 1.08
    ax.plot([0, top], [0, top], "--", color="#CCCCCC", label="Prédiction parfaite"); ax.plot(a.p, a.y, "o-", color=NAVY, label="Vols groupés par tranche de 5 %"); ax.set(xlabel="Risque prédit", ylabel="Retards observés", title="Risque prédit et retard observé (test)"); ax.legend(frameon=False); save(fig, "calibration")
    import shap
    sv = booster.predict(sample[FEATURES], pred_contrib=True)[:, :-1]; imp = pd.Series(np.abs(sv).mean(0), [LABELS[f] for f in FEATURES]).sort_values(); fig, ax = plt.subplots(figsize=(7, 4.6)); ax.barh(imp.index, imp.values, color=NAVY)
    for i, z in enumerate(imp.values): ax.text(z, i, " " + fr(z, 2), va="center")
    ax.set(xlabel="Effet moyen sur le score (|SHAP|)", title="Quelles variables pèsent le plus ?"); save(fig, "importance_shap")
    cols = [i for i, k in enumerate(FEATURES) if k not in CATEGORICAL]; show = sample[[FEATURES[i] for i in cols]].rename(columns=LABELS).astype("float64")
    shap.summary_plot(sv[:, cols], show, show=False, plot_size=(8.5, 4.6), color_bar=False, cmap=matplotlib.colors.LinearSegmentedColormap.from_list("c", [BLUE, RED])); f = plt.gcf(); f.axes[0].set_title("Dans quel sens agit chaque variable ? (bleu : valeur basse, rouge : valeur haute)", fontsize=10); f.axes[0].set_xlabel("Effet sur le score (à droite : plus de risque)"); save(f, "shap_detail")
    old = json.loads((c.ML / "archives/v1.0.0/predit_par_mois.json").read_text(encoding="utf-8")); mm = df.assign(p=p).groupby("month")[["p", "target"]].mean(); fig, ax = plt.subplots(figsize=(6, 4.2)); names = ["Octobre", "Novembre", "Décembre"]
    for vals, col, lab, st in ((mm.target, RED, "Retard observé", "o-"), (mm.p, NAVY, "Risque prédit, sans le mois (retenu)", "o-"), (pd.Series(old), GREY, "Risque prédit, avec le mois (v1.0.0)", "o--")): ax.plot(names, vals.to_numpy() * 100, st, color=col, lw=2, label=lab)
    ax.set(ylim=(0, 25), ylabel="% des vols", title="Risque prédit et retard observé par mois (test)"); ax.legend(frameon=False, loc="lower left"); save(fig, "risque_par_mois")
    # --- tableau récapitulatif
    L = ["# Résultats de l'évaluation", "", f"Généré par `evaluate.py`, modèle version {c.MODEL_VERSION}. Test : **{num(len(y))} vols** d'octobre à décembre 2015, dont {pct(base)} arrivés avec 15 min de retard ou plus.",
         "Réglages, calibration et seuil sont fixés sans utiliser octobre-décembre. Le modèle a toutefois connu trois versions : voir « Versions successives ».", "", "## Comparaison des modèles", "",
         "| Modèle | ROC-AUC | AP | Précision | Rappel | F1 | Exactitude | Vols en alerte | Seuil |", "|---|---|---|---|---|---|---|---|---|"]
    for n in sorted(NAMES, key=lambda n: -res[n]["auc"]):
        r = res[n]; L.append(f"| {'**' + NAMES[n] + '** (retenu)' if n == best else NAMES[n]} | {fr(r['auc'])} | {fr(r['ap'])} | {pct(r['precision'])} | {pct(r['rappel'])} | {fr(r['f1'])} | {pct(r['exactitude'])} | {pct(r['alertes'])} | {pct(dec[n]['threshold'])} |")
    L += [f"| Repère : alerte sur tous les vols | 0,500 | {fr(base)} | {pct(base)} | 100,0 % | {fr(2 * base / (1 + base))} | {pct(base)} | 100,0 % | - |", f"| Repère : aucune alerte | 0,500 | {fr(base)} | - | 0,0 % | - | {pct(1 - base)} | 0,0 % | - |", f"| Repère : taux historique de l'heure seul | {fr(rates_auc)} | | | | | | | |", "",
          f"{NAMES[best]} a la meilleure AUC du jour " + " et ".join(f"{k} jours sur {len(per_day)} face à {NAMES[n]}" for n, k in wins.items()) + ".", "", f"## Matrice de confusion ({NAMES[best]})", "", "| | Prédit à l'heure | Prédit en retard |", "|---|---|---|"]
    r = res[best]; L += [f"| **À l'heure** | {num(r['tn'])} | {num(r['fp'])} |", f"| **En retard** | {num(r['fn'])} | {num(r['tp'])} |", "", "## Classes de risque", "", "| Classe | Risque prédit | Vols | Part | Risque moyen prédit | Retard observé |", "|---|---|---|---|---|---|"]
    for k, lab in (("Faible", f"< {pct(t)}"), ("Moyen", f"{pct(t)} à {pct(d['high'], 0)}"), ("Élevé", f"≥ {pct(d['high'], 0)}")): z = cls == k; L.append(f"| {k} | {lab} | {num(z.sum())} | {pct(z.mean())} | {pct(p[z].mean())} | {pct(y[z].mean())} |")
    L += ["", "## Résultats par mois", "", "| Mois | Vols | ROC-AUC | Précision | Rappel | F1 | Risque prédit | Retard observé |", "|---|---|---|---|---|---|---|---|"]
    for k, lab in ((10, "Octobre"), (11, "Novembre"), (12, "Décembre")): z = (df.month == k).to_numpy(); s = scores(y[z], p[z], t); L.append(f"| {lab} | {num(z.sum())} | {fr(roc_auc_score(y[z], p[z]))} | {pct(s['precision'])} | {pct(s['rappel'])} | {fr(s['f1'])} | {pct(p[z].mean())} | {pct(y[z].mean())} |")
    L += ["", "## Choix du seuil", "", f"Seuil retenu : **{pct(t)}**, celui qui maximise le F1 sur la validation ({fr(d['f1'])}). Le F1 reste à moins de 0,005 de ce maximum entre {pct(d['plateau'][0])} et {pct(d['plateau'][1])} : le résultat ne dépend pas d'un réglage fin.", "", "Effet d'autres seuils sur le test (pour information, non utilisé pour choisir) :", "", "| Seuil | Vols en alerte | Précision | Rappel | F1 |", "|---|---|---|---|---|"]
    for k in (.10, .15, t, .20, .25, .30, .40): s = scores(y, p, k); L.append(f"| {'**' + pct(k) + '**' if k == t else pct(k)} | {pct(s['alertes'])} | {pct(s['precision'])} | {pct(s['rappel'])} | {fr(s['f1'])} |")
    L += ["", "## Importance des variables (SHAP)", "", "| Variable | Effet moyen |", "|---|---|"] + [f"| {k} | {fr(z)} |" for k, z in imp[::-1].items()]
    v1 = json.loads((c.ML / "archives/v1.0.0/test_metrics.json").read_text(encoding="utf-8"))["lgbm"]; bt = pd.read_csv(c.DATA / "backtest_lgbm.csv"); bt["ecart"] = (bt.predit - bt.observe).abs(); bt = bt.groupby("variante").mean(numeric_only=True)
    L += ["", "## Pourquoi le mois a été retiré du modèle", "", "Une première version (1.0.0) utilisait le mois. Octobre, novembre et décembre sont absents de l'entraînement : le modèle les traitait comme septembre, le mois le plus calme, et sous-estimait le risque.", "",
          "Validation glissante dans la seule période janvier-septembre (LightGBM, moyenne de 4 plis) :", "", "| Variante | ROC-AUC | F1 au seuil du pli précédent | Écart moyen entre risque prédit et retard observé |", "|---|---|---|---|"]
    for k in ("avec le mois", "sans le mois", "mois neutralisé"): L.append(f"| {k} | {fr(bt.auc[k])} | {fr(bt.f1_seuil_pli_precedent[k])} | {fr(100 * bt.ecart[k], 1)} points |")
    L += ["", "Le mois aide un peu à classer les vols, mais rend le niveau de risque instable. Or le seuil d'alerte et les classes de risque dépendent de ce niveau.", "", "## Calcul des taux historiques", "",
          "Dans les versions 1.0.0 et 1.1.0, un vol d'entraînement recevait le taux des autres mois. Pour un même aéroport, ce taux variait donc selon le mois exclu : il trahissait le mois et son effet était inversé (taux élevé = risque plus faible). La version 1.2.0 utilise un seul taux par groupe, calculé sur toute la période d'entraînement et lissé.", "",
          "Validation glissante sur janvier-septembre :", "", "| Méthode | ROC-AUC | Corrélation entre le taux d'origine et son effet (attendue positive) |", "|---|---|---|"]
    bt = pd.read_csv(c.DATA / "backtest_taux.csv").groupby("variante").mean(numeric_only=True)
    for k in ("autres mois", "période entière", "sans taux"): L.append(f"| {k} | {fr(bt.auc[k])} | {'-' if np.isnan(bt.sens_origine[k]) else fr(bt.sens_origine[k], 2)} |")
    L += ["", "Les taux historiques n'améliorent pas l'AUC : LightGBM apprend déjà ces écarts à partir des aéroports et de l'heure.", "", "## Versions successives", "", "Résultats de LightGBM sur le test :", "", "| Version | ROC-AUC | Précision | Rappel | F1 | Vols en alerte |", "|---|---|---|---|---|---|"]
    v2 = json.loads((c.ML / "archives/v1.1.0/test_metrics.json").read_text(encoding="utf-8"))["lgbm"]
    for lab, r in (("1.0.0 : avec le mois", v1), ("1.1.0 : sans le mois", v2), (f"**{c.MODEL_VERSION} : taux uniques (retenue)**", res["lgbm"])): L.append(f"| {lab} | {fr(r['auc'])} | {pct(r['precision'])} | {pct(r['rappel'])} | {fr(r['f1'])} | {pct(r['alertes'])} |")
    L += ["", "**Limite à signaler :** les deux corrections ont été décidées après avoir vu les résultats de test des versions précédentes. Chacune repose sur une vérification faite dans la seule période janvier-septembre, mais le test n'est plus parfaitement vierge et peut être légèrement optimiste.", "", "## Figures", ""] + [f"- `figures/{k}.png` : {z}" for k, z in (("roc", "courbes ROC des trois modèles"), ("precision_rappel", "courbes précision-rappel"), ("matrices_confusion", "matrices de confusion"), ("choix_seuil", "choix du seuil sur la validation"), ("calibration", "risque prédit et retard observé"), ("risque_par_mois", "niveau de risque par mois, avec et sans la variable mois"), ("importance_shap", "importance des variables"), ("shap_detail", "sens de l'effet des variables numériques, vol par vol"))]
    (c.ML / "resultats.md").write_text("\n".join(L) + "\n", encoding="utf-8"); (c.MODELS / "test_metrics.json").write_text(json.dumps({n: {k: float(z) for k, z in r.items()} for n, r in res.items()}, indent=2), encoding="utf-8")

if __name__ == "__main__": main()
