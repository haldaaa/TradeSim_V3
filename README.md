# TradeSim

**An artificial market simulator — a personal tech sandbox for plugging in and experimenting with real-world tooling.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-53%20passing-brightgreen)

TradeSim simulates an artificial economic market: suppliers restock, companies buy from suppliers (B2B), an abstract customer market consumes goods (B2C), and random events (inflation, embargoes, shortages) shake prices and stocks — all in real time, tick by tick.

The simulation itself is deliberately simple. The point of the project is everything **around** it: clean modular architecture, real persistence, structured logging, metrics, containerization — a living data generator I use as a sandbox to learn and plug in production-grade tools (Prometheus, Grafana, and more to come).

![Dashboard](docs/img/dashboard.png)

*...and every metric it produces, live in Grafana (provisioned automatically — see [Observability](#observability)).*

## Features

- **Tick-based engine** — asyncio loop, one tick every 3 s (configurable), deterministic 8-step cycle
- **Market actors** — category-specialized suppliers, budget-constrained companies (with bankruptcy), an abstract consumer market
- **7 event types** — product/category inflation, stock drops, embargoes, unavailability; each independently toggleable with its own per-tick probability
- **Dynamic entities** — new companies and suppliers can spawn mid-run (probabilistic, capped)
- **Simulation runs** — every start creates a run; stop resets entities to seed state while **preserving full history** per `run_id`
- **Live web dashboard** — status, stats, human-readable business journal (3 s polling), start/pause/resume/stop controls
- **Hot-reload config** — every parameter tunable at runtime from the UI or `PUT /api/config`, no restart needed
- **Structured JSON logs** — separate `tech` and `business` loggers (structlog), aggregation-ready
- **Prometheus metrics** — `GET /metrics`: ticks, B2B/B2C transactions, events, bankruptcies, active entities
- **53 automated tests** — business rules, engine lifecycle, events, API routes

## Quick start

> Instructions verified on **2026-07-10** (Docker 26.x, `python:3.12-slim`, PostgreSQL 16).
> Only requirement: Docker with the Compose plugin.

```bash
git clone https://github.com/haldaaa/TradeSim_V3.git
cd TradeSim_V3
docker compose up --build
```

That single command builds the image, starts PostgreSQL, applies the Alembic migrations, seeds the database on first launch (3 categories, 12 products, 5 suppliers, 8 companies) and starts the server.

| | |
|---|---|
| Dashboard | http://localhost:8000 |
| Configuration | http://localhost:8000/config |
| Market rules | http://localhost:8000/rules |
| Live metrics (Grafana embedded) | http://localhost:8000/observability |
| Interactive API docs | http://localhost:8000/docs |
| Raw Prometheus metrics | http://localhost:8000/metrics |
| Grafana (standalone) | http://localhost:3000 — admin / admin |

Click **Start** on the dashboard and watch the market live. Stop the stack with `Ctrl+C` or `docker compose down` (add `-v` to also wipe the data — PostgreSQL data persists between launches in the `tradesim_pgdata` volume).

## How a tick works

```
1. Tick starts
2. Suppliers restock (+X% of max stock, every active supplier)
3. Companies decide to buy (probabilistic, budget & stock constraints)  → B2B transactions
4. Customer market consumes company inventories (random rate)           → B2C transactions
5. Operating costs charged (optional rule, on levy ticks only)          → money leaves
6. Events may trigger (per-type probability), expired events deactivate
7. Dynamic entities may spawn (new company / supplier)
8. Tick state persisted
9. Logs & metrics emitted
```

Business invariants are enforced and unit-tested: no purchase without budget, no purchase of embargoed/unavailable products, no overselling stock, and the price recorded on a transaction is the price **active at that moment** (inflation included).

## Configuration

Every parameter is editable at runtime from the `/config` page (or `PUT /api/config`) — purchase probability, consumption rates, restock rate, per-event probabilities, bankruptcy threshold, and more.

![Configuration](docs/img/config.png)

Startup defaults come from `.env` (see [`.env.example`](.env.example) — fully documented). Full parameter reference: [`docs/simulation-rules.md`](docs/simulation-rules.md).

## API

| Endpoint | Description |
|---|---|
| `POST /api/simulation/start` | Start a new run |
| `POST /api/simulation/pause` / `resume` | Pause / resume the ticker |
| `POST /api/simulation/stop` | Close the run, reset entities (history is kept) |
| `GET /api/status` | Current state + key stats |
| `GET /api/transactions?limit=50&offset=0` | Paginated transaction history |
| `GET /api/events` | Events of the current run |
| `GET /api/companies` | Current state of every company, tax rate included |
| `GET /api/companies/charges` | What each company has paid, cumulated (biggest payer first) |
| `GET /api/companies/{id}/charges` | Charge-by-charge history for one company |
| `GET /api/logs` | Human-readable business journal |
| `GET /api/config` / `PUT /api/config` | Read / hot-update parameters |
| `GET /metrics` | Prometheus-format metrics |
| `GET /health` | Health check (includes DB ping) |

## Observability

The app is built to be observed:

- **Metrics** — `GET /metrics` exposes Prometheus-format counters and gauges, ready to be scraped
- **Logs** — every technical and business event is a structured JSON line on stdout (`structlog`), e.g.:
  ```json
  {"event": "tradesim.journal", "message": "Éden Commerce achète 9x Huile à Atlas Solutions (45.0€)",
   "run_id": 1, "product_id": 3, "quantity": 9, "unit_price": 5.0, "logger": "business",
   "level": "info", "timestamp": "2026-07-09T21:33:19.500213Z"}
  ```
- **Journal** — business events are also written to a DB table and rendered in the dashboard
- **Business metrics** — `/metrics` exposes 33 series: money in and out (EUR), company cash,
  effective price per product, price index, stock per category, shortages, active events per
  type, and rejected purchases *with their reason* (`budget` / `stock` / `inventory`).
  Labels are deliberately bounded — 12 products, 3 categories, 7 event types
- **Prometheus + Grafana** — included in the compose stack: Prometheus scrapes `/metrics` every 5s,
  and a provisioned-as-code Grafana dashboard (18 panels across 7 sections, each documented)
  is ready at http://localhost:3000 (admin/admin) — zero manual setup
- **Embedded in the app** — the *Métriques* tab renders that dashboard right inside TradeSim
  (light theme, kiosk mode), so the simulation and its monitoring live at the same address
- **Everything explained** — [`docs/observability.md`](docs/observability.md) covers the whole
  chain, the metric catalogue with its source in the code, and how to read every panel

![Grafana dashboard](docs/img/grafana.png)
*Grafana dashboard provisioned as code — market activity, engine cadence and bankruptcies, live.*

Next on the roadmap: richer business metrics (money flow, prices, stocks), then VictoriaMetrics for long-term storage.

## Architecture

Modular monolith — strict separation of concerns, no business logic in the API routes:

```
app/
├── domain/        # Entities & business rules (pure Python, no ORM)
├── simulation/    # Tick engine, randomizer, state machine, asyncio runner
├── events/        # Event definitions, effects, probabilistic trigger
├── persistence/   # SQLModel models, repositories, Alembic migrations, seed
├── api/           # FastAPI routes (thin — no business logic)
├── web/           # Jinja2 templates, dashboard & config pages
├── config/        # Pydantic Settings (.env)
├── logging/       # Structured JSON logging (structlog) + DB journal
└── observability/ # Prometheus-format metrics
```

Details: [`docs/architecture.md`](docs/architecture.md) · Feature inventory & spec compliance: [`docs/features.md`](docs/features.md)

## Local development (without Docker)

<details>
<summary>Manual setup — Python 3.11+ and a local PostgreSQL required</summary>

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
.venv\Scripts\activate           # Windows

pip install -r requirements.txt

psql -U postgres -c "CREATE DATABASE tradesim;"
cp .env.example .env             # then set DATABASE_URL

alembic upgrade head             # apply DB migrations
uvicorn app.main:app --reload    # start the dev server
```

</details>

## Tests

```bash
pytest                    # 53 tests: rules, engine, events, API
pytest --cov=app tests/
```

## Roadmap

- [x] V1 — engine, events, API, dashboard, tests, metrics *(2026-04)*
- [x] Docker packaging — one-command launch *(2026-07)*
- [x] Prometheus + Grafana (metrics visualization, dashboard provisioned as code) *(2026-07)*
- [x] Business metrics — money flow, prices, stocks, per-event-type labels *(2026-07)*
- [ ] VictoriaMetrics (long-term metrics storage)
- Open sandbox — future candidates: Kafka, Kubernetes, MLOps on generated data…

## About this project

TradeSim is my personal learning lab: a small but realistic application whose job is to continuously generate data (transactions, events, logs, metrics), so that any tool from the modern infrastructure ecosystem can be plugged into it and evaluated against something that actually moves. Built with a documentation-first workflow — specs, architecture decisions and simulation rules live in [`docs/`](docs/).
