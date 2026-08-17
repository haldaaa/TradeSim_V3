# Simulation Rules

## Principes généraux

La simulation fonctionne par ticks. Valeur par défaut : 1 tick = 3 secondes (paramétrable).

Le moteur V1 doit être séquentiel, simple, lisible et prévisible dans sa structure.

## Cycle d'un tick

1. Début du tick
2. Ravitaillement éventuel des fournisseurs
3. Logique de décision d'achat des entreprises
4. Consommation du marché client
4 bis. **Charges d'exploitation** (règle optionnelle, uniquement aux ticks d'échéance)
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
| `supplier_production_per_tick` | `5` | Unités produites par tick, pour chaque produit de la catégorie du fournisseur. Quantité fixe : au-delà, les rayons se vident et restent vides |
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

---

## Règles optionnelles

Une **règle optionnelle** est un comportement de marché qui peut être activé ou coupé
**en cours de partie**, mais aussi **retiré du code sans que rien ne casse**. Cette seconde
propriété est structurante : le projet accueillera beaucoup de règles, et aucune ne doit
être soudée au moteur.

### Le mécanisme

**Le moteur ne connaît aucune règle par son nom.** À certains points du cycle de tick il
ouvre un *point d'accroche* et déclare simplement : « que tout ce qui est branché ici
s'exécute ». Chaque règle déclare où elle se branche.

Points d'accroche disponibles (`app/domain/optional_rules.py`) :

| Constante | Moment du cycle |
|---|---|
| `HOOK_AFTER_RESTOCK` | Après le ravitaillement des fournisseurs |
| `HOOK_AFTER_PURCHASES` | Après les achats des entreprises |
| `HOOK_AFTER_SALES` | Après les ventes aux clients, avant le contrôle des faillites |
| `HOOK_END_OF_TICK` | En fin de tick |

Une règle vit dans **un seul fichier** :

```
app/simulation/rules/<ma_regle>.py
```

Ce fichier contient tout : sa description, ses paramètres, ce qu'elle fait, ses métriques.
Il s'enregistre lui-même au chargement. Le dossier est parcouru automatiquement au
démarrage — déposer un fichier suffit à ajouter une règle, le supprimer suffit à l'enlever.

> **Vérifié en conditions réelles** : le fichier de la règle « charges d'exploitation » a
> été physiquement retiré, l'application reconstruite. Résultat : démarrage normal,
> simulation fonctionnelle, quatre pages en 200, zéro erreur, et les métriques de la règle
> simplement absentes. Fichier remis : tout est revenu à l'identique.

### Garanties du mécanisme

- Une règle **désactivée** n'est pas exécutée (l'interrupteur est lu à chaque tick)
- Une règle **en erreur** est journalisée et ignorée : une règle optionnelle défaillante ne
  peut pas faire tomber le tick
- Un **point d'accroche inconnu** ou une **catégorie inconnue** sont refusés au démarrage,
  bruyamment — une faute de frappe échoue tout de suite au lieu de ne rien faire en silence
- Les **doublons** sont refusés

### Ce que le registre alimente automatiquement

Une seule déclaration nourrit quatre choses, sans qu'aucun gabarit ni fichier de métriques
ne soit touché :

1. La section « Règles optionnelles » de la page **Configuration** (interrupteur + réglages,
   le type de champ étant déduit de la valeur)
2. La documentation de la page **Règles**
3. La métrique d'état `tradesim_rule_enabled{rule=..., category=...}`
4. Les **métriques propres à la règle**, qu'elle déclare elle-même et qui disparaissent
   avec elle

Chaque règle appartient à une catégorie : `economy` (argent), `supply` (offre),
`demand` (demande), `competition` (concurrence), `chaos` (événements),
`lifecycle` (démographie).

### Ce qui reste attaché au socle — et pourquoi

Deux choses ne se détachent pas, et c'est assumé :

- **Les migrations de base de données.** Une colonne créée par une migration ne se
  « désinstalle » pas proprement. C'est pourquoi les structures ont été conçues génériques :
  `company_charges.charge_type` accueille **toute** sortie d'argent future, et
  `companies.tax_rate` appartient conceptuellement à l'entreprise, pas à la règle.
- **Les paramètres de configuration.** Chaque règle ajoute les siens dans `settings.py`.
  Une règle absente y laisse un paramètre inutilisé — inerte et sans conséquence.

