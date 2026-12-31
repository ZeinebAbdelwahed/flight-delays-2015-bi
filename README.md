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

## Démo en ligne

- [Application Streamlit](https://flight-delays-2015-bi-6sujzx9knvnrtxtr2zmjjx.streamlit.app/) : prédiction du risque de retard, tableau de bord et rapport Power BI intégré. Après une période sans visite, elle peut demander un clic pour se réveiller.
- [Dashboard Power BI complet](https://app.powerbi.com/view?r=eyJrIjoiNTYyNzBmOTQtZWQwYS00NDUzLThkMDctZWNiYTQ3ZjNiNTQ2IiwidCI6ImE2MmVlN2M0LWVkMmQtNDk5MS1iNGI4LTMxMjBlODMzM2UxMSJ9) : les 7 pages, à parcourir avec les boutons en haut du rapport.

## Tableau de bord

Captures sans filtre, année 2015 entière, sauf la dernière page (octobre à décembre).

### Général

Vue d'ensemble du trafic, de la ponctualité et des causes de retard.

![Page Général](captures_rapport/1_general.png)

### Compagnies

Comparaison des 14 compagnies.

![Page Compagnies](captures_rapport/2_compagnies.png)

### Diagnostic

Tranches de retard, heures, aéroports et facteurs de retard.

![Page Diagnostic](captures_rapport/3_diagnostic.png)

### Retards

Minutes de retard par cause, mois, compagnie et moment de la journée.

![Page Retards](captures_rapport/4_retards.png)

### Annulations

Motifs, mois, compagnies, aéroports et jours.

![Page Annulations](captures_rapport/5_annulations.png)

### Routes

Routes les plus en retard et les plus fréquentées, effet de la distance.

![Page Routes](captures_rapport/6_routes.png)

### Risque de retard

Prédictions du modèle comparées au retard observé, octobre à décembre.

![Page Risque de retard](captures_rapport/7_risque_de_retard.png)

## Application en ligne

Une application Streamlit reprend l'essentiel, sans MySQL ni Power BI.

![Onglet Prédiction](captures_rapport/8_app_prediction.png)

![Onglet Tableau de bord](captures_rapport/9_app_tableau_de_bord.png)

## Organisation des dossiers

| Dossier ou fichier | Contenu |
|---|---|
| `Flights_Performance.pbip` | projet Power BI, à ouvrir avec Power BI Desktop |
| `Flights_Performance.Report/` | pages et visuels du rapport (format PBIR) |
| `Flights_Performance.SemanticModel/` | modèle : tables, relations et mesures DAX (format TMDL) |
| `captures_rapport/` | captures des 7 pages |
| `tools/` | scripts qui génèrent les pages et le modèle, et contrôlent le projet |
| `deploy/` | application en ligne Streamlit : prédiction du risque et tableau de bord ([mode d'emploi](deploy/README.md)) |
| `ml/` | module de machine learning : scripts, tests, figures et résultats |
| `ml/README.md` | démarche CRISP-DM, choix, limites et mode d'emploi détaillé |
| `ml/resultats.md` | évaluation complète des modèles |
| `ml/archives/` | résultats des versions précédentes du modèle |

Les données, les modèles entraînés et les fichiers `.pbix` ne sont pas dans ce dépôt, sauf le modèle final et les petits résumés utilisés par l'application en ligne. Les jobs Talend n'y sont pas encore.

## Lancer le projet

Prérequis : Python 3.13 et MySQL démarré, avec la base `flights_dw` déjà chargée par Talend.

```bash
cd ml
pip install -r requirements.txt
copy .env.example .env        # puis compléter les mots de passe dans .env
python run_pipeline.py        # extraction, entraînement, évaluation (environ 17 min)
python integrate.py           # écrit les prédictions dans MySQL
```

Pour le tableau de bord :

1. Ouvrir `Flights_Performance.pbip` dans Power BI Desktop. Le connecteur MySQL (Connector/NET) doit être installé.
2. Cliquer sur **Actualiser** : le projet ne contient pas les données. Il se connecte à `localhost:3306`, base `flights_dw`.
3. Saisir un compte MySQL en lecture seule quand Power BI le demande.

Aucun mot de passe n'est dans le dépôt. Ceux des scripts se placent dans `ml/.env`, qui n'est jamais versionné ; Power BI garde le sien sur le poste.

## Limite principale

Le modèle ne connaît ni la météo ni l'état du trafic. Il classe bien les vols par niveau de risque, mais environ 3 alertes sur 4 sont fausses. Les autres limites sont décrites dans [`ml/README.md`](ml/README.md).
