# Observabilité — comment TradeSim se donne à voir

> État au **2026-07-29**. Cette page explique la chaîne d'observation, le catalogue
> complet des métriques, et la lecture de chaque panneau du dashboard Grafana.
> Objectif : qu'aucun chiffre affiché ne reste mystérieux.

## La chaîne

```mermaid
flowchart LR
    A["TradeSim<br/>GET /metrics"] -->|"scrape toutes les 5 s"| B["Prometheus<br/>stocke l'historique"]
    B -->|"requêtes PromQL"| C["Grafana<br/>dessine les courbes"]
    C --> D["Toi"]
```

Trois maillons, et **personne ne pousse ses données** : chacun va chercher chez le précédent.

- **TradeSim expose.** L'application publie ses compteurs sur `/metrics`, en texte brut au
  format Prometheus. Elle ne sait pas qui la lit, et ne s'en soucie pas.
- **Prometheus collecte et stocke.** Toutes les 5 secondes, il appelle `http://app:8000/metrics`
  et archive les valeurs avec leur horodatage. C'est lui qui détient l'historique.
- **Grafana interroge et affiche.** À l'ouverture d'un dashboard, il demande à Prometheus
  les valeurs sur la période choisie. Dashboard fermé = aucun trafic.

Cette architecture « pull » est ce qui rend le projet extensible : pour brancher un autre
outil de supervision, il n'y a rien à changer dans l'application — le nouvel outil vient
simplement lire la même adresse.

> Détail Docker : les conteneurs se joignent par **nom de service** (`app:8000`,
> `prometheus:9090`), jamais par `localhost` — chaque conteneur a son propre `localhost`.
> Depuis ton navigateur, en revanche, tu passes par les ports publiés : `localhost:3000`.

## Les deux natures de métriques

| | **Counter** (compteur) | **Gauge** (jauge) |
|---|---|---|
| Analogie | Compteur kilométrique | Jauge d'essence |
| Comportement | Ne fait que monter | Monte et descend |
| Exemples | Chiffre d'affaires, ventes, faillites | Trésorerie, stock, prix |
| Comment l'afficher | `rate(...)` pour une vitesse | La valeur brute |

**Pourquoi `rate()` ?** Un compteur affiché brut donne une courbe qui grimpe indéfiniment —
illisible. `rate(tradesim_b2c_transactions_total[1m])` répond à « de combien ce compteur
monte-t-il par seconde, mesuré sur la dernière minute ». On multiplie par 60 pour lire
« par minute ». Bonus : `rate()` encaisse proprement les remises à zéro (Stop de simulation).

**Pourquoi jamais `rate()` sur une jauge ?** « 8 entreprises actives » n'accumule rien.
Sa « vitesse » n'a aucun sens ; c'est la valeur instantanée qui informe.

## Le moment de la mesure

Les compteurs sont incrémentés **au fil de l'eau**, là où l'événement se produit
(une vente enregistre son montant au moment où elle a lieu).

