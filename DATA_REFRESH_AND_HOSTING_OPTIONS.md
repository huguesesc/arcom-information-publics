# Déploiement et actualisation — options ouvertes

> **Mise à jour du 9 décembre 2026.** Une instance Streamlit Community Cloud existe maintenant et le démarrage télécharge et vérifie les données épinglées (voir DEPLOYMENT.md et dashboard/bootstrap.py). Ce document, écrit le 5 décembre, garde l'analyse des options et le contrôle d'actualisation ; les phrases qui disent que l'hébergement n'est pas branché ou « aucun hébergement retenu » datent d'avant. Le propriétaire, l'accès et l'approbation d'une nouvelle vague restent des décisions d'équipe.

**Prototype — choix d'équipe en attente.** Aucun hébergement n'est retenu. Ce document ne choisit pas le propriétaire, l'accès, ni qui a le droit d'accepter une nouvelle vague. Le constat sur les offres d'hébergement date du 5 décembre 2026 : **à vérifier** avant toute décision, les conditions changent.

Le dépôt reste un prototype local. `scripts/fetch_dashboard_data.py` télécharge les quatre fichiers manquants et **refuse d'écraser** un fichier dont l'empreinte diffère. Ce n'est pas une actualisation automatique. Le tableau de bord surveille ensuite les fichiers **déjà sur le disque** et ne remplace le snapshot qu'après une préparation valide (`dashboard/README.md`).

## Contrôle distant, sans promotion

`scripts/check_data_updates.py` interroge l'API publique (sans clé) des jeux `les-francais-et-linformation-barometre` et `les-francais-et-les-fausses-informations`. Il ne modifie ni `data_sources.json`, ni les fichiers vivants, ni `dashboard/data/`.

Pour chaque ressource épinglée : présence, URL, checksum, `last_modified`, `filesize`. Le manifeste n'épingle aujourd'hui que l'URL et le SHA256 du fichier. `last_modified` et `filesize` lus dans l'API ne déclenchent donc pas une revue à eux seuls. Le checksum n'est comparé que si l'API expose un SHA256. Un SHA1, ou un checksum vide, est marqué **checksum non comparable** et ne suffit pas à exiger une revue. Au 5 décembre 2026, l'API renvoyait un SHA1 ou rien sur ces jeux.

Comme l'API ne donne pas de SHA256, le script compare la `filesize` annoncée à la taille du fichier local quand il est là (les liens symboliques sont suivis). Une différence donne le code 10, avec la mention « taille locale différente ». Sans fichier local, ce qui est le cas de GitHub Actions, la mention est « fichier local absent : comparaison de taille impossible » et le contrôle ne tombe pas en échec pour ça. On peut noter une `filesize` ou un `last_modified` de référence dans `scripts/data_refresh_known_resources.json` pour un identifiant déjà épinglé : ce repère est alors comparé même sans fichier local. Ce n'est pas écrit dans `data_sources.json`. Le fichier livré ne le fait pas pour les quatre entrées du tableau de bord.