L'état de chaque règle est publié dans `/metrics` sous
`tradesim_rule_enabled{rule=..., category=...}` (0 ou 1). On peut donc retrouver dans
Grafana le moment exact où le régime du marché a changé — et un modèle d'apprentissage
sait sous quel régime chaque tranche de données a été produite.

### Charges d'exploitation (catégorie `economy`)

**Intention.** Sans cette règle, l'argent ne sort jamais du marché : une entreprise achète
à P et revend à P×(1+marge), elle gagne à chaque cycle et ne perd jamais rien. Les
trésoreries croissent indéfiniment et plus rien ne peut tuer une entreprise installée
(mesuré : 31 M€ accumulés et 11 faillites seulement sur 3 834 ticks).

**Règle.** Toutes les `operating_cost_period_ticks` ticks, chaque entreprise **active**
paie `company_operating_cost`. C'est un loyer : il est dû qu'on ait travaillé ou non.

- **Échéances synchronisées** : toutes les entreprises paient au même tick (10, 20, 30…).
  Une période de `1` revient à prélever à chaque tick.
- **Placement** : après les ventes au marché client, avant le contrôle des faillites.
  L'ordre est *gagner → payer → constater*. Une entreprise qui a dépensé tout son budget
  en achats ne peut plus payer : c'est une véritable tension de trésorerie.
- **Insuffisance de fonds** : le prélèvement a lieu quand même, le budget peut devenir
  négatif, et le contrôle des faillites — qui suit immédiatement, dans le même tick —
  désactive l'entreprise. Un budget négatif ne survit jamais au-delà de l'instant.
- **Entreprises créées entre deux échéances** : elles paient plein tarif à l'échéance
  suivante. Une entreprise née pendant le tick d'échéance (étape 7) ne paie pas ce tick-là.
- **Entreprises en faillite** : ne paient plus.

| Paramètre | Défaut | Description |
|---|---|---|
| `operating_costs_enabled` | `true` | Interrupteur de la règle |
| `company_operating_cost` | `150.0` | Montant de **base**, commun à tout le marché |
| `operating_cost_period_ticks` | `10` | Nombre de ticks entre deux échéances |

#### Taux d'imposition propre à chaque entreprise

Chaque entreprise porte un **taux** (colonne `companies.tax_rate`), et ce qu'elle doit vaut :

```
charge = company_operating_cost  ×  taux de l'entreprise
         (réglage global)           (propre à chacune, 1.0 au départ)
```

Toutes les entreprises naissent à **1.0** : au démarrage, tout le monde paie le même montant.
La divergence ne viendra que d'événements — jamais du hasard initial, pour qu'un écart soit
toujours explicable.

Pourquoi un **taux** plutôt qu'un montant stocké par entreprise ? Parce qu'un montant figé
rendrait le réglage global inopérant sur une partie en cours. Avec un taux, le curseur
continue de piloter tout le marché *et* les écarts relatifs sont préservés : passer la base
de 150 € à 200 € fait payer 200 € aux entreprises ordinaires et 360 € à une entreprise
sanctionnée à ×1.8.

**Bornes : 0.0 à 5.0** — de l'exonération totale au quintuple. Un événement mal réglé ne
peut donc pas envoyer une entreprise à un niveau absurde ; la valeur est simplement ramenée
dans l'intervalle.

**Toute modification passe par un point d'entrée unique**, `apply_tax_rate_change()`, qui
exige une **raison** et écrit dans le journal :

```
🧾 Taux d'imposition majoré : Opal Trading ×1.00 → ×2.00 (contrôle fiscal)
```

La raison est obligatoire par conception : un taux qui bouge sans explication serait
intraçable, et c'est précisément ce qu'on veut éviter. Les futurs événements fiscaux
emprunteront ce même chemin.

**Au Stop**, les taux repartent à 1.0 comme les budgets et les inventaires — une nouvelle
partie démarre d'une fiscalité neutre. Les entreprises qui finissaient la partie avec un
taux modifié sont listées dans les logs techniques (`tradesim.reset.tax_rates`).

**Traçabilité du montant.** Chaque ligne du registre porte `base_amount`, `tax_rate` et
`amount` : `amount = base_amount × tax_rate`. On peut donc expliquer, des mois plus tard,
pourquoi deux entreprises ont payé des sommes différentes — même si le réglage global a
changé depuis.