Les jauges métier, elles, sont calculées **une seule fois par tick**, à la toute fin du
cycle ([`app/observability/snapshot.py`](../app/observability/snapshot.py), appelé à
l'étape 9 par le moteur). Deux raisons :

1. **Cohérence.** Photographier les budgets *pendant* un tick donnerait une image à moitié
   fausse : certaines entreprises ont déjà payé, d'autres pas encore. Entre deux ticks,
   l'état est stable.
2. **Découplage.** Prometheus peut scraper à n'importe quel instant sans déclencher la
   moindre requête SQL : il lit des valeurs déjà calculées, en mémoire.

## Catalogue des métriques

Toutes les métriques sont préfixées `tradesim_`. Les compteurs sont remis à zéro à chaque
**Stop** de simulation : ils décrivent la partie en cours, pas la vie du serveur.

### Activité

| Métrique | Type | Signification | Source dans le code |
|---|---|---|---|
| `ticks_total` | counter | Ticks exécutés | `engine.run_tick()` |
| `b2b_transactions_total` | counter | Achats aux fournisseurs | `actions.process_company_purchases()` |
| `b2c_transactions_total` | counter | Ventes au marché client | `actions.process_customer_consumption()` |
| `events_triggered_total` | counter | Événements déclenchés (tous types) | `events.trigger` |
| `bankruptcies_total` | counter | Entreprises tombées en faillite | `actions.check_bankruptcies()` |
| `active_companies` | gauge | Entreprises en vie | instantané de fin de tick |
| `active_suppliers` | gauge | Fournisseurs en activité | instantané de fin de tick |

### Argent

| Métrique | Type | Signification | Source dans le code |
|---|---|---|---|
| `b2c_revenue_eur_total` | counter | Recettes cumulées des ventes clients | variable `revenue`, `actions.py` |
| `b2b_spending_eur_total` | counter | Dépenses cumulées chez les fournisseurs | variable `cost`, `actions.py` |
| `company_budget_eur` | gauge | Trésorerie totale des entreprises actives | `snapshot.py` |
| `company_budget_avg_eur` | gauge | Budget moyen par entreprise | `snapshot.py` |

L'écart entre recettes et dépenses est la **marge dégagée par le marché** — elle vient des
taux de marge tirés à la création de chaque entreprise (5 à 40 %).

### Volumes et démographie

| Métrique | Type | Signification |
|---|---|---|
| `b2c_units_total` | counter | Unités vendues aux clients |
| `b2b_units_total` | counter | Unités achetées aux fournisseurs |
| `companies_spawned_total` | counter | Entreprises créées dynamiquement |
| `suppliers_spawned_total` | counter | Fournisseurs créés dynamiquement |

Une transaction n'est pas une unité : 13 smartphones en un achat, c'est 1 transaction et
13 unités. Les deux mesures racontent des histoires différentes.

### Prix et stocks

| Métrique | Type | Signification |
|---|---|---|
| `product_price_eur{product}` | gauge | Prix effectif de chaque produit (inflation comprise) |
| `price_index` | gauge | Indice global des prix, base 100 = prix de référence |
| `products_under_inflation` | gauge | Produits dont le prix est actuellement majoré |
| `products_blocked` | gauge | Produits bloqués par embargo ou indisponibilité |
| `supplier_stock_units{category}` | gauge | Stock fournisseurs, par catégorie |
| `company_inventory_units` | gauge | Unités détenues par les entreprises |
| `products_out_of_stock` | gauge | Produits à zéro chez tous les fournisseurs |

### Frictions et moteur

| Métrique | Type | Signification |
|---|---|---|
| `events_triggered_by_type_total{type}` | counter | Déclenchements, par type d'événement |
| `events_active{type}` | gauge | Événements en cours, par type |
| `purchases_blocked_total{reason}` | counter | Achats refusés, par motif |
| `tick_duration_ms` | gauge | Temps de calcul du dernier tick |

### Règles optionnelles

| Métrique | Type | Signification |
|---|---|---|
| `rule_enabled{rule, category}` | gauge | 1 si la règle est active, 0 sinon |
| `operating_costs_eur_total` | counter | Charges d'exploitation prélevées (EUR) |
| `operating_cost_levies_total` | counter | Nombre d'échéances appliquées |
| `companies_insolvent_at_levy` | gauge | Entreprises passées sous le seuil de faillite à la dernière échéance |
| `tax_rate_avg` | gauge | Taux d'imposition moyen (1.0 = standard) |
| `tax_rate_max` | gauge | Taux le plus élevé actuellement appliqué |
| `companies_taxed_above_standard` | gauge | Entreprises payant plus que le montant standard |

Un écart entre `tax_rate_avg` et `tax_rate_max` signale qu'une entreprise a été frappée
individuellement. Le détail de qui a payé quoi n'est pas dans les métriques — ce serait une
faute de cardinalité — mais dans la table `company_charges`, via
`GET /api/companies/charges`.

`rule_enabled` mérite une attention particulière : c'est une métrique de **régime**, pas
d'activité. Elle indique sous quelles règles le marché fonctionnait à chaque instant. Dans
Grafana, elle permet de superposer « la règle a été activée ici » aux courbes économiques ;
pour un modèle d'apprentissage, elle constitue une variable explicative — ou une étiquette
de vérité terrain.

**`purchases_blocked_total`** mérite un mot : elle mesure les *occasions manquées*. Le motif
`budget` signale un marché appauvri, `stock` une offre insuffisante, `inventory` des
entrepôts saturés. Les produits sous embargo n'y figurent pas : ils sont écartés de la
sélection avant même qu'une tentative d'achat ait lieu.

### Une règle sur les labels

`{product="Café"}` crée 12 séries, `{type=...}` en crée 7, `{category=...}` 3 — des ensembles
petits et **fixes**. C'est la condition à respecter : un label dont les valeurs sont
illimitées (un identifiant de partie, un identifiant de transaction) ferait croître la
mémoire de Prometheus sans fin. C'est l'erreur classique en observabilité, et elle est
évitée ici volontairement.

## Deux façons d'accéder aux dashboards

**Depuis l'application** — l'onglet **Métriques** (`/observability`) affiche le dashboard
directement dans TradeSim, sans quitter le site ni se connecter.

![La page Métriques](img/observability-page.png)

**Dans Grafana** — http://localhost:3000 (`admin` / `admin`), pour le plein écran, l'édition
des panneaux et l'exploration libre.

### Comment l'intégration fonctionne

La page `/observability` place le dashboard dans une `iframe`. Trois réglages la rendent
possible, tous dans `docker-compose.yml` :

| Réglage | Rôle |
|---|---|
| `GF_SECURITY_ALLOW_EMBEDDING=true` | Lève la protection anti-*clickjacking* qui interdit par défaut d'afficher Grafana dans un cadre |
| `GF_AUTH_ANONYMOUS_ENABLED=true` + rôle `Viewer` | Évite un écran de connexion à l'intérieur du cadre. Lecture seule : modifier un panneau exige toujours le compte admin |
| `GF_USERS_DEFAULT_THEME=light` | Accorde Grafana à l'identité claire de l'application |

L'URL du cadre porte quelques paramètres : `?kiosk` masque la navigation de Grafana (sinon
deux menus se superposeraient), `&theme=light`, `&from=now-15m&to=now` fige la fenêtre
temporelle et `&refresh=5s` maintient le rafraîchissement automatique.

