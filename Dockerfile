# TradeSim — image applicative
# Build : docker compose build   (ou : docker build -t tradesim .)
FROM python:3.12-slim

WORKDIR /app

# Dépendances d'abord (couche cachée tant que requirements.txt ne change pas)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Applique les migrations puis démarre le serveur
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
