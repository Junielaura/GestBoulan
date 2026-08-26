# GestBoulan — ERP de gestion d'une usine de boulangerie & agroalimentaire

Application de gestion intégrée (ERP/MRP) pour une usine de production de pains,
gâteaux, biscuits, viennoiseries et friandises : approvisionnement, matières premières,
recettes, stock, production, lots, qualité, clients, commandes, livraisons,
facturation, paiements, comptabilité, reporting.

## Stack

- Backend : Python 3.13, Flask, SQLAlchemy, PostgreSQL, JWT, Celery, Redis
- Frontend : Next.js, TypeScript, Tailwind CSS, shadcn/ui, RTK Query
- Infra : Docker Compose

## Démarrage rapide (développement)

```bash
# 1. Copier l'environnement
cp .env.example .env

# 2. Démarrer l'infrastructure (base de données + cache)
docker compose up -d postgres redis
docker compose exec postgres psql -U gestboulan -c "CREATE DATABASE gestboulan_test;"

# 3. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export FLASK_APP=run.py
flask db upgrade
flask seed-demo   # (jalon suivants) ou import du seed de base dans la console
python run.py
# API sur http://localhost:5000  — /health, /api/v1/auth/login

# 4. Tests
python -m pytest
```

## Comptes de démonstration (NE JAMAIS utiliser en production)

| Utilisateur | Mot de passe | Rôle |
|---|---|---|
| admin | Admin@123456 | Administrateur |
| directeur | Directeur@123456 | Directeur |
| resp_prod | Production@123456 | Responsable production |
| magasinier | Magasinier@123456 | Magasinier |
| qualite | Qualite@123456 | Responsable qualité |
| commercial | Commercial@123456 | Commercial |
| comptable | Comptable@123456 | Comptable |
| operateur | Operateur@123456 | Opérateur |

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Base de données](docs/DATABASE.md)
- [API REST](docs/API.md)
- [Sécurité](docs/SECURITY.md)
- [Comptabilité](docs/ACCOUNTING.md)
- [Production](docs/PRODUCTION.md)
- [Stock](docs/STOCK.md)
- [Déploiement](docs/DEPLOYMENT.md)
- [Tests](docs/TESTING.md)
- [Guide Utilisateur](docs/USER_GUIDE.md)