> **Détail qui compte** : l'adresse du cadre est `http://localhost:3000`, jamais
> `http://grafana:3000`. C'est le **navigateur** qui charge le contenu de l'iframe, et il ne
> sait pas résoudre les noms de services Docker. Cette adresse est configurable via
> `GRAFANA_URL` — utile le jour où l'application est déployée ailleurs qu'en local.

> **Note de sécurité** : l'accès anonyme ouvre la consultation des dashboards à quiconque
> atteint le port 3000. C'est sans conséquence pour un bac à sable local ; à revoir avant
> toute exposition publique.

> ⚠️ **Limite connue** : la hauteur du cadre est figée à 2100 px alors que le dashboard en
> réclame 2398 px — la dernière section (« Moteur ») est tronquée et inaccessible, et le
> problème est amplifié sous 768 px de large. Détail et pistes de correction dans `TODO.md`.
> En attendant, le bouton « Ouvrir dans Grafana » donne accès à l'intégralité du dashboard.

## Lire le dashboard

Chaque panneau porte une icône ⓘ qui rappelle son explication au survol.

### Vue d'ensemble
Les quatre chiffres clés de la partie en cours. « Fournisseurs actifs » ne peut que monter :
les fournisseurs ne font pas faillite.

### Activité du marché
**Transactions par minute** — Le débit du marché. Les ventes clients dominent largement les
achats fournisseurs : le marché consomme à chaque tick, alors qu'une entreprise n'achète
qu'avec 60 % de chance.
**Événements par minute** — La fréquence des perturbations, tous types confondus.

