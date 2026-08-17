# CHANGELOG

## [1.13.0] — Production limitée des fournisseurs — 2026-08-11

Premier pas vers un marché sous tension. Mesuré avant : **zéro rupture de stock en
3 834 ticks**, pour une demande réelle de **2,9 unités par produit et par tick** contre
une production de **150**. Les fournisseurs étaient des robinets infinis.

### Added
- **Capacité de production par fournisseur** (`suppliers.production_per_tick`, migration
  `0005`) : un fournisseur fabrique un nombre **fixe** d'unités par produit et par tick.
  La nature du réglage compte plus que sa valeur — un pourcentage du stock maximum
  remettait toujours dans le rayon ce qu'on venait d'y prendre, donc une pénurie ne
  pouvait jamais durer
- Stockée **par fournisseur** et non globalement, pour qu'un futur événement puisse
  frapper une usine sans toucher les autres. Remise à la valeur configurée à chaque
  nouvelle partie, comme les trésoreries et les taux d'imposition
- `get_effective_production()` dans `app/domain/rules.py` : lit la capacité en appliquant
  les multiplicateurs des événements actifs, exactement comme `get_effective_price()` le
  fait pour l'inflation. **Aucun événement ne vise encore un fournisseur** — la fonction
  est le point de branchement, pour que le moteur n'ait pas à changer le jour venu

### Changed
- `supplier_restock_rate` (0.3) remplacé par `supplier_production_per_tick` (5) — dans les
  réglages, le catalogue de configuration, l'API `GET/PUT /api/config` et la documentation
- Étape 1 du cycle de tick renommée « les fournisseurs produisent » et reçoit désormais
  les événements actifs

### Tests
- `tests/unit/test_supplier_production.py` : 7 tests — indépendance vis-à-vis du stock
  maximum, capacité propre à chaque fournisseur, aucun événement produit ou catégorie ne
  peut être confondu avec un événement fournisseur, capacité jamais négative
- 152 tests au total

### Notes — ce qui n'est PAS validé
- **La valeur 5 est une estimation, pas une calibration.** Son effet n'a pas pu être
  mesuré : en observant une partie, le marché tombe de 8 entreprises à 1 en 60 ticks, et
  il ne reste alors plus assez d'acheteurs pour créer une pénurie. Le stock des
  fournisseurs **augmentait** pendant l'observation (1 560 → 3 236 unités)
- Cet effondrement est **antérieur au changement** : trajectoire comparée avec la partie 26
  (avant) et la partie 30 (après), quasi identiques. Voir le défaut n°7 de `TODO.md`

## [1.12.0] — Courbes, style dense, et deux corrections — 2026-08-06

### Added
- **Courbes tracées par le serveur**, en SVG écrit directement dans la page : aucune
  bibliothèque, aucun script, aucun fichier à télécharger. Les couleurs viennent des
  variables du thème, la courbe se redimensionne avec sa carte
  - Fiche produit : **prix moyen d'achat et de vente par groupe de ticks**. L'écart
    permanent entre les deux courbes est la marge ; un pic à l'achat est un événement
  - Fiche entreprise : **résultat cumulé** au fil de la partie, avec la ligne du zéro.
    Les décrochements réguliers vers le bas sont les prélèvements de charges
  - Regroupement en 60 points au maximum, **fait par la base** : une partie de 19 000
    ticks renverrait 19 000 lignes à jeter, pour une courbe large de 720 pixels
  - Une mesure isolée entre deux trous est dessinée en pastille — sans quoi la donnée
    disparaîtrait sans rien dire, cas fréquent en début de partie
- Module **`app/web/presenters.py`** : mise en forme des nombres, pagination, lignes de
  transaction, décomposition d'un prix, calcul du résultat, découpage des séries et
  dessin des courbes. Rien n'y touche la base ni la simulation — tout est testable sans
  session

### Changed
- **Style « Registre dense »** sur les pages d'exploration : cartes moins hautes, lignes
  de tableau resserrées, moins d'écart entre sections. Aucun gabarit modifié, **aucun
  contenu déplacé** — uniquement des marges et des tailles, dans un bloc CSS qu'on peut
  supprimer d'un bloc pour revenir en arrière
- Le calcul du résultat et celui du prix d'achat implicite quittent la route pour le
  module de présentation : le projet interdit la logique métier dans les routes FastAPI,
  et ces deux-là y avaient glissé
