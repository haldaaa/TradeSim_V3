# TODO

## Phase 0 — Fondations ✅

- [x] Arborescence initiale du projet
- [x] requirements.txt + .env.example
- [x] app/config/settings.py (Pydantic Settings, tous les paramètres métier)
- [x] app/persistence/database.py (engine SQLModel, session factory)
- [x] app/main.py (FastAPI + lifespan)
- [x] Alembic initialisé (alembic.ini + alembic/env.py)

## Phase 1 — Domaine métier ✅

- [x] app/domain/entities/supplier.py
- [x] app/domain/entities/company.py
- [x] app/domain/entities/product.py
- [x] app/domain/entities/product_category.py
- [x] app/domain/entities/transaction.py
- [x] app/domain/entities/event.py
- [x] app/domain/entities/tick.py
- [x] app/domain/rules.py (invariants métier)

## Phase 2 — Persistance ✅

- [x] app/persistence/models/ (SQLModel, table=True)
- [x] app/persistence/repositories/ (CRUD par entité)
- [x] Première migration Alembic (schéma initial — 9 tables)

## Phase 3 — Seed data ✅

- [x] app/persistence/seed.py (3 catégories, 12 produits, 5 fournisseurs, 8 entreprises)
- [x] app/simulation/name_generator.py

## Phase 4 — Moteur de simulation ✅

- [x] app/simulation/state.py (SimulationState : IDLE/RUNNING/PAUSED/STOPPED)
- [x] app/simulation/randomizer.py
- [x] app/simulation/actions.py (restock, achats B2B, consommation B2C)
- [x] app/simulation/engine.py (run_tick — cycle complet 8 étapes)
- [x] app/simulation/runner.py (boucle asyncio + stop/reset)

## Phase 5 — Événements ✅

- [x] app/events/definitions.py (7 types V1 + EVENT_REGISTRY)
- [x] app/events/effects.py (EFFECT_HANDLERS, apply_event)
- [x] app/events/trigger.py (déclencheur probabiliste par tick)

## Phase 6 — Logs structurés ✅

- [x] app/logging/setup.py (structlog JSON)
- [x] app/logging/business_log.py (double écriture JSON + DB journal)
- [x] Intégration dans engine, actions, events, runner

## Phase 7 — API FastAPI ✅

- [x] app/api/routes/simulation.py (start/pause/resume/stop)
- [x] app/api/routes/status.py
- [x] app/api/routes/transactions.py
- [x] app/api/routes/events.py
- [x] app/api/routes/logs.py (journal lisible UI)
- [x] app/api/routes/config.py (GET/PUT paramètres à chaud)
- [x] app/api/schemas/ (modèles de réponse Pydantic)

## Phase 8 — Interface web ✅

- [x] app/web/templates/base.html
- [x] app/web/templates/index.html (état, stats, journal, contrôles)
- [x] app/web/templates/config.html
- [x] app/web/static/js/poll.js (polling 3s)
- [x] app/web/static/css/style.css (thème sombre)
- [x] app/web/routes/pages.py

## Phase 9 — Tests ✅

- [x] tests/unit/test_rules.py (15+ cas : achats, embargo, inflation, faillite)
- [x] tests/unit/test_engine.py (state lifecycle, supplier/company entities)
- [x] tests/unit/test_events.py (registry, classification ongoing/immediate)
- [x] tests/api/test_simulation_routes.py (health, contrôles, 409, config)

## Phase 10 — Observabilité ✅

- [x] app/observability/metrics.py (compteurs thread-safe, format Prometheus)
- [x] app/api/routes/metrics.py (GET /metrics)
- [x] Intégration dans engine, actions, runner

## Phase 11 — Parties (SimulationRun) + Config événements par type ✅

- [x] app/persistence/models/simulation_run.py (table simulation_runs)
- [x] app/persistence/repositories/simulation_run_repo.py (create, close, get_all)
- [x] run_id FK ajouté à : transactions, events, tick_logs, simulation_logs
- [x] is_seed flag ajouté à : companies, suppliers
- [x] app/persistence/seed.py → reset_entities() (supprime dynamiques, reset seeds)
- [x] Migration Alembic 0002 (simulation_runs, run_id FKs, is_seed, drop unique tick_number)
- [x] runner.py → start_runner(session) crée SimulationRun, stop_runner() le clôture sans supprimer l'historique
- [x] engine.py, actions.py, effects.py, business_log.py → run_id propagé à tous les writes
- [x] Tous les repos → filtrage par run_id (run_id=None = pas de filtre)
- [x] Config événements par type : 14 nouveaux paramètres (event_{type}_enabled + event_{type}_probability)
- [x] trigger.py → boucle sur tous les types activés avec probabilité individuelle
- [x] API routes (events, logs, transactions, status, config) → mise à jour
- [x] .env.example → mise à jour (14 nouveaux paramètres)
- [x] docs/simulation-rules.md → mise à jour (parties, config événements)

