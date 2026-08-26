# Déploiement

## Prérequis

- Docker + Docker Compose (recommandé) ou : Python 3.11+, Node 18+, PostgreSQL 16, Redis 7.

## Via Docker Compose

`docker-compose.yml` définit : `postgres:16`, `redis:7`, `app` (backend gunicorn + build frontend multi-étape). Postgres est exposé sur le port `5434` en dev (attention aux conflits locaux).

```bash
cp .env.example .env   # renseigner SECRET_KEY, DATABASE_URL, CORS_ORIGINS...
docker compose up --build
```

## Backend (manuel)

```bash
cd backend
pip install -r requirements.txt
export APP_ENV=production
flask db upgrade            # applique les migrations Alembic
flask seed-quality-demo     # jeux de démo qualité (optionnel)
flask seed-traceability-demo
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```

## Frontend (manuel)

```bash
cd frontend
npm install
npm run build
# servir le build (Next.js standalone ou un reverse proxy)
```

Variable d'environnement : `NEXT_PUBLIC_API_URL` (base de l'API).

## Variables d'environnement

| Variable | Defaut dev | Description |
|----------|-----------|-------------|
| `APP_ENV` | `development` | `production` active les gardes de sécurité |
| `SECRET_KEY` | `dev-secret-change-me` | secret session/cookies (obligatoire en prod) |
| `JWT_SECRET_KEY` | = SECRET_KEY | signature des JWT |
| `DATABASE_URL` | postgres local 5432 | URI SQLAlchemy (obligatoire en prod) |
| `TEST_DATABASE_URL` | postgres local 5432_test | base des tests |
| `REDIS_URL` | `redis://localhost:6379/0` | stockage sessions/rate-limit |
| `RATELIMIT_STORAGE_URI` | `memory://` | stockage rate-limit (ex. redis) |
| `RATELIMIT_DEFAULT` | `120 per minute` | limite par défaut |
| `CORS_ORIGINS` | `http://localhost:3000` | origines autorisées (virgules) |
| `DEFAULT_TAX_RATE` | (aucun → 0.20) | taux de TVA par défaut si pas de `TaxRate` actif |

## Gardes production

`APP_ENV=production` lève une `RuntimeError` si `SECRET_KEY` ou `DATABASE_URL` sont absents.
