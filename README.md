# TradeSim

Simulateur de marché économique artificiel. Génère en temps réel des transactions, événements et métriques dans un cycle fournisseur → entreprise → client.

## Démarrage rapide — Docker (recommandé)

> Instructions vérifiées le **09/07/2026** (Docker 26.x, image `python:3.12-slim`, PostgreSQL 16).

Seul prérequis : Docker (avec le plugin Compose).

```bash
docker compose up --build
```

C'est tout. La commande construit l'image, démarre PostgreSQL, applique les migrations Alembic, remplit la base au premier lancement (seed) et démarre le serveur.

- UI : http://localhost:8000
- API interactive : http://localhost:8000/docs
- Arrêter : `Ctrl+C` (ou `docker compose down` ; ajouter `-v` pour supprimer aussi les données)

Les données PostgreSQL persistent entre deux lancements dans le volume `tradesim_pgdata`.

## Installation manuelle (développement)

> Instructions vérifiées le **09/07/2026** (Python 3.12, PostgreSQL 16).

Prérequis : Python 3.11+ et PostgreSQL en cours d'exécution localement.

```bash
# 1. Créer un environnement virtuel
python -m venv .venv
source .venv/bin/activate      # Linux / macOS
.venv\Scripts\activate         # Windows

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Créer la base de données PostgreSQL
psql -U postgres -c "CREATE DATABASE tradesim;"

# 4. Configurer les variables d'environnement
cp .env.example .env
# Éditer .env — au minimum, renseigner DATABASE_URL
```

## Démarrage

```bash
# Appliquer les migrations
alembic upgrade head

# Lancer l'application
uvicorn app.main:app --reload
```

Ouvrir `http://localhost:8000` dans le navigateur.

Au premier démarrage, la base est automatiquement remplie : 3 catégories, 12 produits, 5 fournisseurs, 8 entreprises.

## Utilisation

| Action | Comment |
|---|---|
| Démarrer la simulation | Clic sur **Start** dans le dashboard |
| Mettre en pause | Clic sur **Pause** — l'état est conservé |
| Reprendre | Clic sur **Resume** |
| Stopper et réinitialiser | Clic sur **Stop** — remet tout à zéro |
| Modifier les paramètres | Page `/config` — prend effet dès le prochain tick |

Le journal métier se met à jour en temps réel (polling toutes les 3 secondes).

## Configuration

Tous les paramètres sont modifiables sans redémarrage via la page `/config` ou `PUT /api/config`.

| Paramètre | Défaut | Description |
|---|---|---|
| `tick_duration_seconds` | `3` | Durée réelle d'un tick |
| `company_purchase_probability` | `0.6` | Probabilité d'achat par entreprise par tick |
| `supplier_restock_rate` | `0.3` | Rechargement fournisseurs (% du max par tick) |
| `event_product_inflation_probability` | `0.10` | Proba. inflation produit par tick (0–1) |
| `event_category_embargo_probability` | `0.05` | Proba. embargo catégorie par tick (0–1) |
| `dynamic_entity_creation_enabled` | `true` | Active la création de nouvelles entités |

Chaque type d'événement dispose de son propre `enabled` (bool) et `probability` (0–1), configurables indépendamment. Voir `docs/simulation-rules.md` pour la liste complète des paramètres.

## API

| Endpoint | Description |
|---|---|
| `POST /api/simulation/start` | Démarre |
| `POST /api/simulation/pause` | Pause |
| `POST /api/simulation/resume` | Reprend |
| `POST /api/simulation/stop` | Stop + reset complet |
| `GET /api/status` | État courant + stats |
| `GET /api/transactions?limit=50&offset=0` | Historique paginé des transactions |
| `GET /api/events` | Événements actifs |
| `GET /api/logs` | Journal métier (UI) |
| `GET /api/config` | Configuration actuelle |
| `PUT /api/config` | Modifier la configuration |
| `GET /metrics` | Métriques Prometheus |
| `GET /health` | Health check (inclut ping DB) |

Documentation interactive : `http://localhost:8000/docs`

## Tests

```bash
pytest
pytest --cov=app tests/
```

## Architecture

```
app/
├── domain/        # Entités et règles métier (Python pur, sans ORM)
├── simulation/    # Moteur de tick, randomisation, état, runner asyncio
├── events/        # Définitions, effets, déclenchement probabiliste
├── persistence/   # Modèles SQLModel, repositories
├── api/           # Routes FastAPI (aucune logique métier)
├── web/           # Templates Jinja2, routes UI
├── config/        # Pydantic Settings (.env)
├── logging/       # Logs JSON (structlog) + journal DB lisible
└── observability/ # Métriques format Prometheus
```

Voir `docs/architecture.md` pour le détail complet.

## Objectifs du projet

TradeSim est à la fois un laboratoire technique et une base extensible pour :
Docker · Kubernetes · Kafka · Grafana + VictoriaMetrics · MLOps · KDB (séries temporelles)