## Phase 12 — Packaging Docker ✅ (2026-07-09)

- [x] Dockerfile (python:3.12-slim, migrations + uvicorn)
- [x] docker-compose.yml (app + PostgreSQL 16, healthcheck, volume persistant)
- [x] .gitignore + .dockerignore (préparation push GitHub)
- [x] README : démarrage rapide Docker (instructions datées)

## Phase 13 — Prometheus + Grafana ✅ (2026-07-22)

- [x] Service Prometheus dans docker-compose (scrape de GET /metrics, 5 s)
- [x] Service Grafana pré-provisionné (datasource Prometheus + dashboard as-code)
- [x] Dashboard TradeSim complet — 8 panneaux, requêtes vérifiées sur données réelles
      (l'exercice PromQL utilisateur a été remplacé par un tuto — concepts couverts :
      counter vs gauge, rate(), fenêtres, provisioning as-code)
- [x] README/doc mis à jour (CHANGELOG 1.2.0, features.md)

## Phase 13-bis — Métriques métier ✅ (2026-07-29)

- [x] 19 métriques métier exposées (argent, prix, stocks, événements par type, volumes, moteur)
- [x] Support des labels dans le format Prometheus + instantané de fin de tick
- [x] Dashboard Grafana 18 panneaux / 7 sections, chaque panneau documenté
- [x] `docs/observability.md` — chaîne, catalogue, lecture des dashboards
- [x] 11 tests unitaires sur les métriques

<details><summary>Détail du périmètre initial (2026-07-12)</summary>

Enrichir `/metrics` avec l'économie du marché (aujourd'hui : seulement des volumes d'activité).
Familles retenues (liste complète discutée en session du 2026-07-12) :

- [ ] Argent : `b2c_revenue_eur_total`, `b2b_spending_eur_total`, `company_budget_eur` (gauge), budget moyen
- [ ] Prix : `product_price_eur{product=...}` (gauge par produit), indice global des prix, produits sous inflation
- [ ] Stocks : stock fournisseurs par catégorie, inventaire entreprises, produits en rupture
- [ ] Événements fins : `events_triggered_total{type=...}` (labels par type), événements actifs par type,
      `purchases_blocked_total{reason=embargo|budget|stock}`
- [ ] Dynamique : spawns cumulés (entreprises/fournisseurs), unités vendues (vs nb transactions)
- [ ] Moteur : durée réelle d'un tick (ms)

Concepts formation associés : labels/cardinalité, counter vs gauge, `sum by (...)`.

</details>

## Phase 15 — Gameplay : règles optionnelles

Objectif : un marché vivant, imprévisible, qui tourne seul dans la durée
(cf. catalogue complet des pistes discuté en session du 2026-07-31).

- [x] **Registre de règles optionnelles** — activables à chaud, catégorisées, documentées
      et observables (`tradesim_rule_enabled`) *(2026-07-31)*
- [x] **Architecture enfichable** — une règle = un fichier dans `app/simulation/rules/`,
      chargé automatiquement ; le moteur ne cite aucune règle par son nom ; suppression du
      fichier vérifiée sans casse *(2026-08-02)*
- [x] **A1 — Charges d'exploitation** (`economy`) : 150 € toutes les 10 ticks *(2026-07-31)*
- [x] Registre `company_charges` + taux d'imposition par entreprise (base × taux, 1.0 au
      départ, bornes 0–5), avec `apply_tax_rate_change()` à raison obligatoire *(2026-08-02)*
- [ ] **Événement fiscal** : premier événement qui modifie le taux d'une entreprise
      (contrôle fiscal, exonération…) — toute la mécanique est prête, il ne manque que
      l'entrée au registre d'événements et la fonction d'effet
- [ ] **C2 — Capacité de production limitée** (`supply`) : remplacer le rechargement
      « 30 % du stock max » par une capacité absolue par fournisseur, pour que la rareté
      existe enfin (mesuré : 0 rupture en 3 834 ticks, offre 24× supérieure à la demande)
