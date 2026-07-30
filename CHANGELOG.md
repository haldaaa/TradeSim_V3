# CHANGELOG

## [1.5.0] — Dashboard Grafana intégré au site — 2026-07-29

### Added
- Page `/observability` (onglet « Métriques ») : le dashboard Grafana s'affiche directement
  dans TradeSim, en thème clair accordé à l'identité du site — plus besoin de connaître
  l'existence d'un second outil sur un autre port
- `docker-compose.yml` : `GF_SECURITY_ALLOW_EMBEDDING` (autorise l'iframe),
  accès anonyme en rôle `Viewer` (évite l'écran de connexion dans le cadre, lecture seule),
  `GF_USERS_DEFAULT_THEME=light`
- Réglages `grafana_url` / `grafana_dashboard_uid` (surchargeables par `GRAFANA_URL` et
  `GRAFANA_DASHBOARD_UID`) — l'adresse du cadre n'est pas codée en dur
- `docs/observability.md` : section expliquant le fonctionnement de l'intégration,
  avec capture de la page et note de sécurité sur l'accès anonyme

### Verified
- Page servie (200), dashboard accessible sans authentification (200), en-têtes anti-iframe
  absents côté Grafana, rendu du cadre contrôlé visuellement dans un vrai navigateur

## [1.4.0] — Métriques métier + observabilité expliquée — 2026-07-29

### Added
- **19 métriques métier** exposées sur `/metrics` — l'application ne publiait jusqu'ici que
  des volumes d'activité, elle publie désormais l'économie du marché :
  - Argent : recettes B2C, dépenses B2B, trésorerie totale et moyenne des entreprises
  - Prix : prix effectif par produit (`{product=...}`), indice global, produits inflatés/bloqués
  - Stocks : stock fournisseurs par catégorie (`{category=...}`), inventaires, ruptures
  - Frictions : événements déclenchés et actifs par type (`{type=...}`),
    achats refusés par motif (`{reason="budget|stock|inventory"}`)
  - Volumes et démographie : unités échangées, entités créées dynamiquement
  - Moteur : durée réelle d'un tick
- `app/observability/snapshot.py` : capture de l'état du marché en fin de tick — les jauges
  sont calculées entre deux ticks (image cohérente) et non au moment du scrape (découplage)
- Support des **labels** dans le format d'exposition Prometheus (`metrics.py`)
- `docs/observability.md` : la chaîne app → Prometheus → Grafana, counter vs gauge,
  catalogue complet des métriques avec leur source dans le code, lecture panneau par panneau,
  aide-mémoire PromQL
- Dashboard Grafana réorganisé en 7 sections et 18 panneaux (économie, prix, stocks,
  frictions, moteur) — **chaque panneau porte une description** consultable au survol
- Page `/rules` : section « Voir ces règles à l'œuvre » reliant les règles à leur observation

### Changed
- `actions.py` / `effects.py` : 7 points d'instrumentation ; le motif de refus d'achat
  renvoyé par `can_company_buy()`, jusqu'ici ignoré, alimente désormais une métrique
- `engine.py` : entités actives chargées une seule fois, réutilisées pour le journal de tick
  et pour l'instantané métier

### Tests
- `tests/unit/test_metrics.py` : 11 tests (compteurs, labels, instantané, format
  d'exposition, échappement, remise à zéro) — 64 tests au total

### Verified
- Métriques contrôlées en conditions réelles et cohérentes entre elles : 2 inflations actives
  se retrouvent simultanément dans `products_under_inflation`, `events_active{type}`,
  les prix par produit et l'indice global

## [1.3.0] — Page « Règles du jeu » + vitrine Grafana — 2026-07-22

### Added
- Page `/rules` dans le site (lien « Règles » dans la navigation) : toutes les règles de la
  simulation expliquées — cycle du tick, fournisseurs, entreprises, marché client, prix,
  les 7 événements, création dynamique, parties — chacune avec ses paramètres (valeurs par
  défaut) et le fichier source où vit sa logique
- `docs/img/grafana.png` : capture du dashboard Grafana en conditions réelles
- README : capture Grafana dans la section Observability + renvoi sous le hero

### Changed
- `app/web/routes/pages.py` : route `/rules` (aucune logique métier, conforme au dogme)
- `style.css` : styles de la page règles (pastilles, chips fichiers, tables de paramètres)

## [1.2.0] — Phase 13 : Prometheus + Grafana — 2026-07-22

### Added
- Stack d'observabilité dans docker-compose : services `prometheus` (v3.0.1, scrape de
  `app:8000/metrics` toutes les 5 s, port 9090) et `grafana` (11.4.0, port 3000, admin/admin)
- `observability/prometheus/prometheus.yml` : configuration de scrape
- Provisioning Grafana as-code : datasource Prometheus (uid `prometheus`) + dashboard
  `TradeSim` chargés automatiquement au démarrage, rechargés toutes les 10 s
- Dashboard TradeSim (8 panneaux, couleurs assorties à l'identité Vitamines) :
  4 stats (entreprises, fournisseurs, transactions totales, faillites),
  transactions/min B2B+B2C, événements/min, cadence moteur (ticks/min), faillites cumulées
- Volumes persistants `prometheus_data` et `grafana_data`

### Verified
- Cible Prometheus `tradesim` UP ; les 8 requêtes PromQL renvoient des données réelles
  (ex. 17,8 ticks/min mesurés vs 20 théoriques — le dashboard révèle la latence du moteur)

## [1.1.0] — Refonte de l'interface « Vitamines » — 2026-07-22

### Changed
- Refonte visuelle complète de l'UI web (dashboard + configuration) : identité claire
  et moderne « Vitamines » — fond chaud `#FBFAF7`, 4 cartes statistiques pastel
  (pêche/menthe/ciel/lilas), badges de statut à pastille, cartes arrondies, ombres douces
- `app/web/static/css/style.css` : réécriture complète, palette pilotée par tokens CSS,
  focus clavier visible, `prefers-reduced-motion` respecté
- `app/web/templates/index.html` : bandeau simulation compact (statut + tick + contrôles),
  grille de 4 cartes pastel, journal épuré (IDs de polling préservés)
- `app/web/static/js/poll.js` : chip « ⚠ Événement » sur les lignes d'événement du journal
- Captures d'écran `docs/img/` régénérées

### Notes
- Choix assumé : thème clair unique (pas de bascule sombre auto) — l'identité est lumineuse
  par nature ; répond à la demande d'un rendu clair/gai
- Aucun changement fonctionnel : refonte purement présentationnelle, API et moteur inchangés

## [1.0.4] — Mise en cohérence (audit) — 2026-07-11

### Fixed
- `POST /api/simulation/start` renvoie 409 si la simulation est en pause (avant :
  créait un nouveau run sans réinitialiser le tick ni les entités)
- `PUT /api/config` : les paires min/max sont validées contre les valeurs **courantes** —
  la faille « min > max en deux requêtes séparées » (qui faisait planter chaque tick) est fermée
- Messages d'événements du journal UI en français avec le nom réel de la cible
  (« ⚠ Embargo produit : Café — jusqu'au tick 24 » au lieu de la description anglaise brute)
- Statut et journal ne montrent que la partie **en cours** : sans run actif, totaux à zéro
  et journal vide (l'historique complet reste accessible via /api/transactions et /api/events)
- `datetime.utcnow()` déprécié remplacé par un helper central `app/utils.py:utcnow()`
  (UTC naïf, sémantique identique) — 16 usages dans 10 fichiers

### Removed
- `simulation_autostart` : paramètre mort (jamais lu) — l'arbitrage de `docs/notes.md`
  est « démarrage manuel uniquement »
- `new_product_spawn_probability` + `randomizer.should_spawn_product()` : la création
  dynamique de produits n'a jamais été câblée — reportée en évolution future

### Docs
- `simulation-rules.md` : contradiction interne corrigée (le restock n'est pas randomisé),
  paramètres morts retirés, choix de verbosité du journal B2C documenté
- `features.md` : correction (la création dynamique ne couvre pas les produits)

### Tests
- +2 tests : Start-pendant-Pause → 409, validation config incrémentale → 422 (53 au total)

## [1.0.3] — README vitrine + inventaire des fonctionnalités — 2026-07-10

### Added
- `README.md` réécrit en anglais (vitrine recruteur : features, quick start, API, observabilité, roadmap)
- `docs/img/` : captures d'écran dashboard et configuration
- `docs/features.md` : inventaire des fonctionnalités + conformité au cahier des charges (13/13)
- `CLAUDE.md` : section « Mode formation » (4 règles pédagogiques)
- `TODO.md` : phases 13 (Prometheus + Grafana) et 14 (VictoriaMetrics) planifiées

## [1.0.2] — Packaging Docker — 2026-07-09

### Added
- `Dockerfile` (python:3.12-slim — migrations Alembic puis uvicorn au démarrage)
- `docker-compose.yml` (app + PostgreSQL 16, healthcheck, volume `tradesim_pgdata`) — lancement en une commande : `docker compose up --build`
- `.dockerignore` et `.gitignore` (préparation du push GitHub — `.env` et `.venv` exclus)

### Changed
- `README.md` : section « Démarrage rapide — Docker » (instructions datées et vérifiées le 09/07/2026)

### Verified
- Stack compose testée de bout en bout : build → migrations → seed → start → ticks → stop
- Logs JSON structurés confirmés sur stdout du conteneur (loggers `tech` et `business`)

## [1.0.1] — Correctifs de reprise — 2026-07-09

### Fixed
- `app/logging/setup.py` : crash au démarrage — le processeur `structlog.stdlib.add_logger_name` exige des loggers stdlib ; `PrintLoggerFactory` remplacée par `structlog.stdlib.LoggerFactory` (cohérent avec le handler stdlib déjà configuré)
- `app/api/routes/simulation.py` : `POST /api/simulation/start` renvoyait 500 (`RuntimeError: no running event loop`) — les routes sync s'exécutent dans un threadpool sans boucle asyncio ; les 4 routes de contrôle passent en `async def`
- `app/persistence/seed.py` : `POST /api/simulation/stop` renvoyait 500 (`ForeignKeyViolation` sur `supplier_stocks`) — l'ordre de suppression ORM n'était pas garanti sans `Relationship()` déclaré ; remplacé par des `DELETE` SQL explicites (enfants puis parents)

### Verified
- Environnement recréé de zéro : venv Python 3.12, PostgreSQL 16 (Docker, conteneur `tradesim-postgres`), migrations 0001+0002 OK
- Cycle complet validé en conditions réelles : seed → start → ticks (B2B, B2C, événements, spawn dynamique, faillites) → pause → resume → stop (reset seed + historique conservé)
- 51/51 tests passent

### Known issues (mineur)
- Les messages d'événements du journal UI utilisent la description anglaise brute du registre (ex. « Blocks purchase of all products in a category for N ticks »)
- `datetime.utcnow()` déprécié (Python 3.12) dans `app/simulation/state.py` et les tests

## [1.0.0] — V1 stable — 2026-04-08

### Résumé
Version 1 complète et stable de TradeSim — simulateur de marché économique artificiel.
Toutes les 10 phases ont été implémentées, testées et documentées.

### Architecture
- Monolithe modulaire : domain / persistence / simulation / events / api / web / logging / observability
- Séparation stricte : aucune logique métier dans les routes FastAPI
- Entités domaine (dataclasses pures) séparées des modèles persistance (SQLModel)

### Ajouts Phase 1 — Domaine métier
- `app/domain/entities/` : Supplier, Company, Product, ProductCategory, Transaction, Event, Tick
- `app/domain/enums.py` : TransactionType, EventType (7 types V1), SimulationStatus
- `app/domain/rules.py` : can_company_buy(), can_customer_buy_from(), get_effective_price(), is_product_blocked(), is_category_blocked()

### Ajouts Phase 2 — Persistance
- `app/persistence/models/` : 9 tables SQLModel (suppliers, supplier_stocks, companies, company_inventory, products, product_categories, transactions, events, ticks, simulation_logs)
- `app/persistence/repositories/` : SupplierRepository, CompanyRepository, ProductRepository, TransactionRepository, EventRepository, TickRepository, SimulationLogRepository
- Migration Alembic initiale : `alembic/versions/0001_initial_schema.py`

### Ajouts Phase 3 — Seed data
- `app/persistence/seed.py` : 3 catégories, 12 produits avec prix individuels, 5 fournisseurs spécialisés par catégorie, 8 entreprises avec budgets et marges aléatoires
- `app/simulation/name_generator.py` : générateur de noms sans répétition

### Ajouts Phase 4 — Moteur de simulation
- `app/simulation/state.py` : singleton SimulationState, lifecycle IDLE→RUNNING→PAUSED→STOPPED
- `app/simulation/randomizer.py` : toutes les décisions aléatoires isolées (probabilité d'achat, quantités, taux de consommation, etc.)
- `app/simulation/actions.py` : restock_suppliers(), process_company_purchases() B2B, process_customer_consumption() B2C
- `app/simulation/engine.py` : run_tick() — cycle complet 8 étapes
- `app/simulation/runner.py` : boucle asyncio, start/pause/resume/stop+reset

### Ajouts Phase 5 — Événements
- `app/events/definitions.py` : 7 types V1 (inflation produit/catégorie, chute de stock, embargo, indisponibilité), EVENT_REGISTRY extensible
- `app/events/effects.py` : EFFECT_HANDLERS dispatch table, apply_event() entry point
- `app/events/trigger.py` : trigger_events() probabiliste par tick, limite concurrente configurable

### Ajouts Phase 6 — Logs structurés
- `app/logging/setup.py` : structlog JSON, get_tech_logger(), get_business_logger()
- `app/logging/business_log.py` : log_event() double-écriture (JSON + table simulation_logs)

### Ajouts Phase 7 — API REST
- `POST /api/simulation/start|pause|resume|stop`
- `GET /api/status` — état courant + statistiques
- `GET /api/transactions` — historique paginé
- `GET /api/events` — événements actifs
- `GET /api/logs` — journal lisible pour l'UI (polling)
- `GET /api/config` + `PUT /api/config` — paramètres à chaud (in-memory)

### Ajouts Phase 8 — Interface web
- Dashboard temps réel : badge statut, compteur ticks, stats clés, journal métier défilant
- Page config : formulaire groupé par domaine, rechargement sans redémarrage
- Polling JS 3 secondes (`poll.js`), thème sombre CSS

### Ajouts Phase 9 — Tests
- 15+ tests unitaires règles métier (`test_rules.py`)
- Tests lifecycle SimulationState + entités Supplier/Company (`test_engine.py`)
- Tests registry événements + classification (`test_events.py`)
- Tests routes API avec mocks FastAPI TestClient (`test_simulation_routes.py`)

### Ajouts Phase 10 — Observabilité
- `app/observability/metrics.py` : compteurs thread-safe, format Prometheus
- `GET /metrics` : endpoint Prometheus-compatible (ticks, B2B, B2C, events, bankruptcies, active entities)

---

## [0.1.0] — Phase 0 complète — 2026-03-30

### Added
- Arborescence complète du projet (app/, tests/, alembic/)
- `requirements.txt` avec toutes les dépendances V1
- `.env.example` avec tous les paramètres configurables documentés
- `app/config/settings.py` — Pydantic Settings, lecture depuis .env
- `app/persistence/database.py` — engine SQLModel, session factory, create_db_and_tables()
- `app/main.py` — FastAPI avec lifespan, mount static, health check
- `alembic.ini` + `alembic/env.py` — migrations versionnées prêtes à l'emploi

### Decisions
- ORM : SQLModel
- Config : .env + Pydantic Settings
- Migrations : Alembic
- UI refresh : polling simple JS

---

## [0.0.1] — Cadrage initial

### Added
- Cadrage initial du projet
- Règles de gouvernance (CLAUDE.md)
- Spécification produit (docs/product-spec.md)
- Règles de simulation complètes avec paramètres (docs/simulation-rules.md)
- Guide d'architecture (docs/architecture.md)
- Journal de bord avec arbitrages (docs/notes.md)
