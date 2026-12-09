# Export formaté — prototype (T5 / D5, issue #8)

Classeur XLSX **en plus** des CSV déjà filtrés. Les chiffres, filtres, bases, poids et le masquage n < 50 sont ceux des tableaux affichés. Rien n’est recalculé ici.

Le lien data.gouv de la feuille « Lisez-moi » est le **jeu officiel brut**. Ce n’est pas cet export filtré.

## Déjà dans le classeur

- Feuille **Lisez-moi** : titre, horodatage Europe/Paris, filtres actifs, terrain, pondération, préparation UTC, règle n < 50 (*règle du projet, pas une règle ARCOM*), réserves déjà écrites dans le panneau, sources cliquables, phrase sur le jeu brut.
- Feuilles de résultats : en-tête figé et mis en forme, pourcentages en **nombres** (affichage 1 décimale, valeur complète conservée), n en entiers, taux masqués **vides** (pas zéro) avec la colonne `base insuffisante (n < 50)`.

Deux présentations, dans l’expandeur de téléchargement, sous **Prototype — choix d'équipe en attente** :

| Option | Effet |
|---|---|
| Une feuille par vue (défaut) | Une feuille par valeur de `view` ou `indicator`, comme les blocs du CSV. |
| Une seule feuille (comme le CSV) | Les mêmes lignes empilées, plus la feuille Lisez-moi. |

Aucune des deux ne change un chiffre.

## Décisions d’équipe encore ouvertes (D5)

1. **Public** — équipe seule, annexe de la note, ou lecteur ARCOM ?
2. **Indicateurs** — tout le panneau (ce que fait ce prototype, comme le CSV) ou un sous-ensemble pour la note ? Aucune vue n’a été retirée.
3. **XLSX ou PDF** — le XLSX sert à réutiliser les tableaux. Un PDF lisible n’est pas produit.
4. **Graphiques en images** — non. `kaleido` n’est pas installé ; l’ajouter serait une dépendance nouvelle. Les graphiques restent dans l’application.

## Où l’essayer

Rubriques 1 à 4, dans l’expandeur des sources (à côté du CSV) :

1. Canaux et plateformes — « Sources, bases et téléchargement » (vue 2025, puis comparaison).
2. Formats — « Sources, bases et résultats filtrés · Formats ».
3. Jugements — « Sources, définitions et téléchargement · Jugements ».
4. Vérification et partage — « Sources et résultats filtrés ».

Bouton : « Télécharger le classeur formaté (XLSX · prototype) ».
