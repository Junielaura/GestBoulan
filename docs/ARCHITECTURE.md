# Architecture

## Vue d'ensemble

Monorepo `GestBoulan/` :
- `backend/` : API REST Flask (architecture en couches)
- `frontend/` : application Next.js (jalon frontend)
- `docs/` : documentation
- `docker-compose.yml` : postgres, redis, backend (frontend, celery, nginx à venir)

## Couches backend

routes (blueprints) → services (règles métier, transactions) → repositories → models
Validation : marshmallow (schemas) côté entrée ; sérialisation côté sortie.
Erreurs : `AppError` centralisées → JSON homogène `{success, error:{code, message, details}}`.

## Dépendances principales (et justification)

| Dépendance | Justification |
|---|---|
| Flask 3 | Framework HTTP demandé au cahier des charges |
| Flask-SQLAlchemy 3 | ORM, intégration SQLAlchemy 2 |
| Flask-Migrate/Alembic | Migrations de schéma |
| Flask-JWT-Extended | Access/refresh tokens JWT, RBAC |
| Flask-Limiter | Rate limiting (protection brute force) |
| Flask-Cors | CORS restrictif |
| marshmallow | Validation & sérialisation |
| psycopg2-binary | Driver PostgreSQL |
| Celery + Redis | Tâches asynchrones (notifications, jobs lourds) |
| flasgger | Documentation OpenAPI/Swagger |
| pytest | Tests unitaires/intégration |

## Sécurité

- Mots de passe hashés (werkzeug, PBKDF2)
- JWT access 15 min / refresh 7 j, rotation, révocation en base
- RBAC côté backend (jamais seulement côté frontend)
- Rate limiting sur login et API
- Secrets via variables d'environnement, `.env.example` versionné
- Transactions SQL pour opérations critiques
