# API REST

Toutes les routes sont préfixées par `/api/v1`. L'authentification utilise JWT (Flask-JWT-Extended) : envoyez `Authorization: Bearer <access_token>`.

## Blueprints (modules)

| Préfixe | Contenu |
|---------|---------|
| `/auth` | login, refresh, me, forgot-password, reset-password, change-password |
| `/users`, `/roles` | gestion des utilisateurs et rôles (CRUD complet : create, read, update, delete) |
| `/settings` | paramètres système, utilisateurs, rôles |
| `/reference` | units, products, raw-materials, product-categories, raw-material-categories |
| `/suppliers` | fournisseurs + contacts |
| `/purchase-orders` | bons de commande |
| `/goods-receipts` | réceptions marchandises (sous /purchase-orders) |
| `/receipts` | réceptions (PUT/DELETE goods-receipts pour receipt.update, receipt.cancel) |
| `/stock` | locations, batches, materials, adjustments, inventories |
| `/recipes` | gammes de fabrication (publish: recipe.publish) |
| `/production` | orders (OF), planning, alerts, work-centers |
| `/quality` | criteria, controls |
| `/traceability` | `/batch/<id>/upstream`, `/batch/<id>/downstream`, `/batch/<id>/block-*`, `/order/<id>` |
| `/sales` | customers, orders, deliveries (sous /sales) |
| `/deliveries` | livraisons (sous /sales) |
| `/billing` | invoices, supplier-invoices, payments, methods, credit-notes, lettrage-stats |
| `/billing/payments` | paiements |
| `/billing/supplier-invoices` | factures fournisseurs |
| `/billing/lettrage-stats` | statistiques de lettrage |
| `/accounting` | accounts, fiscal-years, accounting-periods, journals, taxes, customer-accounts, supplier-accounts, bank-accounts, cash-registers, expenses, entries, reports |
| `/audit` | journal d'audit |
| `/config`, `/health` | config publique (thème), healthcheck |

## Conventions

- **Entrée** : JSON validé par Marshmallow (schémas dans `app/schemas/`).
- **Sortie** : `apiFetch` renvoie `{ success, data, error }`. Les routes Flask renvoient du JSON.
- **Erreurs uniformes** :
  ```json
  { "success": false, "error": { "code": "INSUFFICIENT_STOCK", "message": "...", "details": {} } }
  ```
- **Codes de statut** : `201` création, `200` mise à jour, `409` conflit (`ORDER_NOT_DRAFT`, `INSUFFICIENT_STOCK`, `BATCH_BLOCKED`, `PERIOD_CLOSED`...), `422` validation, `404` introuvable, `401` non authentifié, `403` non autorisé.
- **Pagination** : les listes acceptent `?page=&limit=&search=&is_active=` et renvoient `{ items, total, page, limit }`.
- **Documentation interactive** : Flasgger (Swagger) si activé.

## Exemples de flux

- **Vente** : `POST /sales/customers` → `POST /sales/orders` → `validate` → `reserve` (réserve le stock) → `prepare` → `ready` → `ship` → `POST /sales/deliveries` → `prepare` → `ship` (sort le stock + libère la réservation).
- **Facturation** : `POST /billing/invoices` → `issue` (génère l'écriture comptable) → `POST .../pay` (génère l'écriture de règlement).
- **Production** : `POST /production/orders` → `plan` → `validate` → `prepare` → `start` → `consume` + `produce` → `to-quality` (crée un contrôle qualité par lot) → `complete` → `release`.
