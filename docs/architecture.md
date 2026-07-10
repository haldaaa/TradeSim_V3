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
app/domain/         Entités métier, règles, invariants
app/simulation/     Moteur de tick, orchestration du cycle, randomisation, exécution des actions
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

## Règle de décision

Toute décision d'architecture doit être justifiée par un besoin actuel ou une compatibilité future réaliste. Jamais par de la suringénierie abstraite.