Les autres ressources de ces deux jeux sont des candidats, sans étiquette de vague, sauf si leur identifiant est dans `scripts/data_refresh_known_resources.json`. Neuf fichiers déjà en ligne le 5 décembre 2026 (guides, datamaps, base TXT 2024, classeur trade-off et son datamap) y sont listés avec le statut « connu, non utilisé par le tableau de bord (à confirmer par l'équipe) », plus l'URL, la taille et la date vues ce jour-là. Tant que ces trois valeurs restent celles de l'acquittement, elles ne rouvrent pas une revue. Si l'URL, la taille ou la date change, le code redevient 10. Un identifiant absent des deux fichiers reste une ressource nouvelle (code 10). **Ajouter un identifiant à ce fichier est une revue humaine, faite par pull request.** Ce n'est pas une promotion et cela ne modifie pas `data_sources.json`.

Codes de sortie : **0** rien de nouveau ; **10** revue humaine (ressource épinglée absente, champ épinglé différent, taille locale différente, ressource connue modifiée, ou ressource nouvelle) ; **2** API injoignable, manifeste ou fichier de ressources connues illisible, ou `--stage` dirigé vers un dossier qui contient déjà un fichier épinglé.

```bash
python scripts/check_data_updates.py
python scripts/check_data_updates.py --json
python scripts/check_data_updates.py --stage /chemin/hors/des/dossiers/de/donnees
```

`--stage` télécharge les ressources nouvelles ou modifiées dans ce dossier, calcule le SHA256, et pour un CSV ou un XLSX vérifie la **présence** des colonnes ou de la feuille que les chargeurs lisent déjà (`POIDS03` sur l'édition 2024, `POIDS` sur l'édition 2026 et l'étude, `CRED_1`…`CRED_10` sur la feuille `RECORDS`, etc.). Le contrôle ne vérifie pas les codes, les poids, le routage, ni la règle n < 50. Un en-tête compatible n'est pas une autorisation de promotion. Le rapport `staging_report.json` reste dans le dossier de staging.

`ci/data-refresh-check.yml` (à déplacer vers `.github/workflows/` pour l’activer, voir `ci/README.md`) lance ce contrôle le lundi à 07:00 UTC (et à la demande), dépose le JSON en artefact, et écrit un résumé si le code est 10. Le jeton du workflow est en lecture seule. **Il ne télécharge pas les microdonnées, ne commit pas, et n'ouvre pas de pull request.** GitHub peut décaler ou suspendre une planification sur un dépôt inactif : à vérifier.

Promouvoir une vague, plus tard et seulement après revue : mettre à jour le manifeste dans une pull request relue, puis retirer **explicitement** l'ancien fichier local. Tant qu'il est là avec l'ancienne empreinte, `fetch_dashboard_data.py` s'arrête et le conserve. Un hébergement à disque éphémère n'a pas cet ancien fichier : au redémarrage il télécharge ce que le manifeste épingle, donc le manifeste ne doit changer qu'après la revue.

Constat du 5 décembre 2026, pas une décision d'usage : les quatre ressources épinglées étaient encore sur les deux jeux, avec les URL du manifeste. Les neuf autres fichiers du jour sont acquittés dans `scripts/data_refresh_known_resources.json` pour que le contrôle hebdomadaire ne reste pas rouge à cause d'eux. L'équipe confirme encore s'ils restent hors tableau de bord. Un fichier publié après cette date, ou une URL / taille / date différente de l'acquittement, redemande une revue.

## Options

Le flux de revue est le même partout : contrôle → staging hors des fichiers vivants → revue humaine → pull request sur le manifeste → redéploiement ou nouveau téléchargement. Personne ne branche l'application sur « le dernier fichier data.gouv ».

### 1. Local seulement — comportement actuel

Chacun lance Streamlit sur sa machine (`README.md`). Rien n'est publié.

| | |
|---|---|
| Qui maintient | Chaque personne, pour sa propre copie. Pas d'instance commune. |
| Accès | La personne devant l'ordinateur. Un lien `127.0.0.1` n'est pas un partage. |
| Données | `fetch_dashboard_data.py` après clone. Les microdonnées restent gitignorées. |
| Actualisation | Le workflow peut prévenir. Le remplacement reste manuel, fichier par fichier, après revue. |

### 2. Streamlit Community Cloud

L'application serait construite depuis GitHub. Les microdonnées ne sont pas dans le dépôt : un démarrage devrait appeler le téléchargeur épinglé **uniquement pour les fichiers manquants**. Ce branchement n'est pas fait dans `app.py`. Le disque de la plateforme est éphémère : le téléchargement se referait à froid, toujours vers les URL épinglées, pas vers « la dernière ressource ».

À vérifier (documentation et forum lus le 5 décembre 2026) :

- Déploiement depuis GitHub ; la personne qui déploie doit avoir les droits d'administration du dépôt. Un dépôt privé demande une autorisation GitHub supplémentaire.
- Les applications publiques sont permises ; **une** application privée à la fois par espace de travail est décrite dans la documentation de partage. Une application issue d'un dépôt privé est privée par défaut. Les personnes invitées se connectent ; les autres ne voient pas l'application. Une application publique a une URL ouverte.
- Les applications Community Cloud sont hébergées aux États-Unis selon la page « status and limitations ». Les limites de mémoire sont à vérifier : le prototype charge les microdonnées en entier.
- Pas de plan payant Community Cloud annoncé sur le forum enseignant d'octobre 2026 pour obtenir plusieurs applications privées. À vérifier.

| | |
|---|---|
| Qui maintient | Le compte Community Cloud et l'admin GitHub qui a branché le dépôt. Si cette personne quitte le projet, l'instance n'a plus de responsable tant que le rôle n'a pas été transmis. |
| Accès | Public, ou restreint aux comptes invités si l'application reste privée. Ce n'est pas un contrôle d'accès de l'université. |
| Données | Absentes de Git. Téléchargement au démarrage des seuls fichiers du manifeste, après un développement qui n'existe pas encore. |
| Actualisation | Le workflow signale. Une personne revue le staging, fusionne le manifeste, et Community Cloud redéploie le code. Le nouveau pin n'est pris qu'au prochain démarrage. |

Sources : [partager l'application](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app), [connecter GitHub](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account), [limites](https://docs.streamlit.io/deploy/streamlit-community-cloud/status-and-limitations).

### 3. Hugging Face Spaces

Un Space est un dépôt Git sur le Hub, avec une application qui tourne à côté. Depuis le 30 avril 2025, Streamlit n'est plus un SDK intégré : le modèle indiqué est un Space **Docker**. À vérifier (documentation lue le 5 décembre 2026) :

- Un Space statique est gratuit. Un Space Gradio ou Docker, donc un Streamlit en Docker, demande un plan payant pour être créé (PRO pour un compte personnel, Team ou Enterprise pour une organisation). Le matériel CPU basic cité n'a pas de prix à l'heure, mais la création elle-même est bloquée sans ce plan.
- Visibilité : public, privé, ou protégé (protégé réservé aux plans PRO / Team). Public : code et application ouverts. Privé : code et application limités au propriétaire et aux collaborateurs. Protégé : code fermé, application joignable par l'URL.
- Matériel par défaut cité : 2 vCPU, 16 Go de RAM, disque non persistant (50 Go cités dans l'aperçu). Un Space inactif s'endort. Les secrets existent ; ce jeu de données est public, aucune clé n'est nécessaire pour le téléchargement épinglé.

| | |
|---|---|
| Qui maintient | Le compte Hugging Face propriétaire du Space, et les collaborateurs qu'il ajoute. |
| Accès | Selon la visibilité choisie. Un Space public expose l'application agrégée, et le code s'il n'est pas en visibilité protégée. |
| Données | Même contrainte que Community Cloud : ne pas committer les microdonnées ; les récupérer au démarrage depuis le manifeste, dans un disque non persistant. Branchement non écrit. |
| Actualisation | Même revue humaine, puis redémarrage du Space sur le commit qui contient le nouveau manifeste. |

Sources : [aperçu Spaces](https://huggingface.co/docs/hub/spaces-overview), [gérer un Space](https://huggingface.co/docs/huggingface_hub/guides/manage-spaces), [journal des changements](https://huggingface.co/docs/hub/spaces-changelog).

### 4. Machine de l'université ou VM

Une machine dont l'administration reste à l'université ou à un rôle du projet (pas seulement au login d'un étudiant). L'accès peut passer par le réseau de l'établissement, un compte, ou un tunnel. Le coût et les règles du service informatique sont **à vérifier** avec eux : rien n'a été demandé ni réservé.

| | |
|---|---|
| Qui maintient | La personne ou le service qui a les droits d'admin sur la machine, plus quelqu'un du projet qui sait relancer l'application. Prévoir le départ des étudiants. |
| Accès | Ce que l'hôte permet : limité au groupe, ou ouvert si la machine est publiée. À définir avec l'établissement. |
| Données | Copie locale via le téléchargeur épinglé. Le disque peut conserver le dernier fichier valide. Le staging se fait dans un autre dossier ; on ne remplace le fichier vivant qu'après la pull request et un retrait explicite de l'ancien. |
| Actualisation | Le workflow GitHub prévient. Quelqu'un se connecte, relit, met à jour le manifeste, récupère le commit, retire l'ancien fichier, relance le service. |

## Décisions à prendre (D6)

1. **Propriétaire** : un rôle (compte partagé ou transmission prévue), pas uniquement la personne qui a cloné le dépôt en premier.
2. **Hôte** : rester en local, ou l'une des trois pistes ci-dessus, après relecture des conditions et du coût.
3. **Accès** : qui peut ouvrir les graphiques (les cinq étudiants, la promotion, un lecteur ARCOM, n'importe qui). Les microdonnées individuelles ne deviennent pas un téléchargement du site : l'application ne sert que des agrégats, comme en local.
4. **Qui approuve une nouvelle vague** : période, libellé (ne pas hériter de « 2025 »), nom du poids (`POIDS03` ou `POIDS`), colonnes, routage. Le contrôle automatique ne fait pas cette approbation.
5. **Fichiers déjà en ligne mais non lus par le tableau de bord** (guides, datamaps, TXT 2024, trade-off) : le fichier d'acquittement les marque « à confirmer par l'équipe ». Confirmer ce statut, ou retirer un identifiant, se fait par pull request. Ce n'est pas encore une décision d'usage.
6. **Mémoire, pays d'hébergement, sommeil de l'application, compte payant** : à trancher avec les conditions à jour, pas avec ce document seul.