**Métriques** : `tax_rate_avg`, `tax_rate_max`, `companies_taxed_above_standard`.

**Calibrage — leçon apprise par l'expérience.** Le calcul théorique (« le bénéfice net vaut
~220 €/entreprise/tick, donc 2 200 € sur 10 ticks est le point d'équilibre ») s'est révélé
**trompeur**. Ce bénéfice est celui d'un marché mûr, peuplé d'entreprises riches au stock
bien garni ; une entreprise jeune n'a aucun stock et ne gagne presque rien. Mesures sur un
marché neuf :

| Montant / 10 ticks | Résultat observé |
|---|---|
| 500 € | **Effondrement** : 8 entreprises → 3 au tick 40, trésorerie divisée par 10, aucune reprise |
| **150 €** | **Équilibre** : sélection initiale jusqu'à 4-5 entreprises, puis stabilisation — les créations dynamiques compensent les faillites et la trésorerie oscille |

Retenir : sur ce genre de règle, seule l'observation d'une partie réelle donne le bon
réglage. Le paramètre étant modifiable à chaud, il suffit de tourner le bouton et de
regarder Grafana.

**Effets en cascade.** Les faillites deviennent régulières au lieu d'anecdotiques ; les
plafonds démographiques se décoincent ; et surtout **les événements deviennent dangereux** :
un embargo coupe les recettes mais pas les charges.

**Traçabilité.** Trois niveaux, chacun pour un usage différent :

| Niveau | Contenu | Pour quoi faire |
|---|---|---|
| Journal | Une ligne **par échéance** (pas par entreprise, ce serait du bruit) | Lecture humaine dans l'UI |
| Métriques | `operating_costs_eur_total`, `operating_cost_levies_total` (échéances ayant effectivement prélevé quelqu'un), `companies_insolvent_at_levy` | Courbes agrégées dans Grafana |
| Table `company_charges` | Une ligne **par entreprise et par échéance** | Répondre à « combien telle entreprise a-t-elle payé, et quand ? » |

La table `company_charges` mérite deux précisions de conception. D'abord, `company_id` ne
porte **aucune clé étrangère** — comme `transactions.seller_id`. Les entreprises dynamiques
sont supprimées au Stop, et ce registre doit leur survivre. Ensuite, le nom de l'entreprise
y est **dénormalisé**, pour qu'une ligne reste lisible longtemps après la disparition de son
auteur. Le champ `charge_type` laisse la place aux futures sorties d'argent (taxes, coûts de
stockage, intérêts d'emprunt) sans créer une table de plus.

Rien n'est écrit dans `transactions` : une charge n'est pas un échange entre deux entités.

Consultation :

```
GET /api/companies                      # état courant, taux d'imposition inclus
GET /api/companies/charges              # ce que chaque entreprise a payé, du plus gros au plus petit
GET /api/companies/{id}/charges         # le détail échéance par échéance, avec le taux appliqué
```

Les deux derniers acceptent `?all_runs=true` pour dépasser la partie en cours.

**Suivre l'évolution du taux d'une entreprise** se fait à trois niveaux :
son taux *actuel* via `GET /api/companies` ; l'*historique aux échéances* via
`GET /api/companies/{id}/charges`, chaque ligne portant le taux appliqué ce jour-là ; et
le *détail des changements* dans le journal, chaque modification étant tracée avec sa raison.

**Réversibilité.** Totale : couper la règle arrête les prélèvements dès le tick suivant.
Rien à nettoyer. Les entreprises déjà mortes le restent. Chaque bascule est écrite dans le
journal (`⚙️ Règle activée/désactivée : …`) et visible dans le panneau « Régime » de Grafana.

#### Fiche technique

Ce que la règle touche exactement — à tenir à jour pour chaque nouvelle règle.

**Fichier** : `app/simulation/rules/operating_costs.py` (tout y est)
**Point d'accroche** : `HOOK_AFTER_SALES` — après les ventes B2C, avant le contrôle des faillites

| Fonction | Rôle |
|---|---|
| `charge_operating_costs(session, tick, run_id)` | Le comportement lui-même. C'est cette fonction que le moteur exécute, sans la nommer |
| `is_levy_tick(tick)` | Répond « l'échéance tombe-t-elle sur ce tick ? » — le calendrier seul |
| `_record_metrics(total, insolvent)` | Déclare les métriques appartenant à la règle |
| `Company.operating_cost(base)` | Calcule ce qu'une entreprise doit : `base × son taux` |
| `apply_tax_rate_change(...)` | Modifie un taux avec sa raison (utilisé hors règle, par les futurs événements) |
| `clamp_tax_rate(rate)` | Invariant métier : ramène un taux dans [0, 5] |

| Paramètre lu | Défaut | Effet |
|---|---|---|
| `operating_costs_enabled` | `true` | Lu par le **lanceur**, pas par la règle : une règle coupée n'est jamais appelée |
| `company_operating_cost` | `150.0` | Montant de base |
| `operating_cost_period_ticks` | `10` | Calendrier des échéances |
| `company_bankruptcy_threshold` | `100.0` | Sert à compter les entreprises devenues insolvables |

| Donnée lue | Où |
|---|---|
| Entreprises actives | `CompanyRepository.get_all(active_only=True)` |
| `companies.tax_rate` | Porté par l'entité `Company` |

| Donnée écrite | Comment |
|---|---|
| `companies.budget` | `CompanyRepository.update_budget_and_status()` — un prélèvement par entreprise |
| `company_charges` | `CompanyChargeRepository.add_many()` — une ligne par entreprise, en un seul lot |
| `simulation_logs` | `log_event()` — une ligne par échéance |

| Métrique produite | Type |
|---|---|
| `tradesim_operating_costs_eur_total` | counter |
| `tradesim_operating_cost_levies_total` | counter |
| `tradesim_companies_insolvent_at_levy` | gauge |

**Effets indirects** — la règle ne les provoque pas directement, mais ils en découlent :
faillites (constatées par le contrôle qui suit dans le même tick), donc mouvement de
`tradesim_bankruptcies_total`, `tradesim_company_budget_eur` et `tradesim_active_companies`.

**Panneaux Grafana concernés** : « Charges d'exploitation prélevées » (direct),
« Trésorerie des entreprises » et « Dispersion fiscale » (conséquences),
« Régime — règles optionnelles actives » (son état marche/arrêt).

**Ce que la règle ne touche pas** : aucune transaction n'est créée (une charge n'est pas un
échange), aucun stock, aucun prix, aucun événement.