### Économie
**Flux d'argent** — Recettes face aux dépenses. L'écart, c'est la marge. Un embargo fait
plonger les deux courbes ; une inflation gonfle les dépenses avant les recettes.
**Trésorerie** — L'indicateur *avancé* : quand elle fléchit, les faillites suivent quelques
ticks plus tard. Attention, elle baisse aussi mécaniquement à chaque faillite, puisque le
budget de l'entreprise sort du total.
**Budget moyen** — À comparer au total : si le total tient mais que la moyenne s'effondre,
la richesse se concentre sur quelques survivants.

### Prix
**Prix effectif par produit** — Le panneau le plus parlant : chaque palier est un événement
d'inflation. Le prix saute (×1,1 à ×1,5), tient pendant `inflation_duration_ticks`, puis
retombe *exactement* au prix de base. Tracé en marches, parce que le prix change par sauts.
**Indice des prix** — La même information résumée à un chiffre. 100 = marché au repos.

### Stocks
**Stock fournisseurs par catégorie** — La pente montante régulière est le restock automatique
(+30 % du maximum par tick) ; les chutes verticales sont les événements de baisse de stock ;
un plateau signifie que le plafond de stockage est atteint.
**Inventaire des entreprises** — Le tampon entre l'offre et la demande.
**Ruptures de stock** — Vert à zéro, orange dès la première rupture, rouge au-delà de quatre.

### Événements & frictions
**Événements actifs par type** — Aires empilées, plafonnées par `max_concurrent_events`.
Les baisses de stock n'apparaissent jamais ici : leur effet est immédiat, elles ne durent pas.
**Achats refusés** — Voir plus haut. Un pic de `budget` juste avant une vague de faillites
est un enchaînement typique.

### Moteur
**Cadence** — Théoriquement 20 ticks/min avec un tick de 3 s ; en pratique moins, car un
cycle dure 3 s d'attente **plus** le temps de calcul.
**Durée d'un tick** — L'explication de l'écart. Cette courbe monte à mesure que la base
grossit. Si elle approche `tick_duration_seconds`, le moteur ne tient plus le rythme demandé.

## Aide-mémoire PromQL

```promql
tradesim_active_companies                          # jauge : valeur actuelle
rate(tradesim_b2c_transactions_total[1m]) * 60     # compteur : par minute
tradesim_product_price_eur{product="Café"}         # filtrer sur un label
sum by (type) (tradesim_events_active)             # regrouper par label
tradesim_b2c_revenue_eur_total - tradesim_b2b_spending_eur_total   # marge cumulée
```

Deux réflexes utiles : la fenêtre de `rate()` doit valoir **au moins deux intervalles de
scrape** (ici 5 s, donc 10 s minimum ; `[1m]` est confortable), et l'onglet **Explore** de
Grafana sert à prototyper une requête avant de la poser dans un panneau.

## Modifier le dashboard

Le dashboard est **versionné dans le dépôt**
([`observability/grafana/provisioning/dashboards/tradesim.json`](../observability/grafana/provisioning/dashboards/tradesim.json)).
Grafana relit ce fichier toutes les 10 secondes : une modification du JSON apparaît à
l'écran sans redémarrage.

Un dashboard construit à la souris vit dans la base interne de Grafana — il disparaît avec
le volume et ne se partage pas. Celui-ci se recrée à l'identique sur n'importe quelle
machine avec un simple `docker compose up`. Pour expérimenter : construire dans l'interface,
puis **Share → Export → Save JSON** et reporter le résultat dans le fichier.
