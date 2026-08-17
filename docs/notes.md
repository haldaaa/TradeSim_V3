# Notes — Journal de bord

## Sujets à retravailler (quiz mode formation)

Questions séchées, à revoir en début de session suivante :

- **2026-07-11 — Parties et `run_id`** : pourquoi le dashboard affiche 0 après un Stop
  alors que la base garde tout (partie en cours vs historique, filtrage par `run_id`)
- **2026-07-11 — Dates naïves vs aware** : pourquoi `datetime.now(UTC)` ne remplace pas
  directement `datetime.utcnow()` (fuseau porté par l'objet, incompatibilité de comparaison,
  rôle du helper `app/utils.py:utcnow()`)
- **2026-07-12 — Réseau Docker Compose** : chaque conteneur a son propre `localhost` ;
  les services d'un même compose se joignent par leur nom de service (`app:8000`, `db:5432`) ;
  depuis l'hôte on passe par les ports publiés (`localhost:3000`)
- **2026-07-23 — Labels Prometheus et cardinalité** : un label = des tiroirs ouverts pour
  toujours ; OK si peu de valeurs fixes (produit, type), interdit si valeurs infinies (run_id)
- **2026-07-23 — Counter vs gauge** : compteur kilométrique (monte seulement : CA, ventes)
  vs jauge d'essence (monte/descend : trésorerie, stock)
- **2026-07-23 — Instantané cohérent** : photographier l'état entre deux ticks, jamais
  pendant (état à moitié modifié) — et pas au moment du scrape (couplage HTTP↔DB)

- **2026-08-06 — Ce qui est écrasé et ce qui s'empile** : la trésorerie d'une entreprise
  est une colonne **réécrite** à chaque tick (`companies.budget`), donc sans histoire ;
  les transactions sont des **lignes ajoutées** qui portent leur `tick_number`, donc
  rejouables. D'où : le résultat cumulé se retrace, la trésorerie non — sauf en
  remontant à l'envers depuis la valeur actuelle, ce qui n'est possible que sur la
  partie en cours. Corollaire (question séchée) : le bandeau d'une fiche entreprise
  montre l'état **actuel** et non celui de la partie explorée ; l'écart n'apparaît
  qu'après un Stop, parce que c'est `reset_entities()` qui retire une trésorerie au
  hasard et vide les stocks — un simple redémarrage du conteneur ne le fait pas.

- **2026-08-06 — Index composites** : un index par colonne ne suffit pas quand une
  requête filtre sur deux colonnes à la fois. Si la première (`run_id`) couvre presque
  toute la table, PostgreSQL renonce et parcourt tout. Mesuré : 915 ms d'agrégations
  sur 4,4 M lignes, contre 2,8 ms pour la liste paginée qui, elle, tombe sur un index
  utilisable.

## Phase actuelle

Documentation complète et arbitrages finalisés. Prêt à démarrer l'implémentation Phase 0.

## Arbitrages décidés

- V1 en monolithe modulaire
- Backend Python + FastAPI
- PostgreSQL
- UI V1 simple avec templates serveur Jinja2
- Journal lisible côté page d'accueil
- Rafraîchissement UI : polling simple (JS, toutes les 3s)
- Clients modélisés comme masse abstraite (taux de consommation global)
- Pas de reprise exacte d'état après arrêt en V1
- Création dynamique d'entités autorisée tôt, simple et paramétrée
- Événements V1 limités (7 types, liste fermée)
- Observabilité par étapes : logs structurés JSON → métriques internes → Prometheus → Grafana

## Points ouverts résolus

| Point | Décision |
|---|---|
| ORM | SQLModel (Pydantic + SQLAlchemy) |
| Stratégie de config | `.env` + Pydantic Settings |
| Rafraîchissement UI | Polling simple (JS vanilla, interval 3s) |
| Restock fournisseurs | Automatique à chaque tick (pas de probabilité), X% du stock max par produit |
| Stop simulation | Reset état des entités (seed), historique DB conservé |
| Stock fournisseur | Par produit, quantité aléatoire à l'init |
| Restock par produit | X% de tout (tous les produits de la catégorie rechargés) |
| Transactions | Une seule table, type B2B ou B2C |
| Marge entreprise | Aléatoire à la création (5%-40%), fixe ensuite |
| Migrations DB | Alembic dès le départ |
| Modèles domaine vs DB | Deux classes distinctes (séparation domaine / persistance) |
| Prix des produits | Prix individuels par produit définis dans le seed data |
| Effet des événements d'inflation | Temporaire — durée paramétrable (défaut : 5 ticks) |
| Thème du marché | Commerce / Distribution (Alimentation, Électronique, Vêtements) |
| Démarrage de la simulation | Manuel uniquement (bouton Start) |
| Config modifiable via UI | En mémoire uniquement pour V1 (pas de persistance de la config modifiée) |

## Valeurs de départ retenues

Voir `docs/simulation-rules.md` pour le tableau complet des paramètres.
Seed data : 3 catégories, 12 produits avec prix individuels, 5 fournisseurs, 8 entreprises.

## Direction long terme

Préparer une architecture compatible avec Docker, Kubernetes, Prometheus, Grafana, VictoriaMetrics, Kafka, MLOps et KDB — sans alourdir la V1.

## Plan d'implémentation

Phases validées (dans l'ordre) :

0. Fondations (structure, config, FastAPI minimal, DB)
1. Domaine métier (entités, règles, invariants)
2. Persistance (modèles SQLModel, Alembic, repositories)
3. Seed data (3 catégories, 12 produits, 5 fournisseurs, 8 entreprises)
4. Moteur de simulation (state, randomizer, actions, engine, runner)
5. Événements (définitions, effets temporaires, déclencheur, journalisation)
6. Logs structurés (structlog JSON, logger métier et technique)
7. API FastAPI (routes contrôle, consultation, config)
8. Interface web (Jinja2, polling JS, page principale + config)
9. Tests (unitaires domaine + moteur + événements, tests API)
10. Observabilité (métriques internes, endpoint /metrics compatible Prometheus)
