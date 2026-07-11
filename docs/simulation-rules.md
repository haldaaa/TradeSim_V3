# Simulation Rules

## Principes généraux

La simulation fonctionne par ticks. Valeur par défaut : 1 tick = 3 secondes (paramétrable).

Le moteur V1 doit être séquentiel, simple, lisible et prévisible dans sa structure.

## Cycle d'un tick

1. Début du tick
2. Ravitaillement éventuel des fournisseurs
3. Logique de décision d'achat des entreprises
4. Consommation du marché client
5. Déclenchement éventuel des événements
6. Fin du tick
7. Émission des logs et états utiles

---

## Fournisseurs (Suppliers)

- Possèdent un stock par produit (quantités aléatoires à l'initialisation) et un statut actif/inactif
- Spécialisés par catégorie : un fournisseur Alimentation vend uniquement Café, Farine, Huile, Sucre
- **À chaque tick, automatiquement** : tous les fournisseurs actifs se rechargent de X% de leur stock max, sur chaque produit de leur catégorie (pas de probabilité — c'est systématique)

## Entreprises (Companies)

- Possèdent un nom, un budget, un inventaire et un statut actif/inactif
- À chaque tick : logique aléatoire pour décider d'acheter
- Si achat : un ou plusieurs produits, quantité dans les bornes paramétrées
- Contrainte : budget suffisant + stock disponible + produit disponible obligatoires
- Si le budget tombe en dessous du seuil `company_bankruptcy_threshold` → statut inactif

## Clients (Customer market)

- Masse abstraite unique en V1 (pas de clients individuels)
- À chaque tick : consomme un pourcentage variable et paramétrable des produits disponibles côté entreprises
- Le taux de consommation est tiré aléatoirement dans les bornes `[customer_consumption_rate_min, customer_consumption_rate_max]`

## Prix

- Prix de base **individuels par produit**, définis dans le seed data
- Les événements peuvent modifier les prix **temporairement** (N ticks, puis retour au prix de base)
- Pas de moteur offre/demande en V1

---

## Randomisation

Intervient pour : décision d'achat, quantité achetée, création d'entités, déclenchement des événements, intensité de certains effets.

> Le ravitaillement des fournisseurs n'est **pas** randomisé : il est systématique à chaque tick (voir section Fournisseurs).

Le système doit rester paramétrable sans devenir complexe.

---

## Paramètres configurables (valeurs par défaut)

### Moteur

| Paramètre | Défaut | Description |
|---|---|---|
| `tick_duration_seconds` | `3` | Durée réelle d'un tick en secondes |

> Le démarrage est **manuel uniquement** (bouton Start) — arbitrage de `docs/notes.md`.

### Fournisseurs

| Paramètre | Défaut | Description |
|---|---|---|
| `initial_supplier_count` | `5` | Nombre de fournisseurs à l'initialisation |
| `supplier_initial_stock_min` | `50` | Stock initial minimum |
| `supplier_initial_stock_max` | `200` | Stock initial maximum |
| `supplier_restock_rate` | `0.3` | Pourcentage du stock max ajouté à chaque tick, sur chaque produit |
| `supplier_stock_max` | `500` | Capacité maximale de stockage |

### Entreprises

| Paramètre | Défaut | Description |
|---|---|---|
| `initial_company_count` | `8` | Nombre d'entreprises à l'initialisation |
| `company_initial_budget_min` | `1000` | Budget initial minimum |
| `company_initial_budget_max` | `5000` | Budget initial maximum |
| `company_purchase_probability` | `0.6` | Probabilité d'achat par tick |
| `company_purchase_quantity_min` | `1` | Quantité minimale achetée |
| `company_purchase_quantity_max` | `20` | Quantité maximale achetée |
| `company_bankruptcy_threshold` | `100` | Budget en dessous duquel l'entreprise devient inactive |
| `company_inventory_max` | `300` | Capacité maximale d'inventaire |

### Marché client

| Paramètre | Défaut | Description |
|---|---|---|
| `customer_consumption_rate_min` | `0.05` | Taux de consommation minimum par tick (5%) |
| `customer_consumption_rate_max` | `0.20` | Taux de consommation maximum par tick (20%) |

---

## Création dynamique d'entités

Implémentée en V1 pour : nouvelles entreprises et nouveaux fournisseurs.
La création dynamique de **produits** est une évolution future (elle exigerait un flag
`is_seed` sur les produits, une migration et une sémantique de reset au Stop).

Règles : utiliser des dictionnaires/listes simples pour les noms, contraintes explicites, journaliser toute création, tester la logique de création, éviter tout équilibrage complexe en V1.

| Paramètre | Défaut | Description |
|---|---|---|
| `dynamic_entity_creation_enabled` | `true` | Active/désactive la création dynamique |
| `new_company_spawn_probability` | `0.05` | Probabilité par tick (5%) |
| `new_supplier_spawn_probability` | `0.03` | Probabilité par tick (3%) |
| `new_company_budget_min` | `500` | Budget initial d'une nouvelle entreprise |
| `new_company_budget_max` | `2000` | |
| `new_supplier_stock_min` | `30` | Stock initial d'un nouveau fournisseur |
| `new_supplier_stock_max` | `100` | |
| `max_companies` | `30` | Plafond d'entreprises actives |
| `max_suppliers` | `15` | Plafond de fournisseurs actifs |

---

## Événements V1 (liste fermée)

- Inflation produit
- Inflation catégorie
- Baisse stock produit
- Baisse stock catégorie
- Embargo produit
- Embargo catégorie
- Indisponibilité produit

Les événements doivent être paramétrables, persistés, loggés et visibles dans les métriques.

### Règles des événements

- Les effets d'inflation sont **temporaires** : le prix revient au prix de base après N ticks
- Un embargo rend un produit/catégorie non-achetable pendant sa durée
- Une indisponibilité est identique à un embargo mais sémantiquement distincte (côté offre)
- Les événements sont persistés avec : type, cible (id produit ou catégorie), valeur de l'effet, tick de début, tick de fin calculé
- Chaque type d'événement est **indépendamment activable** et possède sa **propre probabilité de déclenchement** par tick

| Paramètre | Défaut | Description |
|---|---|---|
| `max_concurrent_events` | `2` | Nombre max d'événements actifs simultanément |
| `inflation_factor_min` | `1.1` | Multiplicateur de prix minimum (+10%) |
| `inflation_factor_max` | `1.5` | Multiplicateur de prix maximum (+50%) |
| `inflation_duration_ticks` | `5` | Durée par défaut d'une inflation (en ticks) |
| `stock_drop_rate_min` | `0.2` | Réduction de stock minimum (20%) |
| `stock_drop_rate_max` | `0.6` | Réduction de stock maximum (60%) |
| `embargo_duration_ticks` | `5` | Durée par défaut d'un embargo (en ticks) |
| `unavailability_duration_ticks` | `3` | Durée par défaut d'une indisponibilité (en ticks) |

#### Probabilités par type d'événement

Chaque type dispose de deux paramètres : `event_{type}_enabled` (bool) et `event_{type}_probability` (0.0–1.0).

| Type | Paramètre | Défaut |
|---|---|---|
| Inflation produit | `event_product_inflation_probability` | `0.10` |
| Inflation catégorie | `event_category_inflation_probability` | `0.08` |
| Baisse stock produit | `event_product_stock_drop_probability` | `0.10` |
| Baisse stock catégorie | `event_category_stock_drop_probability` | `0.08` |
| Embargo produit | `event_product_embargo_probability` | `0.06` |
| Embargo catégorie | `event_category_embargo_probability` | `0.05` |
| Indisponibilité produit | `event_product_unavailability_probability` | `0.08` |

---

## Parties (SimulationRun)

Chaque démarrage de simulation crée un enregistrement `SimulationRun` en base (table `simulation_runs`).

- **Start** : crée un nouveau `SimulationRun`, assigne son `id` comme `run_id` courant — toutes les données du tick (transactions, événements, logs, tick_logs) sont liées à ce `run_id`
- **Stop** : clôture le `SimulationRun` (champ `stopped_at`, `tick_count`), désactive tous les événements actifs du run, remet les entités à leur état seed initial
- **Historique** : les données historiques (transactions, événements, logs) **ne sont pas supprimées** lors d'un Stop — elles restent accessibles avec le `run_id` de la partie terminée
- **Données affichées** : après un Start, l'UI affiche uniquement les données de la partie en cours (filtrage par `current_run_id`)

### Comportement de Stop

- Les entreprises dynamiques (`is_seed=False`) sont supprimées
- Les fournisseurs dynamiques (`is_seed=False`) sont supprimés
- Les entreprises seed ont leur budget réinitialisé (nouvelle valeur aléatoire) et leur inventaire vidé
- Les fournisseurs seed ont leur stock réinitialisé

---

## Contrôle de la simulation

- **Pause** : stoppe le ticker, conserve l'état en mémoire et en base. Reprise possible.
- **Stop** : clôture la partie courante. Les entités reviennent à l'état seed. L'historique de la partie est conservé en base.

## Historique et traçabilité

Source de vérité : transactions, événements, snapshots utiles, états de tick.

Ne pas dupliquer les historiques inutilement. Reconstruire à partir des relations de données quand c'est pertinent.

### Types de transactions

Une seule table `Transaction` avec un champ `type` :
- `B2B` : fournisseur → entreprise (achat de stock)
- `B2C` : entreprise → marché client (vente, génère du revenu)

### Journal UI — choix de verbosité

Le journal lisible (table `simulation_logs`, affiché dans le dashboard) détaille chaque
achat B2B, mais **pas** chaque vente B2C : le marché client génère des dizaines de ventes
par tick, qui noieraient le journal. Les ventes B2C apparaissent dans le résumé de tick
(« N ventes clients ») et restent intégralement tracées dans la table `transactions`
et les logs JSON (`tradesim.transaction.b2c`).

---

## Jeu de données initial (seed)

- 3 catégories de produits (Commerce / Distribution)
- 4 produits par catégorie (12 produits au total)
- Prix de base individuels par produit
- Valeurs de fournisseurs et d'entreprises paramétrables

### Catégories et produits

| Catégorie | Produit | Prix de base |
|---|---|---|
| Alimentation | Café | 8 |
| Alimentation | Farine | 2 |
| Alimentation | Huile | 5 |
| Alimentation | Sucre | 3 |
| Électronique | Smartphone | 400 |
| Électronique | Casque audio | 80 |
| Électronique | Câble USB | 10 |
| Électronique | Batterie externe | 35 |
| Vêtements | T-shirt | 20 |
| Vêtements | Jean | 60 |
| Vêtements | Veste | 120 |
| Vêtements | Chaussettes | 8 |

---

## Invariants métier

- Une entreprise ne peut pas acheter sans budget suffisant
- Une entreprise ne peut pas acheter un produit indisponible ou sous embargo
- Une transaction ne peut pas consommer plus de stock que disponible
- Un événement doit être traçable (type, cible, tick de début, tick de fin)
- Toute création d'entité doit être traçable
- Un tick doit rester exécutable dans un ordre clair et stable
- Le prix affiché lors d'une transaction est le prix actif au moment de la transaction (pas le prix de base)