- Les espaces insécables du formatage des montants sont écrits en échappement
  (` `, ` `) plutôt qu'en caractères : invisibles dans un éditeur, ils se
  faisaient remplacer par erreur — c'est arrivé deux fois

### Fixed
- **Liens morts vers des entreprises supprimées.** Une entreprise créée en cours de
  partie est supprimée au Stop, mais ses transactions restent. Le nom s'affiche
  désormais « entreprise supprimée » en gris, sans lien vers une page disparue
- **La fiche entreprise mélangeait deux temporalités.** Le bandeau (trésorerie, marge,
  stock) lit l'état **actuel** ; le bilan porte sur la partie explorée. Tant que la
  partie tourne les deux coïncident, mais après un Stop `reset_entities()` retire une
  trésorerie au hasard et vide les inventaires. Le bandeau est maintenant intitulé
  « état actuel », et un avertissement explicite apparaît quand la partie est une archive

### Tests
- 10 tests de plus : découpage d'une longue partie, trous de série (une ligne se coupe,
  un total continue), moyennes par groupe, flux positifs et négatifs, absence de lien
  vers une entreprise supprimée, pastille pour une mesure isolée
- 145 tests au total

### Docs
- `CLAUDE.md` : le mode formation passe en **version allégée** (questions avant, quiz
  après ; plus de trous `TODO(formation)` ni de verrou final). Le protocole complet
  n'était plus appliqué depuis plusieurs tâches — un fichier de règles qui décrit autre
  chose que la pratique est pire qu'une règle absente
- `docs/notes.md` : deux sujets ajoutés (ce qui est écrasé contre ce qui s'empile en
  base ; pourquoi un index par colonne ne suffit pas)
- `docs/design-system.md`, `docs/features.md`, `TODO.md` mis à jour

### Notes
- Toujours aucune écriture ni migration : les courbes sont calculées à la lecture
- Limite mesurée ce jour : sur une partie de 4,4 M de transactions, les agrégations
  d'une fiche produit coûtent 915 ms (défaut n°3 de `TODO.md`). Sur une partie de
  taille normale, les pages répondent en ~16 ms
- **Une courbe de trésorerie est en réalité possible** sur la partie en cours — le
  budget ne bouge que par trois opérations, toutes enregistrées, donc il se remonte à
  l'envers depuis la valeur actuelle. Impossible en revanche sur une archive, dont
  l'ancrage a été réinitialisé. Non implémenté : le résultat cumulé donne la même
  lecture et vaut pour les deux cas

## [1.11.0] — Fiches entreprise, produit et transaction : tout devient cliquable — 2026-08-06

Suite de la 1.10.0. Les ticks étaient consultables, mais les noms qu'ils affichaient
restaient du texte mort. Chaque entité a maintenant sa page, et toutes se renvoient les
unes aux autres : d'un tick on ouvre une entreprise, de là un produit, de là une
transaction, et de la transaction on revient au tick. Toujours en lecture seule —
le moteur de simulation n'a pas été touché.

