# Architecture

## Objectif architectural

La V1 doit rester un monolithe modulaire — simple à lancer, simple à comprendre, simple à faire évoluer, avec des frontières internes propres.

## Principes

- Séparer le domaine métier du web
- Séparer le moteur de simulation de l'API
- Séparer la persistance de la logique métier
- Séparer les événements du cœur du moteur quand c'est pertinent
- Séparer les logs métier des logs techniques
- Garder le code lisible et testable

## Découpage

```
app/domain/         Entités métier, règles, invariants, registre des règles optionnelles
app/simulation/     Moteur de tick, orchestration du cycle, randomisation, exécution des actions
app/simulation/rules/  Règles optionnelles enfichables — un fichier par règle, chargé automatiquement
app/events/         Définitions des événements, application des effets, journalisation associée
app/persistence/    Modèles de persistance, accès base de données, repositories
app/api/            Routes FastAPI — contrôle, consultation, configuration
app/web/            Templates, rendu UI serveur, logique légère de présentation
app/config/         Configuration applicative et paramètres métier
app/logging/        Logs structurés, logs métier, logs techniques
app/observability/  Métriques, instrumentation, compatibilité Prometheus
tests/              Unitaires, API, intégration
```

## Périmètre V1

La V1 doit couvrir :
- Structure applicative
- Moteur de simulation minimal
- Persistance minimale
- Interface principale
- Contrôles start/pause/stop
- Configuration simple
- Logs structurés
- Tests de base

## Observabilité — ordre recommandé

1. Logs structurés
2. Métriques internes
3. Prometheus
4. Grafana

VictoriaMetrics est une perspective architecturale, pas une exigence de V1.

## Compatibilité future

Le projet doit rester compatible à long terme avec Docker, Kubernetes, Kafka, VictoriaMetrics, MLOps et KDB — sans que ces sujets dégradent la lisibilité de la V1.

## Règles optionnelles — architecture enfichable

Le moteur de simulation ne connaît aucune règle optionnelle par son nom. Il ouvre des
**points d'accroche** dans le cycle de tick ; les règles déclarent où elles se branchent et
s'enregistrent seules au démarrage.

Conséquence recherchée : ajouter une règle consiste à déposer un fichier dans
`app/simulation/rules/`, la retirer consiste à supprimer ce fichier. Aucun autre fichier ne
mentionne une règle donnée — ni le moteur, ni les gabarits, ni les métriques.

Ce choix répond à une contrainte de long terme : le projet accueillera de nombreuses règles
de gameplay, et une architecture où chacune serait câblée en dur deviendrait ingérable dès
la troisième ou la quatrième.

Détail du mécanisme et de ses garanties : `docs/simulation-rules.md`.

## Règle de décision

Toute décision d'architecture doit être justifiée par un besoin actuel ou une compatibilité future réaliste. Jamais par de la suringénierie abstraite.
