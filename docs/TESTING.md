# Tests

## Backend (pytest)

Les tests se trouvent dans `backend/tests/` (models, RBAC, API, concurrence, intégration).

```bash
cd backend
python -m pytest                 # toute la suite
python -m pytest tests/test_billing_api.py::test_invoice_create_with_auto_reference -q
python -m pytest --cov=app       # couverture (si pytest-cov installé)
```

- **Fixture `app`** (session) : crée l'app Flask en mode `testing`, recrée la base, lance `ensure_base_data`.
- **Fixture `_reset_db`** (autouse) : réinitialise la base entre chaque test (isolation).
- **Fixture `auth_headers`** : retourne un helper de login pour chaque rôle (`admin`, `directeur`, `resp_prod`, `magasinier`, `qualite`, `commercial`, `comptable`, `operateur`).
- Base de test : `TEST_DATABASE_URL` (`postgresql://gestboulan:gestboulan@localhost:5434/gestboulan_test`).

### Tests d'intégration notables
- `test_sales_stock_integration.py` : réservation/livraison/annulation → mouvements de stock.
- `test_billing_accounting_auto.py` : génération automatique des écritures facture + règlement.
- `test_production_quality_auto.py` : création automatique des contrôles qualité.
- `test_tax_configurable.py` : TVA configurable via `TaxRate`.
- `test_medium_fixes.py` : comptes de tiers auto-créés, rejet des quantités négatives.
- `test_stock_concurrency.py` : mouvements concurrents (FOR UPDATE).

## Frontend (Vitest + RTL, Playwright)

```bash
cd frontend
npm run test        # unitaires (Vitest + React Testing Library)
npm run test:e2e    # Playwright (si configuré)
```

Cible de couverture minimale recommandée : 80 %.

## Bonnes pratiques

- Un test par comportement ; privilégier l'API (contexte request) pour exercer le RBAC et l'audit.
- Ne pas supposer l'ordre d'exécution des tests : chaque test doit être autonome (la fixture `_reset_db` garantit l'isolation).
