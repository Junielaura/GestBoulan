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

## Référentiels (jalon 2)

### Modèles
- `Unit` (code, label) — unités de mesure (kg, L, pièce, boîte)
- `ProductCategory` / `RawMaterialCategory` (code, label, description)
- `Product` (`is_finished=True`) — produits finis (référence unique, prix de vente, stock_min/alert)
- `RawMaterial` (`is_finished=False`) — matières premières (référence unique, prix d'achat)

Tous les modèles utilisent une suppression logique (`is_active`, `deactivated_at`) et sont audités.

### Schémas (marshmallow)
Validation : longueur des champs, prix ≥ 0, codes/références uniques (409 CONFLIT).

### Service générique
`reference_service.py` : CRUD générique paramétrable par modèle, avec :
- Vérification unicité (`UNIQUE_HANDLERS`)
- Validation FK (`_validate_fks`)
- Protection catégorie en usage (`_guard_category_in_use` → 409 CATEGORY_IN_USE)
- Suppression logique via `soft_delete()` / `reactivate()`
- Audit sur chaque opération

### Permissions
- `unit.*`, `product_category.*`, `raw_material_category.*` — toutes permissions CRUD
- RBAC : admin (tout), responsable_production (produit, catégorie), magasinier (matières, unités), opérateur (lecture seule), etc.

### API
- `/api/v1/products`, `/raw-materials`, `/product-categories`, `/raw-material-categories`, `/units`
- GET (liste avec pagination, filtre `is_active`, recherche `search`)
- POST (création) → 201
- GET `/{id}` (détail)
- PUT `/{id}` (mise à jour) → 200
- DELETE `/{id}` (soft-delete) → 200
- POST `/{id}/reactivate` (réactivation) → 200
