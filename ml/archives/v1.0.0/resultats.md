# Résultats de l'évaluation

Généré par `evaluate.py`, modèle version 1.0.0. Test : **1 414 962 vols** d'octobre à décembre 2015, dont 16,1 % arrivés avec 15 min de retard ou plus.
Tous les réglages, la calibration et le seuil ont été fixés sur août-septembre, avant le test.

## Comparaison des modèles

| Modèle | ROC-AUC | AP | Précision | Rappel | F1 | Exactitude | Vols en alerte | Seuil |
|---|---|---|---|---|---|---|---|---|
| **LightGBM** (retenu) | 0,618 | 0,228 | 24,6 % | 26,1 % | 0,253 | 75,3 % | 17,0 % | 16,8 % |
| Régression logistique | 0,614 | 0,223 | 21,2 % | 58,2 % | 0,310 | 58,4 % | 44,2 % | 15,2 % |
| Random Forest | 0,611 | 0,217 | 25,6 % | 10,4 % | 0,148 | 80,7 % | 6,5 % | 16,6 % |
| Repère : alerte sur tous les vols | 0,500 | 0,161 | 16,1 % | 100,0 % | 0,277 | 16,1 % | 100,0 % | - |
| Repère : aucune alerte | 0,500 | 0,161 | - | 0,0 % | - | 83,9 % | 0,0 % | - |
| Repère : taux historique de l'heure seul | 0,586 | | | | | | | |

LightGBM a la meilleure AUC du jour 62 jours sur 92 face à Régression logistique et 73 jours sur 92 face à Random Forest.

## Matrice de confusion (LightGBM)

| | Prédit à l'heure | Prédit en retard |
|---|---|---|
| **À l'heure** | 1 006 093 | 181 447 |
| **En retard** | 168 101 | 59 321 |

## Classes de risque

| Classe | Risque prédit | Vols | Part | Risque moyen prédit | Retard observé |
|---|---|---|---|---|---|
| Faible | < 16,8 % | 1 174 194 | 83,0 % | 9,8 % | 14,3 % |
| Moyen | 16,8 % à 25 % | 197 932 | 14,0 % | 20,0 % | 23,3 % |
| Élevé | ≥ 25 % | 42 836 | 3,0 % | 28,5 % | 31,0 % |

## Résultats par mois

| Mois | Vols | ROC-AUC | Précision | Rappel | F1 | Risque prédit | Retard observé |
|---|---|---|---|---|---|---|---|
| Octobre | 482 878 | 0,648 | 22,0 % | 31,9 % | 0,260 | 12,0 % | 12,4 % |
| Novembre | 462 367 | 0,617 | 23,7 % | 24,7 % | 0,242 | 11,6 % | 15,3 % |
| Décembre | 469 717 | 0,602 | 28,4 % | 23,5 % | 0,257 | 11,8 % | 20,6 % |

## Choix du seuil

Seuil retenu : **16,8 %**, celui qui maximise le F1 sur la validation (0,340). Le F1 reste à moins de 0,005 de ce maximum entre 14,2 % et 19,0 % : le résultat ne dépend pas d'un réglage fin.

Effet d'autres seuils sur le test (pour information, non utilisé pour choisir) :

| Seuil | Vols en alerte | Précision | Rappel | F1 |
|---|---|---|---|---|
| 10,0 % | 55,8 % | 20,1 % | 69,6 % | 0,312 |
| 15,0 % | 23,8 % | 23,5 % | 34,9 % | 0,281 |
| **16,8 %** | 17,0 % | 24,6 % | 26,1 % | 0,253 |
| 20,0 % | 9,2 % | 26,8 % | 15,3 % | 0,195 |
| 25,0 % | 3,0 % | 31,0 % | 5,8 % | 0,098 |
| 30,0 % | 0,8 % | 37,0 % | 1,8 % | 0,033 |
| 40,0 % | 0,0 % | 42,5 % | 0,1 % | 0,001 |

## Importance des variables (SHAP)

| Variable | Effet moyen |
|---|---|
| Mois | 0,393 |
| Aéroport d'origine | 0,224 |
| Taux historique de l'heure | 0,202 |
| Aéroport de destination | 0,193 |
| Heure prévue | 0,186 |
| Compagnie | 0,158 |
| Jour de la semaine | 0,134 |
| Durée prévue | 0,113 |
| Distance | 0,084 |
| Taux historique de la route | 0,047 |
| Taux historique de l'origine | 0,042 |
| Moment de la journée | 0,007 |

## Figures

- `figures/roc.png` : courbes ROC des trois modèles
- `figures/precision_rappel.png` : courbes précision-rappel
- `figures/matrices_confusion.png` : matrices de confusion
- `figures/choix_seuil.png` : choix du seuil sur la validation
- `figures/calibration.png` : risque prédit et retard observé
- `figures/importance_shap.png` : importance des variables
- `figures/shap_detail.png` : effet de chaque variable, vol par vol
