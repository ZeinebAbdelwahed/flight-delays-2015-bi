# Application en ligne

Application Streamlit en trois onglets :

- **Prédiction** : choisir un vol et obtenir sa probabilité de retard (15 min ou plus) et sa classe de risque ;
- **Tableau de bord** : chiffres clés, ponctualité, causes, annulations, risque prédit et retard observé, avec filtres Compagnie et Mois ;
- **Dashboard Power BI** : le rapport complet publié sur le web, intégré dans la page. Son lien est la constante `POWERBI_URL` en haut de `app/app.py`.

Elle ne se connecte jamais à MySQL et n'a besoin d'aucun mot de passe : elle lit seulement `app/model/` et `app/data/`.

| Fichier | Rôle |
|---|---|
| `app/app.py` | l'application |
| `app/prediction.py` | calcul du risque, identique à celui de `ml/` |
| `app/requirements.txt` | bibliothèques, aux versions de l'entraînement |
| `app/model/` | modèle LightGBM 1.2.0 (8,3 Mo), taux historiques (55 Ko), réglages (1 Ko) |
| `app/data/` | 8 petits résumés Parquet (environ 107 Ko) |
| `export_modele.py` | recrée `app/model/` à partir de `ml/models/` |
| `export_resumes.py` | recrée `app/data/` à partir de MySQL (environ 30 s) |
| `verifier.py` | vérifie que les prédictions sont celles du pipeline |

À la racine du dépôt, `.streamlit/config.toml` contient les couleurs et `packages.txt` la bibliothèque système dont LightGBM a besoin sous Linux.

## Lancer en local

Depuis la racine du projet, avec Python 3.13 :

```bash
pip install -r deploy/app/requirements.txt
streamlit run deploy/app/app.py
```

L'application s'ouvre sur http://localhost:8501.

## Mettre à jour les données ou le modèle

Avec MySQL démarré et `ml/.env` renseigné :

```bash
python deploy/export_modele.py     # après un nouvel entraînement
python deploy/export_resumes.py    # après un nouveau chargement
python deploy/verifier.py
```

Un commit suivi d'un push suffit ensuite : l'application en ligne se met à jour toute seule.

## Déployer sur Streamlit Community Cloud

1. Aller sur https://share.streamlit.io et se connecter avec le compte GitHub propriétaire du dépôt.
2. Autoriser l'accès aux dépôts **privés** quand Streamlit le demande.
3. Cliquer sur **Create app**, puis choisir l'option indiquant que l'application existe déjà.
4. Remplir :
   - Repository : `ZeinebAbdelwahed/flight-delays-2015-bi`
   - Branch : `main`
   - Main file path : `deploy/app/app.py`
5. Dans **Advanced settings**, choisir **Python 3.13**. Laisser les secrets vides.
6. Cliquer sur **Deploy**. La première installation prend quelques minutes.

### Qui peut voir l'application ?

Comme le dépôt est privé, l'application est privée elle aussi : seules les personnes invitées par e-mail (bouton **Share**) peuvent l'ouvrir. On peut la rendre publique dans ses réglages de partage : le code reste alors privé, mais toute personne ayant le lien voit l'application. Une seule application privée est permise à la fois.

### Mémoire

L'application utilise moins de 200 Mo en local, mesurés sous Windows. Streamlit Cloud garantit environ 690 Mo.
