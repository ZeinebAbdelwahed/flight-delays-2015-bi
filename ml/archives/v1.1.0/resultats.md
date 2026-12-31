# Résultats de l'évaluation

Généré par `evaluate.py`, modèle version 1.1.0. Test : **1 414 962 vols** d'octobre à décembre 2015, dont 16,1 % arrivés avec 15 min de retard ou plus.
Tous les réglages, la calibration et le seuil ont été fixés sur août-septembre, avant le test.

## Comparaison des modèles

| Modèle | ROC-AUC | AP | Précision | Rappel | F1 | Exactitude | Vols en alerte | Seuil |
|---|---|---|---|---|---|---|---|---|
| **LightGBM** (retenu) | 0,629 | 0,236 | 22,2 % | 55,3 % | 0,317 | 61,7 % | 40,0 % | 16,7 % |
| Random Forest | 0,620 | 0,227 | 21,8 % | 54,7 % | 0,311 | 61,1 % | 40,4 % | 16,6 % |
| Régression logistique | 0,614 | 0,223 | 21,1 % | 58,1 % | 0,310 | 58,4 % | 44,2 % | 15,4 % |
| Repère : alerte sur tous les vols | 0,500 | 0,161 | 16,1 % | 100,0 % | 0,277 | 16,1 % | 100,0 % | - |
| Repère : aucune alerte | 0,500 | 0,161 | - | 0,0 % | - | 83,9 % | 0,0 % | - |
| Repère : taux historique de l'heure seul | 0,586 | | | | | | | |

LightGBM a la meilleure AUC du jour 87 jours sur 92 face à Régression logistique et 88 jours sur 92 face à Random Forest.

## Matrice de confusion (LightGBM)

| | Prédit à l'heure | Prédit en retard |
|---|---|---|
| **À l'heure** | 747 317 | 440 223 |
| **En retard** | 101 706 | 125 716 |

## Classes de risque

| Classe | Risque prédit | Vols | Part | Risque moyen prédit | Retard observé |
|---|---|---|---|---|---|
| Faible | < 16,7 % | 849 023 | 60,0 % | 10,7 % | 12,0 % |
| Moyen | 16,7 % à 25 % | 413 213 | 29,2 % | 20,4 % | 20,2 % |
| Élevé | ≥ 25 % | 152 726 | 10,8 % | 29,2 % | 27,6 % |

## Résultats par mois

| Mois | Vols | ROC-AUC | Précision | Rappel | F1 | Risque prédit | Retard observé |
|---|---|---|---|---|---|---|---|
| Octobre | 482 878 | 0,639 | 17,8 % | 57,0 % | 0,271 | 15,5 % | 12,4 % |
| Novembre | 462 367 | 0,632 | 21,2 % | 55,8 % | 0,307 | 15,5 % | 15,3 % |
| Décembre | 469 717 | 0,624 | 27,8 % | 53,9 % | 0,367 | 15,5 % | 20,6 % |

## Choix du seuil

Seuil retenu : **16,7 %**, celui qui maximise le F1 sur la validation (0,335). Le F1 reste à moins de 0,005 de ce maximum entre 14,3 % et 19,1 % : le résultat ne dépend pas d'un réglage fin.

Effet d'autres seuils sur le test (pour information, non utilisé pour choisir) :

| Seuil | Vols en alerte | Précision | Rappel | F1 |
|---|---|---|---|---|
| 10,0 % | 74,8 % | 18,6 % | 86,3 % | 0,305 |
| 15,0 % | 48,1 % | 21,3 % | 63,7 % | 0,319 |
| **16,7 %** | 40,0 % | 22,2 % | 55,3 % | 0,317 |
| 20,0 % | 26,0 % | 24,2 % | 39,1 % | 0,299 |
| 25,0 % | 10,8 % | 27,6 % | 18,5 % | 0,222 |
| 30,0 % | 3,4 % | 31,7 % | 6,7 % | 0,111 |
| 40,0 % | 0,2 % | 40,1 % | 0,5 % | 0,010 |

## Importance des variables (SHAP)

| Variable | Effet moyen |
|---|---|
| Heure prévue | 0,289 |
| Aéroport d'origine | 0,273 |
| Aéroport de destination | 0,179 |
| Compagnie | 0,172 |
| Taux historique de l'heure | 0,132 |
| Taux historique de l'origine | 0,102 |
| Durée prévue | 0,089 |
| Jour de la semaine | 0,088 |
| Distance | 0,072 |
| Taux historique de la route | 0,050 |
| Moment de la journée | 0,009 |

## Pourquoi le mois a été retiré du modèle

Une première version (1.0.0) utilisait le mois. Octobre, novembre et décembre sont absents de l'entraînement : le modèle les traitait comme septembre, le mois le plus calme, et sous-estimait le risque.

Validation glissante dans la seule période janvier-septembre (LightGBM, moyenne de 4 plis) :

| Variante | ROC-AUC | F1 au seuil du pli précédent | Écart moyen entre risque prédit et retard observé |
|---|---|---|---|
| avec le mois | 0,659 | 0,381 | 3,7 points |
| sans le mois | 0,652 | 0,377 | 2,1 points |
| mois neutralisé | 0,653 | 0,377 | 2,1 points |

Le mois aide un peu à classer les vols, mais rend le niveau de risque instable. Or le seuil d'alerte et les classes de risque dépendent de ce niveau.

Effet sur le test (LightGBM) :

| Version | ROC-AUC | Précision | Rappel | F1 | Vols en alerte | Risque prédit moyen (observé : 16,1 %) |
|---|---|---|---|---|---|---|
| 1.0.0, avec le mois | 0,618 | 24,6 % | 26,1 % | 0,253 | 17,0 % | 11,8 % |
| 1.1.0, sans le mois | 0,629 | 22,2 % | 55,3 % | 0,317 | 40,0 % | 15,5 % |

**Limite à signaler :** cette décision a été prise après avoir vu les résultats de test de la version 1.0.0. Le test de la version 1.1.0 n'est donc plus parfaitement vierge et peut être légèrement optimiste.

## Figures

- `figures/roc.png` : courbes ROC des trois modèles
- `figures/precision_rappel.png` : courbes précision-rappel
- `figures/matrices_confusion.png` : matrices de confusion
- `figures/choix_seuil.png` : choix du seuil sur la validation
- `figures/calibration.png` : risque prédit et retard observé
- `figures/risque_par_mois.png` : niveau de risque par mois, avec et sans la variable mois
- `figures/importance_shap.png` : importance des variables
- `figures/shap_detail.png` : effet de chaque variable, vol par vol
