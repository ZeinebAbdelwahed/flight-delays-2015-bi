# Résultats de l'évaluation

Généré par `evaluate.py`, modèle version 1.2.0. Test : **1 414 962 vols** d'octobre à décembre 2015, dont 16,1 % arrivés avec 15 min de retard ou plus.
Réglages, calibration et seuil sont fixés sans utiliser octobre-décembre. Le modèle a toutefois connu trois versions : voir « Versions successives ».

## Comparaison des modèles

| Modèle | ROC-AUC | AP | Précision | Rappel | F1 | Exactitude | Vols en alerte | Seuil |
|---|---|---|---|---|---|---|---|---|
| **LightGBM** (retenu) | 0,632 | 0,239 | 22,7 % | 52,8 % | 0,317 | 63,5 % | 37,4 % | 16,7 % |
| Random Forest | 0,623 | 0,230 | 22,4 % | 49,9 % | 0,309 | 64,1 % | 35,9 % | 17,2 % |
| Régression logistique | 0,614 | 0,222 | 21,6 % | 53,2 % | 0,307 | 61,4 % | 39,6 % | 16,2 % |
| Repère : alerte sur tous les vols | 0,500 | 0,161 | 16,1 % | 100,0 % | 0,277 | 16,1 % | 100,0 % | - |
| Repère : aucune alerte | 0,500 | 0,161 | - | 0,0 % | - | 83,9 % | 0,0 % | - |
| Repère : taux historique de l'heure seul | 0,586 | | | | | | | |

LightGBM a la meilleure AUC du jour 88 jours sur 92 face à Régression logistique et 84 jours sur 92 face à Random Forest.

## Matrice de confusion (LightGBM)

| | Prédit à l'heure | Prédit en retard |
|---|---|---|
| **À l'heure** | 778 340 | 409 200 |
| **En retard** | 107 394 | 120 028 |

## Classes de risque

| Classe | Risque prédit | Vols | Part | Risque moyen prédit | Retard observé |
|---|---|---|---|---|---|
| Faible | < 16,7 % | 885 734 | 62,6 % | 10,6 % | 12,1 % |
| Moyen | 16,7 % à 25 % | 393 795 | 27,8 % | 20,3 % | 20,7 % |
| Élevé | ≥ 25 % | 135 433 | 9,6 % | 29,3 % | 28,5 % |

## Résultats par mois

| Mois | Vols | ROC-AUC | Précision | Rappel | F1 | Risque prédit | Retard observé |
|---|---|---|---|---|---|---|---|
| Octobre | 482 878 | 0,643 | 18,4 % | 53,9 % | 0,274 | 14,9 % | 12,4 % |
| Novembre | 462 367 | 0,632 | 21,5 % | 53,2 % | 0,306 | 15,1 % | 15,3 % |
| Décembre | 469 717 | 0,624 | 28,1 % | 51,8 % | 0,364 | 15,2 % | 20,6 % |

## Choix du seuil

Seuil retenu : **16,7 %**, celui qui maximise le F1 sur la validation (0,338). Le F1 reste à moins de 0,005 de ce maximum entre 14,4 % et 19,3 % : le résultat ne dépend pas d'un réglage fin.

Effet d'autres seuils sur le test (pour information, non utilisé pour choisir) :

| Seuil | Vols en alerte | Précision | Rappel | F1 |
|---|---|---|---|---|
| 10,0 % | 73,0 % | 18,7 % | 85,2 % | 0,307 |
| 15,0 % | 45,8 % | 21,6 % | 61,6 % | 0,320 |
| **16,7 %** | 37,4 % | 22,7 % | 52,8 % | 0,317 |
| 20,0 % | 23,5 % | 24,9 % | 36,4 % | 0,295 |
| 25,0 % | 9,6 % | 28,5 % | 17,0 % | 0,213 |
| 30,0 % | 3,0 % | 33,0 % | 6,2 % | 0,105 |
| 40,0 % | 0,2 % | 42,1 % | 0,5 % | 0,010 |

## Importance des variables (SHAP)

| Variable | Effet moyen |
|---|---|
| Taux historique de l'heure | 0,274 |
| Taux historique de la route | 0,209 |
| Compagnie | 0,154 |
| Heure prévue | 0,125 |
| Aéroport de destination | 0,118 |
| Durée prévue | 0,111 |
| Distance | 0,105 |
| Aéroport d'origine | 0,101 |
| Jour de la semaine | 0,091 |
| Moment de la journée | 0,009 |
| Taux historique de l'origine | 0,004 |

## Pourquoi le mois a été retiré du modèle

Une première version (1.0.0) utilisait le mois. Octobre, novembre et décembre sont absents de l'entraînement : le modèle les traitait comme septembre, le mois le plus calme, et sous-estimait le risque.

Validation glissante dans la seule période janvier-septembre (LightGBM, moyenne de 4 plis) :

| Variante | ROC-AUC | F1 au seuil du pli précédent | Écart moyen entre risque prédit et retard observé |
|---|---|---|---|
| avec le mois | 0,659 | 0,381 | 3,7 points |
| sans le mois | 0,652 | 0,377 | 2,1 points |
| mois neutralisé | 0,653 | 0,377 | 2,1 points |

Le mois aide un peu à classer les vols, mais rend le niveau de risque instable. Or le seuil d'alerte et les classes de risque dépendent de ce niveau.

## Calcul des taux historiques

Dans les versions 1.0.0 et 1.1.0, un vol d'entraînement recevait le taux des autres mois. Pour un même aéroport, ce taux variait donc selon le mois exclu : il trahissait le mois et son effet était inversé (taux élevé = risque plus faible). La version 1.2.0 utilise un seul taux par groupe, calculé sur toute la période d'entraînement et lissé.

Validation glissante sur janvier-septembre :

| Méthode | ROC-AUC | Corrélation entre le taux d'origine et son effet (attendue positive) |
|---|---|---|
| autres mois | 0,652 | -0,92 |
| période entière | 0,653 | 0,48 |
| sans taux | 0,654 | - |

Les taux historiques n'améliorent pas l'AUC : LightGBM apprend déjà ces écarts à partir des aéroports et de l'heure.

## Versions successives

Résultats de LightGBM sur le test :

| Version | ROC-AUC | Précision | Rappel | F1 | Vols en alerte |
|---|---|---|---|---|---|
| 1.0.0 : avec le mois | 0,618 | 24,6 % | 26,1 % | 0,253 | 17,0 % |
| 1.1.0 : sans le mois | 0,629 | 22,2 % | 55,3 % | 0,317 | 40,0 % |
| **1.2.0 : taux uniques (retenue)** | 0,632 | 22,7 % | 52,8 % | 0,317 | 37,4 % |

**Limite à signaler :** les deux corrections ont été décidées après avoir vu les résultats de test des versions précédentes. Chacune repose sur une vérification faite dans la seule période janvier-septembre, mais le test n'est plus parfaitement vierge et peut être légèrement optimiste.

## Figures

- `figures/roc.png` : courbes ROC des trois modèles
- `figures/precision_rappel.png` : courbes précision-rappel
- `figures/matrices_confusion.png` : matrices de confusion
- `figures/choix_seuil.png` : choix du seuil sur la validation
- `figures/calibration.png` : risque prédit et retard observé
- `figures/risque_par_mois.png` : niveau de risque par mois, avec et sans la variable mois
- `figures/importance_shap.png` : importance des variables
- `figures/shap_detail.png` : sens de l'effet des variables numériques, vol par vol
