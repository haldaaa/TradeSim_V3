# TradeSim – CLAUDE.md

## Projet

Application web de simulation d'un marché économique artificiel.
Génère des transactions, événements, logs et métriques dans une architecture propre et extensible.
Stack : Python · FastAPI · PostgreSQL · Templates serveur (UI V1)

## Arborescence cible

```
tradesim/
├── app/
│   ├── domain/        # Entités et règles métier
│   ├── simulation/    # Moteur de tick, cycle, randomisation
│   │   └── rules/     # Règles optionnelles enfichables (1 fichier = 1 règle)
│   ├── events/        # Définitions, effets, journalisation
│   ├── persistence/   # Modèles DB, repositories
│   ├── api/           # Routes FastAPI (aucune logique métier ici)
│   ├── web/           # Templates, rendu UI
│   ├── config/        # Configuration applicative
│   └── logging/       # Logs structurés métier et techniques
├── docs/              # Documentation projet (source de vérité)
├── tests/             # Unitaires, API, intégration
├── .claude/           # Config Claude Code
└── CLAUDE.md
```

## Commandes essentielles

```bash
# Démarrer la stack complète (app + PostgreSQL) — recommandé
docker compose up --build

# Démarrer l'application (mode développement, PostgreSQL requis à côté)
uvicorn app.main:app --reload

# Démarrer avec un port spécifique
uvicorn app.main:app --reload --port 8000

# Appliquer les migrations Alembic
alembic upgrade head

# Créer une nouvelle migration
alembic revision --autogenerate -m "description"

# Lancer tous les tests
pytest

# Tests avec couverture
pytest --cov=app tests/

# Base de données (PostgreSQL)
psql -U postgres tradesim

# Variables d'environnement — copier et remplir
cp .env.example .env
```

> Prérequis : PostgreSQL en cours d'exécution, base `tradesim` créée, `.env` configuré.

## Contraintes non négociables

- Identifiants de code en anglais uniquement
- Aucune logique métier dans les routes FastAPI
- Le moteur de simulation est séparé du web dans le code
- Les logs doivent être structurés (JSON)
- Les tests sont obligatoires
- V1 = monolithe modulaire, pas de microservices
- Les règles de gameplay optionnelles sont **enfichables** : une règle vit dans un seul
  fichier de `app/simulation/rules/`, s'enregistre elle-même, et doit pouvoir être
  supprimée sans que rien d'autre ne casse. Le moteur ne cite jamais une règle par son nom.
- Chaque règle documente son **empreinte technique** (point d'accroche, paramètres lus,
  données lues et écrites, métriques produites, effets indirects) — dans son docstring et
  dans `docs/simulation-rules.md`. On doit pouvoir dire ce qu'une règle touche sans lire
  son code.
- Tout réglage exposé à l'utilisateur est décrit dans `app/config/settings_catalog.py`
  (libellé, unité, explication, exemple calculé). Un nombre nu sans traduction en français
  n'est pas acceptable dans l'interface.
- L'apparence suit la charte `docs/design-system.md` (thème « Registre ») : polices et
  couleurs passent par les variables CSS de `:root`, jamais en dur. Chaque type de mot du
  vocabulaire métier a sa couleur — ces couleurs ne servent jamais à décorer.
- `APP_VERSION` (`app/version.py`) est incrémenté avec chaque entrée du CHANGELOG : il
  versionne aussi l'URL de la feuille de style, sans quoi un changement visuel reste
  invisible derrière le cache du navigateur.

## Mode formation (obligatoire)

L'objectif du porteur du projet est d'APPRENDRE, pas seulement d'obtenir du code.

> **Version allégée depuis le 2026-08-06.** Le protocole d'origine comptait deux
> règles de plus : des trous `TODO(formation)` à combler soi-même, et un verrou
> interdisant de clore une tâche avant que l'utilisateur ait décrit chaque nouveau
> fichier. Elles ont été retirées d'un commun accord : trop coûteuses en temps pour
> le rythme actuel du projet. Ce fichier décrit ce qu'on applique vraiment — s'il
> décrit autre chose, il ment, et c'est pire que pas de règle du tout.

À chaque tâche, Claude applique ces 2 règles :

1. **Avant de coder** : présenter le plan avec 2-3 questions de compréhension.
   Ne pas coder tant que l'utilisateur n'a pas répondu.
2. **Après** : mini-quiz de 3 questions sur ce qui vient d'être fait.
   Toute question séchée → noter le sujet dans `docs/notes.md` et le retravailler
   à la session suivante. Une réponse partiellement fausse est corrigée
   explicitement — y compris quand c'est Claude qui s'était trompé.

Les commandes à but pédagogique (git, docker...) sont exécutées par l'utilisateur
lui-même, guidé pas à pas — pas par Claude.

## Norme de suivi des évolutions (obligatoire)

Chaque commit significatif doit être traçable. Avant tout commit :

1. **CHANGELOG.md** : une entrée versionnée `[x.y.z] — Titre — AAAA-MM-JJ` avec les
   rubriques utiles parmi : `Added` / `Changed` / `Fixed` / `Removed` / `Docs` / `Tests`.
   C'est LE fichier de suivi — on doit pouvoir relire l'histoire du projet en le lisant seul.
2. **docs/features.md** : mis à jour si une fonctionnalité apparaît, change ou disparaît
   (c'est l'état courant ; le CHANGELOG est l'historique).
3. **Versionnage** : correctifs/cohérence = patch (1.0.x), nouvelle fonctionnalité = minor (1.x.0).
4. Le message de commit reprend la version : `v1.0.4 - Consistency pass: audit fixes`.

Règle héritée de la spec : ne pas dupliquer les historiques — pas de fichier de suivi
parallèle, tout passe par CHANGELOG.md + git log.

## Workflow obligatoire

1. Lire ce fichier au démarrage de chaque session
2. Proposer un plan AVANT toute tâche importante — attendre validation
3. Signaler explicitement toute hypothèse ou zone floue
4. Garder les changements petits et compréhensibles
5. Résumer les fichiers modifiés en fin de tâche
6. Indiquer ce qui reste à faire
7. Ne pas coder hors du périmètre demandé
8. Mettre à jour la doc impactée (docs/, CHANGELOG.md, TODO.md)

## Definition of done

Une tâche est terminée quand :
- [ ] Le code est implémenté
- [ ] Les tests utiles sont ajoutés ou mis à jour
- [ ] La documentation impactée est mise à jour
- [ ] Les hypothèses sont signalées
- [ ] Les fichiers modifiés sont résumés
- [ ] Les limites ou risques restants sont indiqués

## Priorités

1. Simplicité
2. Stabilité
3. Modularité
4. Lisibilité
5. Extensibilité

## Documentation de référence

Lire avant toute tâche impactant ces domaines :

- Architecture → `@docs/architecture.md`
- Règles métier → `@docs/simulation-rules.md`
- Vision produit → `@docs/product-spec.md`
- Feuille de route → `@TODO.md`
