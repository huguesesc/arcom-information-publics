# Deployment

The dashboard can be run locally (see the root README and `setup_windows.cmd`) or hosted on Streamlit Community Cloud. Survey microdata are not stored in Git: on a clean machine the app downloads the four pinned official files from data.gouv.fr, checks their SHA256 hashes against `data_sources.json`, and builds the caches under `dashboard/data/`. No API key or Streamlit secret is required.

## Hébergement Streamlit

Réglages à utiliser sur [share.streamlit.io](https://share.streamlit.io) (Create app → *Yup, I have an app*) :

| Paramètre | Valeur |
|---|---|
| Repository | `huguesesc/arcom-information-publics` |
| Branch | `main` (après fusion de cette PR ; en test, `deploy-streamlit-cloud`) |
| Main file path | `dashboard/app.py` |
| Python version | **3.12** (Advanced settings ; c'est déjà la version par défaut) |
| Secrets | aucun |

Le fichier `requirements.txt` à la racine du dépôt installe l'environnement testé (`streamlit==1.66.1`, `plotly`, `pandas`, `numpy`, `openpyxl`). Au premier démarrage du conteneur, l'application télécharge et vérifie les quatre fichiers officiels, puis construit les caches ; les redémarrages suivants dans le même conteneur réutilisent le cache Streamlit (`st.cache_resource`).

L'application est publique dès qu'elle est déployée. Les données utilisées sont des bases anonymisées déjà publiées sur data.gouv.fr. Après le premier déploiement, le lien de l'application ressemble à `https://<nom>.streamlit.app`.

Si le téléchargement ou la vérification SHA256 échoue, l'application s'arrête avec un message d'erreur explicite et ne sert pas de résultats non vérifiés.

## Deuxième application : tableau de bord ARCOM (`dashboard/app_arcom.py`)

Cette application suit la note d’information (L’essentiel, Constat, Problème, Recommandations R1–R4, Sources et méthode). Elle utilise les mêmes données vérifiées que `app_note.py`, plus les tableaux agrégés de `dashboard/data_longues/` (déjà dans Git). Pour lui donner son propre lien, créer une nouvelle application sur share.streamlit.io avec les mêmes réglages que ci-dessus, sauf :

| Paramètre | Valeur |
|---|---|
| Main file path | `dashboard/app_arcom.py` |
| App URL | un sous-domaine au choix (par exemple `arcom-tableau-de-bord`) |
