# Retards des vols aux États-Unis en 2015

Projet d'informatique décisionnelle et de machine learning sur les 5,8 millions de vols intérieurs programmés aux États-Unis en 2015.

## Objectif

1. **Comprendre** les retards et les annulations : quelles compagnies, quels aéroports, quand et pourquoi ?
2. **Prévoir**, avant le départ, le risque qu'un vol arrive avec 15 minutes de retard ou plus.

| Chiffre clé | Valeur |
|---|---|
| Vols programmés | 5 819 079 |
| Ponctualité (définition BTS, sur les vols programmés) | 79,9 % |
| Taux de retard, 15 min ou plus (définition BTS) | 18,3 % |
| Vols annulés | 89 884 (1,54 %) |
| Modèle retenu (LightGBM), ROC-AUC sur octobre-décembre | 0,632 |

## Architecture

```mermaid
flowchart LR
    A[Données des vols 2015] --> B[Talend<br/>chargement]
    B --> C[(MySQL / MariaDB<br/>flights_dw)]
    C --> D[Power BI<br/>tableau de bord]
    C --> E[Python<br/>machine learning]
    E -->|fact_delay_prediction| C
```

- **Talend** alimente l'entrepôt.
- **MySQL (MariaDB de XAMPP)** contient l'entrepôt `flights_dw`, en étoile. Les faits sont les vols opérés, les annulations, les causes de retard et les prédictions. Les dimensions sont la date, l'heure, la compagnie, l'aéroport, l'avion, le motif d'annulation et la cause de retard.
- **Python** entraîne le modèle et écrit ses prédictions dans l'entrepôt.
- **Power BI** lit l'entrepôt. Le tableau de bord compte 7 pages : Général, Compagnies, Diagnostic, Retards, Annulations, Routes et Risque de retard.

## Organisation des dossiers

| Dossier ou fichier | Contenu |
|---|---|
| `ml/` | module de machine learning : scripts, tests, figures et résultats |
| `ml/README.md` | démarche CRISP-DM, choix, limites et mode d'emploi détaillé |
| `ml/resultats.md` | évaluation complète des modèles |
| `ml/archives/` | résultats des versions précédentes du modèle |

Les données, les modèles entraînés, les jobs Talend et les fichiers Power BI ne sont pas dans ce dépôt.

## Lancer le projet

Prérequis : Python 3.13 et MySQL démarré, avec la base `flights_dw` déjà chargée par Talend.

```bash
cd ml
pip install -r requirements.txt
copy .env.example .env        # puis compléter les mots de passe dans .env
python run_pipeline.py        # extraction, entraînement, évaluation (environ 17 min)
python integrate.py           # écrit les prédictions dans MySQL
```

Il faut ensuite actualiser le rapport Power BI, connecté à `localhost:3306`, base `flights_dw`.

Les mots de passe se trouvent uniquement dans `ml/.env`, qui n'est jamais versionné.

## Limite principale

Le modèle ne connaît ni la météo ni l'état du trafic. Il classe bien les vols par niveau de risque, mais environ 3 alertes sur 4 sont fausses. Les autres limites sont décrites dans [`ml/README.md`](ml/README.md).