- [ ] D3 — Profils d'entreprises (prudente / agressive / spécialisée)
- [ ] D1 — Parts de marché selon le prix (aujourd'hui réparties au prorata des stocks)
- [ ] E3 / E2 — Météo économique et événements en cascade
- [ ] G2 / G1 — Graine aléatoire par partie, anomalies étiquetées (préparation MLOps)
- [ ] F1 — Cycles économiques longs (rend VictoriaMetrics légitime)
- [ ] H1 → H2 — Optimisation du tick, puis sortie du moteur hors du processus web
      (préalable honnête à toute discussion Kubernetes)

## Défauts connus — à corriger quand on aura le temps

### 1. Page `/observability` : la dernière section du dashboard est inaccessible
**Constat** (mesuré le 2026-07-31) : le cadre (`iframe`) a une hauteur figée à 2100 px dans
`style.css`, alors que le dashboard Grafana en réclame 2398 px. Les ~300 px manquants
correspondent à la section « Moteur — santé technique », affichée tronquée. Un cadre ne
défile pas avec la page qui le contient : la section est donc hors d'atteinte sans faire
défiler *à l'intérieur* du cadre, ce qui n'est pas devinable.

**Aggravation sur petit écran** : sous 768 px, Grafana empile les panneaux et réclame
**5646 px**. Or la règle `@media (max-width: 760px)` réduit le cadre à 1400 px — sur mobile,
on ne voit donc que les deux premiers panneaux sur dix-huit.

**Pistes** (par ordre de préférence) :
- Ajuster les hauteurs aux valeurs mesurées (≈ 2450 px, et ≈ 5700 px sous 768 px). Simple,
  mais c'est un nombre magique à réajuster si l'on ajoute un panneau au dashboard.
- Hauteur relative à la fenêtre (`calc(100vh - 200px)`) et défilement interne à Grafana :
  insensible à la taille du dashboard, mais impose deux zones de défilement imbriquées.
- Replier certaines sections par défaut (`"collapsed": true` sur les bandeaux du JSON) :
  page compacte, mais un clic est nécessaire pour chaque section, et cela change aussi
  l'affichage dans Grafana en direct.

### 2. `pytest` échoue sur `test_health` depuis l'hôte
Le service `db` du `docker-compose.yml` ne publie aucun port : PostgreSQL n'est joignable
que depuis le réseau Docker. Une exécution de `pytest` depuis la machine donne donc
1 échec sur 64 (`/health` répond `degraded`, faute de base accessible).
**Correctif** : ajouter `ports: ["5432:5432"]` au service `db`.

### 3. Fiches d'entité : lentes sur une très longue partie
**Constat** (mesuré le 2026-08-06, partie 23 — 4,4 millions de transactions) : les quatre
agrégations d'une page produit coûtent **915 ms** au total (251 + 222 + 222 + 218 ms).
La liste paginée, elle, reste à **2,8 ms** — elle profite de l'index sur `tick_number`.

**Cause** : la table `transactions` porte des index à colonne unique (`run_id`,
`product_id`, `buyer_id`, `seller_id`, `tick_number`). Or les agrégations filtrent sur
**deux colonnes à la fois** (`run_id` + `product_id` + `type`). Comme `run_id=23` couvre à
lui seul presque toute la table, PostgreSQL renonce à l'index et parcourt tout.

**Sans effet aujourd'hui** : sur une partie de taille normale (200 ticks), les mêmes pages
répondent en ~30 ms.

**Correctif** : index composites `(run_id, product_id)`, `(run_id, buyer_id)`,
`(run_id, seller_id)` — une migration Alembic. À faire quand une partie longue devient
pénible à consulter, pas avant : un index se paie à chaque écriture, et le moteur écrit
beaucoup plus qu'on ne lit.

### 4. ✅ Corrigé en 1.12.0 — Fiche entreprise : l'identité est actuelle, le bilan est historique
Correctif retenu : la piste (a). Le bandeau est intitulé « état actuel de l'entreprise »,
et un avertissement apparaît quand la partie explorée est une archive. La piste (b) —
un instantané par entreprise en fin de partie — reste ouverte si l'on veut un jour
consulter une archive sans avertissement.
**Constat** : le bandeau (trésorerie, marge, taux d'imposition, stock détenu) lit l'état
**courant** de l'entreprise, tandis que le bilan et les mouvements portent sur la partie
explorée. Tant que la partie est en cours, les deux coïncident.

**Après un Stop, ils divergent** : `reset_entities()` tire une nouvelle trésorerie au
hasard et **vide tous les inventaires**. La page afficherait alors « Aucun stock » et une
trésorerie de départ, à côté d'un bilan annonçant des milliers d'unités achetées.

**Correctifs possibles** : (a) intituler clairement le bandeau « état actuel » et masquer
ses chiffres quand la partie explorée est une archive — simple ; (b) enregistrer un
instantané de chaque entreprise en fin de partie, comme le fait déjà `company_charges` en
dénormalisant `company_name` — plus juste, mais c'est une écriture de plus dans le moteur.

### 5. ✅ Corrigé en 1.12.0 — Liens morts vers des entreprises supprimées
Correctif appliqué : plus de lien quand le nom est introuvable, « entreprise supprimée »
en gris. Le constat d'origine est conservé ci-dessous, il explique pourquoi.
`reset_entities()` **supprime** les entreprises créées dynamiquement (`is_seed=False`).
Leurs transactions, elles, restent en base. Une fiche de transaction archivée peut donc
pointer vers une entreprise qui n'existe plus : le lien mène à un 404 et le nom s'affiche
`#42`. Aucun cas en base à ce jour (vérifié sur les parties 23 et 26), mais c'est
mécaniquement inévitable dès qu'une partie créant des entreprises est arrêtée.
**Correctif** : ne pas fabriquer de lien quand le nom est inconnu — afficher
« entreprise supprimée » en gris, comme on le fait déjà pour le marché client.

### 6. `?page=abc` renvoie une erreur JSON brute
FastAPI valide le paramètre et répond 422 avec un objet JSON, au lieu d'une page.
Sans gravité (il faut trafiquer l'adresse à la main), mais incohérent avec le reste.
**Correctif** : borner le paramètre plutôt que le typer strictement, ou un gestionnaire
d'erreur qui rend `not_found.html`.

### 7. Le marché s'éteint en 60 ticks — les entreprises manquent de liquidités
**Constat** (mesuré le 2026-08-11) : de 8 entreprises actives à 1. Comparé sur les mêmes
ticks entre la partie 26 (avant la production limitée) et la partie 30 (après) : 6/7 au
tick 10, 6/3 au tick 20, 2/2 au tick 40, 2/1 au tick 60. **Le défaut est antérieur au
changement de production.**

**Cause** : les entreprises mortes ne sont pas ruinées, elles sont **à sec**. Relevé à
l'arrêt : Rivo Corp 40 € en caisse et 152 unités en stock ; Éden Commerce 51 € et 121
unités ; Citron Retail 70 € et 113 unités. La faillite ne regarde que la trésorerie
(seuil 100 €), jamais la marchandise détenue.

Le mécanisme : une entreprise peut acheter 20 unités de 3 produits par tick — jusqu'à
8 000 € de sortie en un tick pour des Smartphones à 400 €. Elle transforme sa caisse en
stock bien plus vite que le marché client ne lui rachète.

**Conséquences** : la rareté ne peut pas être observée (plus assez d'acheteurs, le stock
des fournisseurs remonte), et une seule survivante rafle tout — Mira Corp finit à
40 125 €.

**Pistes** : (a) réserve de trésorerie obligatoire — une entreprise refuse un achat qui la
laisserait sans liquidités ; (b) budget de naissance viable — les entreprises créées en
cours de partie naissent avec 500-2 000 €, moins que le coût d'un seul achat ; (c) faillite
qui tient compte du stock ; (d) plancher de population — s'il reste moins de N entreprises,
il en naît une sans tirage au sort.

### 8. La simulation ne survit pas à un redémarrage — bloquant pour Kubernetes
`SimulationState` est en mémoire et ne persiste pas (choix documenté dans le code). Un
redémarrage du processus abandonne la partie sans un mot : les parties 24, 25 et 27 sont
des moignons de 1 à 3 ticks, tuées ainsi. Sur Kubernetes, un pod redémarre couramment.
**Correctif** : au démarrage, retrouver la dernière partie non close et reprendre au
dernier tick enregistré.

### 9. Aucun arrêt propre — risque de tick à moitié écrit
Le cycle de tick écrit ses transactions une par une, chacune avec son propre commit. Tué
en cours de tick (ce que fait Kubernetes après son délai de grâce), il laisse des
transactions sans la ligne de tick correspondante. Invisible sous Docker Compose, où l'on
ne tue jamais l'application.
**Correctif** : intercepter le signal d'arrêt, finir le tick en cours, puis rendre la main.

## Phase 14 — VictoriaMetrics (après la 13 et la 13-bis)

- [ ] Service VictoriaMetrics en stockage longue durée derrière Prometheus (remote_write)
- [ ] Datasource Grafana VictoriaMetrics — comparaison des deux sources
- [ ] Doc mise à jour

## Évolutions futures (hors V1) — rien de décidé, sandbox ouvert
- [ ] Kubernetes
- [ ] Kafka (streaming des événements)
- [ ] MLOps sur les données générées
- [ ] KDB pour séries temporelles
- [ ] Nouveaux types d'événements (V2)
- [ ] Plusieurs marchés de consommation
- [ ] Authentification / multi-tenant
