# Fonctionnalités de TradeSim — inventaire et conformité

> État au **2026-07-10** (version 1.0.2). Vérifié en conditions réelles le 2026-07-09
> (cycle complet seed → start → ticks → pause/resume → stop, 51/51 tests).
> Référence : `docs/product-spec.md` et `docs/simulation-rules.md` (cahier des charges).

## Fonctionnalités implémentées

### Moteur de simulation
- Boucle de ticks asyncio, durée paramétrable (défaut 3 s), cycle en 8 étapes stable
- Ravitaillement automatique des fournisseurs à chaque tick (% du stock max, paramétrable)
- Achats B2B probabilistes des entreprises (probabilité, quantités et nombre de produits bornés)
- Consommation B2C du marché client abstrait (taux aléatoire borné par tick)
- Faillites : entreprise désactivée sous le seuil de budget
- Création dynamique d'entités (entreprises et fournisseurs) avec probabilités et plafonds — la création de produits est une évolution future
- Contrôles : start / pause / resume / stop (pause conserve l'état, stop réinitialise au seed)

### Règles optionnelles — architecture enfichable (depuis 1.7.0)
- Une règle = **un fichier** dans `app/simulation/rules/`, chargé automatiquement au
  démarrage. En déposer un l'ajoute, le supprimer l'enlève — vérifié en conditions réelles
- Le moteur ne cite aucune règle par son nom : il ouvre des points d'accroche dans le cycle
  de tick (`after_restock`, `after_purchases`, `after_sales`, `end_of_tick`)
- Une déclaration unique alimente la page Configuration (champs générés), la page Règles,
  la métrique d'état et les métriques propres à la règle
- Activables et désactivables **en cours de partie**, sans redémarrage ni effet de bord
- Une règle défaillante est isolée : elle est journalisée et ignorée, le tick continue
- État publié dans `/metrics` (`tradesim_rule_enabled{rule, category}`)
- **Charges d'exploitation** (`economy`) : chaque entreprise active paie 150 € toutes les
  10 ticks — seule sortie d'argent du marché, empêche la croissance infinie des trésoreries
- Taux d'imposition propre à chaque entreprise (`companies.tax_rate`, 1.0 au départ,
  bornes 0–5) : `charge = montant global × taux`. Prêt pour de futurs événements fiscaux ;
  toute modification passe par `apply_tax_rate_change()` qui exige une raison et la journalise
- Registre `company_charges` : historique par entreprise et par échéance, consultable via
  `GET /api/companies/charges` et `GET /api/companies/{id}/charges`. Chaque ligne porte
  `base_amount`, `tax_rate` et `amount` — elle s'explique elle-même. Survit à la suppression
  des entreprises (pas de clé étrangère, nom dénormalisé)