#### Comportement observé sur 500 ticks

Test d'endurance mené le 2026-08-01 (500 ticks, aucune erreur applicative) :

| Tick | Entreprises | Trésorerie | Faillites | Créations | Échéances |
|---|---|---|---|---|---|
| 50 | 3 | 114 319 € | 1 | 0 | 5 |
| 150 | 3 | 186 648 € | 4 | 3 | 15 |
| 300 | 5 | 288 702 € | 10 | 11 | 30 |
| 500 | 5 | 422 726 € | 17 | 18 | 50 |

**Ce qui fonctionne.** Le marché est devenu *vivant* : la population oscille entre 3 et 5
entreprises, avec 17 faillites pour 18 créations — un renouvellement quasi parfaitement
équilibré, là où le marché d'origine restait figé à 30 entreprises sans jamais mourir.
Les 50 échéances attendues ont bien eu lieu, la durée d'un tick est restée stable
(365 à 690 ms, aucune dérive), et aucune erreur n'a été levée.

**Ce qui ne suffit pas.** La trésorerie continue de croître (114 k€ → 422 k€). La raison
est structurelle : une charge **fixe** ne peut pas réguler des profits qui, eux, **suivent
la part de marché**. Avec seulement 4 ou 5 survivants, chacun capte une fraction énorme de
la demande, et les 33 600 € prélevés sur 500 ticks ne pèsent que 8 % de la trésorerie finale.

**Conclusion.** La règle A1 est **nécessaire mais pas suffisante**. Elle a supprimé
l'immortalité des entreprises et rétabli un cycle de vie ; elle ne supprime pas
l'accumulation. Pour cela, il faudra des règles qui s'attaquent aux revenus eux-mêmes :
capacité de production limitée (C2), élasticité prix-demande (B1) ou parts de marché
déterminées par le prix (D1) — cette dernière empêchant qu'une poignée d'entreprises
capture tout le marché quel que soit son prix.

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
