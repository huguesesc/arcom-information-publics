# Texte explicatif dynamique — PROPOSITION (décision D2)

**Statut : proposition pour la discussion d’équipe. Ce n’est pas une décision adoptée.**
Rien dans ce fichier n’autorise à faire entrer une phrase dans la note d’information.
Le prototype du tableau de bord (`dashboard/narrative.py`) ne fait qu’illustrer des gabarits factuels, désactivés par défaut.

Décision visée : D2 / issue #6. Le cadrage de la note (D4 / issue #10) reste ouvert.
Les phrases générées ne sont ni un survol (T2) ni une note de base (T3).

## Ce que le prototype fait

Sous quatre graphiques seulement, une phrase courte relit les **valeurs déjà affichées** :

1. Rubrique 1 — canaux utilisés (quotidien ou au moins hebdomadaire).
2. Rubrique 2 — formats privilégiés, lorsque le graphique en barres est affiché (pas le nuage par âge).
3. Rubrique 3 — acceptation moyenne des publications **fausses et vraies**, toujours les deux.
4. Rubrique 4 — les trois indicateurs en tête (exposition, vérification systématique, partage antérieur).

Le contrôle latéral **« Texte explicatif (prototype) »** propose trois réglages. Le libellé d’interface est **« Prototype — choix d'équipe en attente »**.

| Option | Comportement | Défaut |
|---|---|---|
| Aucun | Pas de phrase. L’application actuelle ne change pas. | oui |
| Factuel minimal | Décrit le public filtré et les pourcentages du graphique. | |
| Factuel + comparaison à l'ensemble | Ajoute l’écart avec le public non filtré, en points, avec la mention exacte « écart descriptif, non testé statistiquement ». | |

Chaque phrase produite se termine par « Texte généré automatiquement à partir des valeurs affichées ».

Les pourcentages de la phrase sont les chiffres à **une décimale déjà imprimés sur le graphique** (`42.5 %`, pas la valeur brute). Le `n` cité est celui de la table affichée. Aucune moyenne, aucun poids et aucun recodage n’est refait ici.

## Formulations autorisées dans ce prototype

- Décrire un public par les filtres réellement choisis (« Parmi les 25–34 ans (n = 412), … »). Sans filtre : « l’ensemble des répondants ».
- Nommer la modalité dont la part affichée est la plus haute, puis la suivante : « … est X (y %), devant Z (w %) ». « Devant » compare deux parts du **même** graphique. Ce n’est pas un usage exclusif : plusieurs canaux ou formats peuvent se cumuler.
- En cas d’égalité d’affichage, nommer toutes les modalités à égalité. Règle technique : après l’arrondi à une décimale du graphique, deux parts sont à égalité si leur écart est d’au plus 0,05 point. À une décimale, cela veut dire **le même chiffre affiché**.
- Écarter les parts masquées (percent absent) et l’écrire : « x catégories masquées (n < 50) ». Leurs libellés et leurs taux ne sont pas cités.
- Si aucune part n’est affichable parce que la base de la table est inférieure à 50 : « Base insuffisante : les pourcentages de ce graphique ne sont pas décrits. » **Aucun chiffre** dans cette phrase (ni taux, ni effectif).
- Table vide : « Aucune catégorie affichée pour ce graphique. » Aucun chiffre inventé.
- Comparer au public non filtré **uniquement** si les deux bases de chaque modalité citée sont d’au moins 50, et seulement pour les modalités en tête (ou, pour les rubriques 3 et 4, pour chaque indicateur cité). L’écart est la différence des chiffres à une décimale, pas un test.
- Rubrique 3 : « l’acceptation moyenne des publications fausses est de … et celle des publications vraies est de … ». Si l’une des deux n’est pas affichée, **aucune** des deux n’est chiffrée.
- Rubrique 4 : lister les trois indicateurs dans l’ordre des cartes, sans désigner un « comportement le plus risqué ».

`n = 50` reste citable. Le seuil n < 50 est une **règle du projet**, pas une règle ARCOM. La note de base sous le graphique porte déjà cette précision. La phrase dynamique ne la répète pas (question ouverte ci-dessous).

## Formulations interdites

Tant que D2 et D4 ne sont pas tranchées, le prototype ne produit pas, et la note ne doit pas reprendre depuis ce module :

- un conseil à ARCOM (« devrait », « il faut », « recommander », « cibler tel public ») ;
- un verbe causal (« cause », « provoque », « entraîne », « grâce à », « à cause de ») ;
- un classement de « vulnérabilité », de naïveté ou de susceptibilité des publics ;
- « significatif », une p-value ou un intervalle de confiance : aucun test n’est calculé ;
- l’acceptation des seuls faux, lue comme une capacité à discerner ;
- une jointure entre baromètre et enquête fausses informations (« les mêmes personnes ») ;
- un taux manquant remplacé par zéro ;
- une comparaison 2023–2025 lue comme un changement individuel ;
- l’usage général d’une plateforme relu comme un usage d’actualité.

« Le plus cité » ne s’applique qu’aux **modalités d’un même graphique**, jamais à un classement des publics entre eux.

## Qui relit

Proposition, pas une attribution :

- toute phrase qui quitterait le tableau de bord pour la note est relue par **au moins un autre membre de l’équipe** que la personne qui la copie ;
- la relecture vérifie que chaque chiffre est celui du graphique, que les deux acceptations vrai/faux sont ensemble, et qu’aucune formulation interdite n’a été ajoutée à la main ;
- **personne n’est encore désignée** pour signer cette relecture. Le nom du relecteur et le moment (avant la note seulement, ou aussi dans l’application) font partie de D2 / D4.

Le marquage « Texte généré automatiquement… » rappelle qu’une phrase du prototype n’est pas un texte validé.

## Questions ouvertes pour l’équipe

1. La question centrale de la note est-elle celle proposée dans `PROJECT_SCOPE_DECISION.md`, ou une autre ? Tant qu’elle n’est pas adoptée, les gabarits restent factuels.
2. Faut-il comparer aussi la deuxième modalité (« devant »), ou seulement la première ?
3. Quand aucun filtre n’est actif, l’option comparaison ne répète pas un écart nul. Faut-il quand même l’écrire ?
4. La phrase « base insuffisante » doit-elle rappeler « règle du projet, pas une règle ARCOM », au prix d’une phrase plus longue ?
5. Faut-il une phrase sur le nuage « comparer les groupes d’âge » des formats (une table par groupe) ? Le prototype ne couvre que le graphique en barres.
6. Virgule décimale française (« 42,5 % ») ou point comme sur les graphiques actuels (« 42.5 % ») ? Le prototype aligne la phrase sur le graphique.
7. Qui relit, et une phrase relue peut-elle perdre le marquage « généré automatiquement » dans la note ?
