# Prédire le retard d'un vol avant son départ

Ce module estime, avant le départ, la probabilité qu'un vol arrive avec 15 minutes de retard ou plus (`is_delayed_15`). Il suit la démarche CRISP-DM. Les prédictions sont écrites dans MySQL (`fact_delay_prediction`) et affichées dans la page Power BI « Risque de retard ».

**Modèle retenu : LightGBM, version 1.2.0.** Sur 1 414 962 vols d'octobre à décembre 2015 :

| ROC-AUC | Précision | Rappel | F1 |
|---|---|---|---|
| 0,632 | 22,7 % | 52,8 % | 0,317 |

Les classes de risque correspondent bien à la réalité :

| Classe | Risque prédit | Part des vols | Risque moyen prédit | Retard observé |
|---|---|---|---|---|
| Faible | moins de 16,7 % | 62,6 % | 10,6 % | 12,1 % |
| Moyen | 16,7 à 25 % | 27,8 % | 20,3 % | 20,7 % |
| Élevé | 25 % et plus | 9,6 % | 29,3 % | 28,5 % |

Le modèle est utile pour classer les vols par niveau de risque. Il ne dit pas avec certitude si un vol donné sera en retard : environ 3 alertes sur 4 sont fausses. Tous les résultats sont dans [`resultats.md`](resultats.md).

## Relancer le module

Prérequis : Python 3.13, MySQL démarré dans XAMPP et la base `flights_dw` chargée.

```bash
cd ml
pip install -r requirements.txt
copy .env.example .env               # puis compléter les mots de passe
python run_pipeline.py               # extraction -> évaluation, n'écrit rien dans MySQL
python integrate.py                  # écrit fact_delay_prediction
```

- `python run_pipeline.py --depuis evaluate` reprend à une étape. `--integrer` ajoute l'écriture dans MySQL à la fin.
- Une relance complète a pris environ 17 minutes, avec 10 cœurs et 16 Go de mémoire. Elle redonne exactement les mêmes scores et le même `resultats.md` (vérifié le 31 décembre 2026). Il faut environ 3 minutes de plus pour `integrate.py`.
- `integrate.py` est relançable : il remplace la table entière, sans doublon.
- Ensuite, dans Power BI Desktop, clic droit sur la table `flights_dw fact_delay_prediction` puis **Actualiser les données**.

Deux comptes MySQL sont utilisés : `powerbi` (lecture seule) pour l'extraction, et un compte d'écriture pour `integrate.py` seulement. Leurs mots de passe restent dans `.env`, qui n'est pas versionné.

## Étapes

| CRISP-DM | Script | Rôle |
|---|---|---|
| Compréhension et préparation des données | `extract.py` | lit les vols opérés non déroutés, joints aux dimensions (5 714 008 vols) |
| Préparation des données | `features.py` | liste des variables autorisées, taux historiques |
| | `test_features.py` | vérifie l'absence de fuite de données |
| Modélisation | `models.py`, `tune.py` | définition des trois modèles, essais de réglages |
| | `backtest.py`, `backtest_rates.py` | validation glissante sur janvier-septembre |
| | `train.py` | entraînement (`logreg`, `rf` ou `lgbm`) |
| | `threshold.py` | choix du modèle, calibration et seuil |
| Évaluation | `evaluate.py` | mesures sur octobre-décembre, figures et `resultats.md` |
| Déploiement | `integrate.py` | écrit les prédictions dans MySQL |

`config.py` contient les paramètres communs. `tune.py` n'est pas relancé par `run_pipeline.py` : ses réglages sont déjà inscrits dans `models.py`. `archives/` garde les résultats des versions 1.0.0 et 1.1.0.

## Choix et justifications

**Variables.** Seules les informations connues avant le départ sont utilisées : jour de la semaine, heure prévue, moment de la journée, compagnie, aéroports d'origine et de destination, distance, durée prévue, et trois taux de retard historiques (route, aéroport d'origine, heure). Le retard au départ, les temps de roulage et de vol, les minutes par cause et `is_diverted` sont exclus, car ils ne sont connus qu'après. `is_diverted` sert uniquement à écarter les vols déroutés.

**Taux historiques.** Ils sont calculés sur la période d'entraînement seulement. Ils sont lissés : un groupe de moins de 100 vols est ramené vers la moyenne générale, pour ne pas se fier à quelques vols.

**Découpage chronologique.** L'entraînement couvre janvier à septembre, le test octobre à décembre. Un découpage au hasard aurait laissé le modèle apprendre sur des jours voisins de ceux du test. Août et septembre servent de validation interne pour les réglages, la calibration et le seuil. Le modèle final est ensuite réappris sur janvier-septembre.

**Le mois n'est pas utilisé.** Il était autorisé, mais octobre à décembre n'existent pas dans l'entraînement. Le modèle les traitait comme septembre, le mois le plus calme, et sous-estimait le risque.

**Déséquilibre.** Environ un vol sur cinq est en retard. Les retards sont pondérés pendant l'apprentissage, puis l'effet du poids est retiré pour obtenir de vraies probabilités, calibrées sur août-septembre.

**Échantillonnage.** La régression logistique et le Random Forest apprennent sur un échantillon stratifié de 1 million de vols, faute de mémoire. LightGBM utilise les 4 299 046 vols. Les trois modèles sont testés sur tous les vols d'octobre à décembre.

**Seuil d'alerte : 16,7 %.** Il maximise le F1 sur août-septembre, et le F1 change peu entre 14,4 % et 19,3 %. Il sépare aussi les classes Faible et Moyen. La limite de la classe Élevé, 25 %, correspond à un vol sur quatre en retard.

## Table `fact_delay_prediction`

Une ligne par vol de test.

| Colonne | Contenu |
|---|---|
| `flight_id` | clé primaire, identique à celle de `fact_flight_performance` |
| `date_key`, `scheduled_dep_time_key`, `airline_key`, `origin_airport_key`, `dest_airport_key` | clés des dimensions |
| `delay_probability` | risque prédit, entre 0 et 1 |
| `risk_class` | Faible, Moyen ou Élevé |
| `model_version`, `scored_at` | version du modèle, date du calcul |

- **Pas de clé étrangère.** Elle empêcherait Talend de vider et recharger les tables existantes. `integrate.py` contrôle lui-même que chaque clé existe.
- **Le retard réel n'est pas recopié.** Il reste dans `fact_flight_performance`, et Power BI le récupère par `flight_id`.
- Avant de remplacer la table, le script vérifie que les scores sont identiques à ceux de l'évaluation, ainsi que le nombre de lignes, les dates et les classes.
- Si Talend recharge les vols avec d'autres `flight_id`, il faut relancer `run_pipeline.py`, puis `integrate.py`.

## Limites

1. **Pouvoir de prédiction modeste.** Le modèle ne connaît ni la météo, ni l'état du trafic, ni le retard de l'avion sur le vol précédent.
2. **Pas de saison.** Le risque prédit reste proche de 15 % chaque mois, alors que le retard observé va de 12,4 % en octobre à 20,6 % en décembre. Une seule année de données ne permet pas d'apprendre la saison.
3. **Test légèrement optimiste.** Les versions 1.1.0 et 1.2.0 ont été décidées après avoir vu un premier résultat de test. Chaque correction a été vérifiée sur janvier-septembre seulement, mais le test n'est plus parfaitement vierge.
4. **Gain limité face à un modèle simple.** L'AUC de la régression logistique est de 0,614, contre 0,632 pour LightGBM.