### Added
- Page **`/companies/{id}`** : identité (trésorerie, marge, taux d'imposition), **bilan de
  la partie** (achats − ventes − charges = résultat), stock détenu produit par produit,
  relevé des mouvements paginé, et détail des dernières charges prélevées
- Page **`/products/{id}`** : prix de base, prix constatés **du plus bas au plus haut de
  chaque côté du marché** (l'écart à l'achat mesure l'inflation subie, l'écart à la vente
  mesure les marges), **classement de qui a acheté et de qui a vendu**, historique des
  événements subis directement ou via sa catégorie, transactions paginées
- Page **`/transactions/{id}`** : la décomposition du prix. Sur un achat, prix de base
  contre prix payé et le rapport entre les deux ; sur une vente, la marge de l'entreprise
  et le prix d'achat correspondant. Plus les événements en vigueur sur ce tick
- Les noms d'entreprises, de produits et les numéros de tick sont **cliquables partout**,
  y compris dans les ventes dépliées et le tableau des charges de la page tick
- Filtres d'affichage `money` et `qty` : les montants s'écrivent en français
  (`103 960,30 €`) avec des espaces insécables, pour qu'un « € » ne parte jamais seul
  à la ligne
- Méthodes de lecture ajoutées aux dépôts : `get_by_id`, `get_movements_for_company`,
  `summary_for_company`, `get_for_product`, `summary_for_product`,
  `companies_for_product` (transactions), `get_by_target` (événements),
  `summary_for_company` (charges)

### Fixed
- **`count_total()` chargeait toutes les transactions en mémoire pour les compter**
  (`len()` sur le résultat). Sur une partie longue — 4,4 millions de lignes en base —
  cela construisait des millions d'objets Python, sur une route que le tableau de bord
  interroge toutes les 3 secondes. Remplacé par un `COUNT(*)` fait par PostgreSQL,
  ainsi que `count_by_type()`
- Le nombre de charges affiché sur la fiche entreprise venait de la longueur de la liste
  affichée (plafonnée à 20) et non de la base : il annonçait « 20+ » au lieu du compte réel

### Changed
- `summary_for_product` renvoie ses résultats sous les clés `purchases` / `sales` plutôt
  que les sigles `B2B` / `B2C` — les pages parlent des deux côtés d'un échange
- Le tableau des transactions, la pagination, le fil d'Ariane et l'affichage d'un
  événement vivent désormais dans `app/web/templates/_macros.html` : quatre pages les
  partagent, une colonne se change à un seul endroit
- `tick_not_found.html` remplacé par `not_found.html`, générique aux quatre pages

### Tests
- `tests/unit/test_entity_pages.py` : 13 tests — séparation des deux côtés du marché,
  étanchéité entre entreprises et entre parties, classement par volume, compte réel des
  charges, bornes de la pagination, format français des montants
- 135 tests au total

### Docs
- `docs/features.md` mis à jour

### Notes
- Aucune écriture, aucune migration, aucun changement du moteur : uniquement des
  méthodes de lecture et des gabarits
- Limite connue : on n'explore que la partie la plus récente. Il n'existe pas encore
  d'annuaire des entreprises et des produits — on y accède en cliquant depuis un tick

## [1.10.0] — Exploration : voir tout ce qui s'est passé dans un tick — 2026-08-05

Les données de chaque tick étaient conservées depuis toujours — vérifié en conditions
réelles : au tick 11 622, le tick 10 avait encore ses 57 transactions, son événement et
ses 20 prélèvements. Il manquait seulement un chemin pour les lire.

### Added
- Page **`/explore`** (onglet « Explorer ») : les 40 derniers ticks avec leurs compteurs,
  et un champ pour aller directement à un tick précis
- Page **`/ticks/{n}`** : tout ce qui s'est passé pendant un tick — résumé, achats aux
  fournisseurs en entier, **ventes regroupées par produit et dépliables** (on y découvre
  les marges propres à chaque entreprise), événements déclenchés, charges prélevées,
  journal du tick, et navigation vers le tick précédent ou suivant
- Le numéro de tick du journal devient un lien vers la page du tick — la porte d'entrée
  entre le direct et l'exploration
- Méthodes de lecture ajoutées aux dépôts (`get_by_number`, `neighbours`,
  `get_by_start_tick`, `get_active_at_tick`, `get_by_tick`, `name_map`)

### Fixed
- **Deux parties peuvent contenir un tick portant le même numéro.** Quand la simulation
  était à l'arrêt, les pages n'appliquaient plus de filtre de partie et **mélangeaient
  silencieusement deux parties** (39 achats affichés au lieu de 24). Les pages se calent
  désormais sur la partie en cours, ou à défaut sur la plus récente en base, et affichent
  clairement laquelle est explorée

### Tests
- `tests/unit/test_explore_run_scope.py` : 6 tests garantissant qu'une page ne mélange
  jamais deux parties — 122 tests au total

### Notes
- **Lecture seule** : aucune écriture, aucune migration, aucune modification du moteur ni
  des règles
- Performances mesurées sur 2,4 millions de transactions : une page de tick s'affiche en
  **15 ms**, aucun index à ajouter
- Limité à une partie à la fois. Les entreprises créées dynamiquement étant supprimées au
  Stop, une partie ancienne afficherait des identifiants nus à la place de certains noms

## [1.9.0] — Thème « Registre » et code couleur du vocabulaire — 2026-08-03

### Added
- **Charte visuelle documentée** : `docs/design-system.md` — polices, surfaces, et surtout
  le tableau **type de mot → couleur**, qui fait autorité
- **Un code couleur par type de mot**, appliqué partout de la même façon : entreprise
  (vert profond), fournisseur (bronze), produit (encre), catégorie (ardoise), montant
  (serif), alerte (oxblood), tick (chasse fixe discrète), paramètre technique (pastille
  monospace), exemple (pastille vert d'eau). Une classe CSS par type — `.w-company`,
  `.w-amount`, `.w-alert`…
- `<code>` reçoit automatiquement le traitement « paramètre technique », sans classe

### Changed
- **Thème « Registre »** en remplacement de « Vitamines » : serif pour les titres et
  **tous les chiffres** (les montants deviennent comparables d'une ligne à l'autre),
  sans-serif pour l'interface, chasse fixe pour le technique. Encres sourdes
- Les polices passent par des variables (`--font-display`, `--font-ui`, `--font-mono`) :
  aucune police téléchargée, Georgia assure le repli. Installer Source Serif 4 / Public
  Sans / JetBrains Mono suffit à améliorer le rendu, sans modifier une ligne
- Cartes statistiques sobres : fond blanc, bordure fine, la couleur porte le chiffre

### Fixed
- **Les changements de style pouvaient rester invisibles** : la feuille était servie sans
  numéro de version ni `Cache-Control`, donc les navigateurs affichaient une copie
  périmée. Elle est désormais versionnée (`style.css?v=1.9.0`) depuis `app/version.py`
- `/health` et l'OpenAPI annonçaient encore la version `1.0.0` alors que le projet était
  en 1.8.0 — même source unique, corrigée du même coup

### Notes
- Les noms d'entreprises et de produits **dans le journal** ne sont pas encore colorisés :
  les messages sont du texte libre en base. Documenté comme limite dans
  `docs/design-system.md`, à reprendre si le besoin se confirme

## [1.8.0] — Page Configuration compréhensible — 2026-08-03

Les réglages étaient 25 boîtes à chiffres sans contexte : « Taux de restock : 0,3 » ne
disait ni 30 % de quoi, ni ce qui changeait si on montait la valeur.

### Added
- `app/config/settings_catalog.py` : catalogue des réglages du socle — libellé, unité,
  explication et **exemple concret calculé à partir des valeurs en vigueur**. L'exemple est
  une fonction, pas une phrase figée : changer le stock maximum recalcule tout seul
  « 0,30 × 500 = +150 unités par produit et par tick »
- Chaque réglage affiche désormais son unité, ce qu'il fait, et sa traduction en français :
  « 0,60 → environ 6 entreprises sur 10 achètent à chaque tick », « un Café à 8 € passerait
  entre 8,80 € et 12,00 € », « un fournisseur à 400 unités tomberait entre 160 et 320 »
- Les paires min/max sont réunies **sur une seule ligne** au lieu de deux réglages
  d'apparence indépendante
- Le tableau des événements gagne une colonne « Effet » qui dit ce que chaque type provoque
- `tests/unit/test_settings_catalog.py` : 10 tests — cohérence du catalogue avec l'objet
  settings et avec l'API de configuration (un champ affiché doit être acceptés par
  `PUT /api/config`), et vérification que chaque exemple se calcule sans erreur

### Changed
- La page Configuration est **entièrement générée** : réglages du socle depuis le
  catalogue, règles optionnelles depuis leur registre. Ajouter un réglage ou une règle
  n'exige plus de toucher au gabarit
- `dynamic_entity_creation_enabled` sort du groupe « Événements », où il n'avait rien à
  faire, pour un groupe « Création dynamique d'entités »

### Fixed
- Les erreurs de validation s'affichaient `[object Object]` : les erreurs de schéma
  arrivent en liste, pas en texte. Le message nomme désormais le champ fautif et explique
  le problème

## [1.7.0] — Règles de gameplay réellement enfichables — 2026-08-02

Une règle optionnelle pouvait déjà être coupée à chaud, mais restait soudée au code :
elle touchait 17 fichiers, et supprimer son module empêchait l'application de démarrer.
Ce n'est plus le cas.

### Changed
- **Le moteur ne connaît plus aucune règle par son nom.** Il ouvre des points d'accroche
  (`HOOK_AFTER_RESTOCK`, `HOOK_AFTER_PURCHASES`, `HOOK_AFTER_SALES`, `HOOK_END_OF_TICK`)
  et exécute ce qui y est branché
- **Une règle vit désormais dans un seul fichier** (`app/simulation/rules/<règle>.py`) :
  description, paramètres, comportement et métriques réunis. Le dossier est parcouru
  automatiquement au démarrage — déposer un fichier ajoute une règle, le supprimer l'enlève
- **La section « Règles optionnelles » de la page Configuration est générée** depuis le
  registre (le type de champ est déduit de la valeur) — une nouvelle règle n'ajoute plus
  aucun HTML
- **Les métriques appartiennent aux règles** : `increment_rule_counter()` /
  `set_rule_gauge()` remplacent les champs codés en dur et disparaissent avec la règle.
  Les noms exposés sont inchangés, les panneaux Grafana existants continuent de fonctionner

### Added
- Garde-fous à l'enregistrement : point d'accroche inconnu, catégorie inconnue et doublon
  sont refusés au démarrage, bruyamment
- Isolation des pannes : une règle qui lève une exception est journalisée et ignorée —
  une règle optionnelle défaillante ne peut pas faire tomber le tick

### Verified
- **Test de détachabilité** : le fichier de la règle « charges d'exploitation » a été
  physiquement supprimé et l'application reconstruite → démarrage normal, simulation
  fonctionnelle (370 transactions), quatre pages en 200, aucune erreur, métriques de la
  règle simplement absentes. Fichier restauré → retour à l'identique
- 106 tests, dont la couverture du mécanisme lui-même (règle activée/désactivée, règle
  défaillante isolée, refus des enregistrements invalides)

### Notes
- Restent volontairement attachés au socle : les migrations de base de données (conçues
  génériques — `charge_type` accueille toute sortie d'argent) et les paramètres de
  `settings.py` (inertes si la règle est absente)

## [1.6.0] — Règles optionnelles + charges d'exploitation — 2026-07-31

### Added
- **Registre de règles optionnelles** (`app/domain/optional_rules.py`) : chaque règle de
  gameplay activable en cours de partie y est décrite une seule fois (identifiant,
  catégorie, description, point d'insertion dans le cycle, paramètres). Cette description
  alimente la page de configuration, la page des règles et les métriques — source de
  vérité unique. Six catégories : `economy`, `supply`, `demand`, `competition`, `chaos`,
  `lifecycle`
- **Règle « Charges d'exploitation »** (catégorie `economy`, activée par défaut) : toutes
  les 10 ticks, chaque entreprise active paie 150 €. Première et seule sortie d'argent du
  marché ; sans elle les trésoreries croissaient indéfiniment (31 M€ mesurés, 11 faillites
  sur 3 834 ticks). Prélèvement synchronisé, placé après les ventes et avant le contrôle
  des faillites
- Métriques : `operating_costs_eur_total`, `operating_cost_levies_total`,
  `companies_insolvent_at_levy`, et `rule_enabled{rule, category}` — cette dernière permet
  de repérer dans Grafana quand une règle a été activée, et donne à un modèle
  d'apprentissage le régime sous lequel les données ont été produites
- Page `/rules` : section « Règles optionnelles » **générée depuis le registre**, avec
  l'état courant de chaque règle et ses paramètres
- Page `/config` : section « Règles optionnelles — Économie »
- Panneau Grafana « Charges d'exploitation prélevées » dans la section Économie
- `docs/simulation-rules.md` : spécification complète de la règle et du mécanisme

### Changed
- Le cycle du tick compte une étape de plus (3 bis), franchie uniquement aux échéances
- `app/simulation/engine.py` : le journal de tick porte le montant prélevé

### Tests
- `tests/unit/test_operating_costs.py` : 14 tests (calendrier des échéances, bascule à
  chaud, cohérence du registre avec les settings, métriques)
- `tests/unit/test_company_charges.py` : 8 tests (cumul par entreprise, classement,
  isolation entre parties, survie de l'historique à la suppression d'une entreprise)
- 85 tests au total

- Journalisation des bascules de règle (`⚙️ Règle activée/désactivée : …`) avec les champs
  structurés `rule`, `category`, `enabled` — on peut retrouver après coup pourquoi les
  courbes ont changé de forme
- Panneau Grafana « Régime — règles optionnelles actives » (frise temporelle) : quelles
  règles étaient actives et quand, à lire en parallèle des courbes économiques
- **Table `company_charges`** (migration Alembic 0003) : une ligne par entreprise et par
  échéance — le registre qui permet de savoir combien telle entreprise a payé et quand,
  ce que les métriques agrégées ne peuvent pas dire. `company_id` sans clé étrangère et
  nom dénormalisé, pour que l'historique survive à la suppression des entreprises au Stop ;
  champ `charge_type` extensible aux futures sorties d'argent
- Endpoints `GET /api/companies/charges` (classement par montant payé, entreprises
  disparues incluses) et `GET /api/companies/{id}/charges` (détail échéance par échéance),
  tous deux avec `?all_runs=true`
- **Taux d'imposition par entreprise** (migration 0004, colonne `companies.tax_rate`) :
  `charge = montant global × taux de l'entreprise`. Toutes naissent à 1.0 — tout le monde
  paie pareil au départ — et de futurs événements fiscaux pourront faire diverger une
  entreprise sans toucher les autres. Choisi comme **taux** et non comme montant figé pour
  que le réglage global continue de piloter le marché en préservant les écarts relatifs.
  Bornes 0.0 à 5.0
- `apply_tax_rate_change()` : point d'entrée unique pour toute modification de taux, avec
  **raison obligatoire** et écriture au journal (`🧾 Taux d'imposition majoré : … (raison)`).
  Un taux ne peut pas bouger sans laisser trace de ce qui s'est passé et pourquoi
- Les lignes du registre portent désormais `base_amount` et `tax_rate` :
  `amount = base_amount × tax_rate`, donc une ligne s'explique elle-même des mois plus tard
- Remise à 1.0 au Stop, comme les budgets et inventaires ; les entreprises dont le taux
  avait été modifié sont listées dans les logs techniques (`tradesim.reset.tax_rates`)
- Métriques `tax_rate_avg`, `tax_rate_max`, `companies_taxed_above_standard` et panneau
  Grafana « Dispersion fiscale »
- Endpoint `GET /api/companies` : état courant de chaque entreprise, **taux d'imposition
  inclus** — sans lui, le taux n'était consultable nulle part

### Fixed (audit d'architecture)
- **Bug de traçabilité** dans la remise à zéro au Stop : les « anciens taux » journalisés
  valaient tous 1.0, car la liste conservait des références aux objets que la boucle venait
  de réinitialiser. Les valeurs sont désormais copiées avant la mutation
- Les invariants de taxation (`DEFAULT_TAX_RATE`, bornes, `clamp_tax_rate()`) vivaient dans
  `app/simulation/actions.py` ; ils sont remontés dans `app/domain/rules.py`, seule couche
  prévue pour les invariants métier selon `docs/architecture.md`

### Fixed (audit avant livraison)
- Les libellés des paramètres étaient codés en dur dans le gabarit de la page Règles : à la
  deuxième règle, ses paramètres se seraient affichés sans description. Ils sont désormais
  portés par le registre (`OptionalRule.parameters`), qui devient réellement auto-descriptif
- Une échéance survenant sans aucune entreprise active incrémentait quand même le compteur
  d'échéances ; `operating_cost_levies_total` ne compte plus que les échéances ayant
  effectivement prélevé quelqu'un
- `tradesim_rule_enabled` disparaissait quand la simulation était arrêtée (la métrique
  n'était alimentée que pendant un tick). L'état d'une règle relève de la configuration :
  il est maintenant rafraîchi par l'endpoint `/metrics` lui-même, donc toujours publié

### Verified
- Calibrage **corrigé après expérimentation** : la valeur théorique (500 €) faisait
  s'effondrer un marché neuf (8 entreprises → 3 au tick 40) ; 150 € produit une sélection
  initiale puis un marché stable qui se renouvelle. Détail et méthode dans
  `docs/simulation-rules.md`
- **Endurance 500 ticks** : aucune erreur, 50 échéances exactes, durée de tick stable
  (365–690 ms, sans dérive), renouvellement équilibré (17 faillites / 18 créations).
  Limite identifiée et documentée : la trésorerie continue de croître, car une charge fixe
  ne régule pas des profits proportionnels à la part de marché — A1 est nécessaire mais
  pas suffisante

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
