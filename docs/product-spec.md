# Product Specification

## Présentation

TradeSim est une application web persistante qui simule un marché économique artificiel entre plusieurs types d'entités : fournisseurs, entreprises, clients, produits et catégories de produits.

Le projet ne vise pas un réalisme économique fort. Il vise la production de données, événements, transactions, logs, métriques et états exploitables.

## Buts

1. Construire une application simple et fonctionnelle
2. Disposer d'un bac à sable technique modulaire
3. Générer des données pour l'observabilité
4. Disposer d'un projet montrable à un recruteur
5. Préparer des intégrations futures de technologies avancées

## Utilisateur principal

Le porteur du projet lui-même. Usages : observer la simulation, modifier des paramètres, suivre les transactions, analyser les métriques, enrichir le projet par étapes.

## Positionnement V1

La V1 doit être simple, stable, modulaire, lisible et facilement évolutive.

La V1 n'a pas besoin : d'être économiquement réaliste, d'avoir un frontend sophistiqué, d'être distribuée, ni de reprendre automatiquement l'état exact après arrêt.

## Interface attendue

### Page principale
- État global de la simulation
- Statistiques simples
- Journal lisible de la simulation
- Commandes start / pause / stop
- Accès aux paramètres simples

### Configuration
- Durée d'un tick
- Nombre initial d'entités
- Budgets et stocks de départ
- Activation/désactivation de certains événements
- Bornes de randomisation

### Dashboards (après socle V1)
Visualiser : activité des entités, évolution des stocks et prix, volume de transactions, événements, comportements globaux.

## Entités métier

| Entité | Rôle |
|---|---|
| Supplier | Vend du stock, peut se ravitailler |
| Company | Achète aux fournisseurs, a un budget et un inventaire |
| Customer market | Masse abstraite de consommation (pas de clients individuels en V1) |
| Product | Produit physique achetable/vendable |
| Product category | Catégorie utile pour les règles, métriques et événements |
| Transaction | Trace centrale des échanges |
| Event | Modification ponctuelle ou temporaire de l'état du marché |
| Tick | Unité de temps logique de la simulation |

## Contraintes produit

- Le système vit par ticks
- Les décisions principales sont randomisées
- Les prix de base sont fixes et paramétrables
- Les événements modifient l'état du marché
- La traçabilité est obligatoire
- L'application doit rester démontrable et compréhensible