### Événements (7 types V1)
- Inflation produit / catégorie (temporaire, retour au prix de base après N ticks)
- Baisse de stock produit / catégorie
- Embargo produit / catégorie, indisponibilité produit (bloquent l'achat pendant N ticks)
- Chaque type indépendamment activable avec sa propre probabilité par tick
- Limite d'événements simultanés ; persistés avec type, cible, valeur, tick début/fin

### Prix et transactions
- Prix de base individuels par produit (seed), marges par entreprise pour la revente B2C
- Le prix enregistré dans une transaction est le prix actif au moment de l'échange (inflation incluse)
- Table unique `transactions` avec type `B2B` / `B2C`

### Parties (SimulationRun)
- Chaque Start crée un run ; toutes les données (transactions, événements, logs) portent son `run_id`
- Stop clôture le run, désactive ses événements, remet les entités au seed — l'historique est conservé
- L'UI n'affiche que la partie en cours

### Persistance
- PostgreSQL, 10 tables SQLModel, migrations Alembic versionnées (0001, 0002)
- Seed automatique si base vide : 3 catégories, 12 produits, 5 fournisseurs, 8 entreprises

### API REST
- `POST /api/simulation/{start,pause,resume,stop}` · `GET /api/status`
- `GET /api/transactions` (paginé) · `GET /api/events` · `GET /api/logs`
- `GET/PUT /api/config` (paramètres à chaud, sans redémarrage) · `GET /health`
- Documentation interactive `/docs` (OpenAPI)

### Interface web
- Identité visuelle « Vitamines » (depuis 1.1.0) : claire, moderne, cartes pastel et arrondies
- Dashboard : bandeau statut (badge à pastille) + tick + contrôles, 4 cartes statistiques
  pastel, journal métier en français (polling 3 s) avec chip « ⚠ Événement » sur les alertes
- Page configuration (refondue en 1.8.0) : tous les paramètres modifiables à chaud, chacun
  avec son unité, une explication et un **exemple chiffré recalculé depuis les valeurs en
  vigueur**. Entièrement générée depuis `app/config/settings_catalog.py` (socle) et le
  registre des règles optionnelles — ajouter un réglage ne demande aucune modification du
  gabarit. Les paires min/max sont réunies sur une seule ligne
- Page règles (`/rules`, depuis 1.3.0) : toutes les règles du marché avec paramètres,
  valeurs par défaut et fichiers source
- Page métriques (`/observability`, depuis 1.5.0) : dashboard Grafana intégré dans le site
  (iframe en mode kiosque, thème clair), avec lien vers Grafana en plein écran
- Thème clair unique (choix assumé), focus clavier visible, animations réduites respectées

### Logs et observabilité
- Logs JSON structurés (structlog) : loggers `tech` et `business` séparés
- Journal métier en double écriture : JSON stdout + table `simulation_logs` (lisible dans l'UI)
- `GET /metrics` au format Prometheus — 33 métriques :
  - Activité : ticks, transactions B2B/B2C, événements, faillites, entités actives
  - Métriques métier (depuis 1.4.0) : recettes et dépenses en euros, trésorerie totale et
    moyenne, prix effectif par produit, indice des prix, stocks par catégorie, inventaires,
    ruptures, événements par type, achats refusés par motif, durée d'un tick
  - Labels : `{product}` (12), `{category}` (3), `{type}` (7), `{reason}` (3) — cardinalité
    volontairement bornée
- Instantané métier calculé en fin de tick (`app/observability/snapshot.py`) : image cohérente
  du marché, sans requête SQL au moment du scrape
- Stack Prometheus + Grafana intégrée au compose (depuis 1.2.0) : scrape 5 s,
  datasource et dashboard TradeSim provisionnés as-code (`observability/`),
  18 panneaux en 7 sections, chacun documenté — sur http://localhost:3000
- `docs/observability.md` : chaîne d'observation, catalogue des métriques et lecture des
  dashboards expliqués

### Packaging
- Dockerfile + docker-compose (app + PostgreSQL 16) : lancement en une commande
- Tests : 51 tests unitaires et API

## Conformité au cahier des charges

| Exigence de la spec | Statut |
|---|---|
| Système par ticks, cycle stable et paramétrable | ✅ |
| Fournisseurs spécialisés par catégorie, restock systématique | ✅ |
| Entreprises : budget, achats aléatoires sous contraintes, faillite | ✅ |
| Marché client abstrait (pas de clients individuels) | ✅ |
| Prix de base fixes, inflation temporaire, pas d'offre/demande | ✅ |
| 7 types d'événements, liste fermée V1, paramétrables par type | ✅ |
| Création dynamique d'entités journalisée et plafonnée | ✅ |
| Parties : historique conservé par run, reset seed au stop | ✅ |
| Invariants métier (budget, stock, embargo, traçabilité) | ✅ testés |
| UI : état, stats, journal, contrôles, page config | ✅ |
| Traçabilité : transactions, événements, logs, états de tick | ✅ |
| Seed : 3 catégories, 12 produits, prix individuels | ✅ |
| Dashboards de visualisation (« après socle V1 » dans la spec) | 🔜 Phase 13 (Grafana) |

### Écarts mineurs connus
- Aucun à ce jour — les écarts relevés lors de l'audit du 2026-07-10 (messages
  d'événements en anglais, `datetime.utcnow()` déprécié, paramètres morts,
  Start-pendant-Pause, validation config partielle) ont été corrigés en v1.0.4
- Point de surveillance (non corrigé, acceptable V1) : le calcul du statut recharge
  toutes les entreprises et leurs inventaires à chaque poll de 3 s (requêtes N+1)

### Au-delà de la spec (bonus)
- Marges de revente par entreprise (la spec ne détaillait pas le prix B2C)
- Endpoint `/metrics` Prometheus et `/health` avec ping DB
- Packaging Docker complet (la spec le classait en évolution future)
