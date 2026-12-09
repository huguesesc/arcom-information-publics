# Workflow à activer (prototype T6, issue #9)

`data-refresh-check.yml` est le workflow GitHub Actions hebdomadaire (lecture seule) du contrôle data.gouv.

Il est rangé ici, et non dans `.github/workflows/`, parce que le jeton utilisé pour pousser cette branche n’a pas le droit `workflow` de GitHub. Il n’est donc **pas actif**.

Pour l’activer, une fois la PR relue et si l’équipe le décide : déplacer le fichier vers `.github/workflows/data-refresh-check.yml` (depuis l’interface GitHub ou avec un compte ayant ce droit). Les exécutions planifiées ne tournent que sur la branche par défaut (`main`).
