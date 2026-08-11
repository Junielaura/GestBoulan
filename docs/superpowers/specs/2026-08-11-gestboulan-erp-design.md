# Spec — GestBoulan ERP (usine de boulangerie & agroalimentaire)

**Date :** 2026-08-11
**Statut :** Validé par l'utilisateur
**Référentiel :** cahier des charges `PROMPT MAÎTRE…` + `Cahier_des_charges_ERP_usine_pain_gateaux_friandises.docx`

## 1. Contexte et objectif

Application de gestion intégrée (ERP/MRP) pour une usine agroalimentaire fabriquant pains, baguettes, viennoiseries, gâteaux, biscuits, madeleines, cupcakes et friandises. Le système couvre le cycle complet : approvisionnement → réception → matières premières → stock → recettes → planification → ordres de fabrication → production → lots → contrôle qualité → stock produits finis → commandes clients → livraisons → facturation → paiements → comptabilité → rapports.

L'objectif est un MVP **fonctionnel, sécurisé, transactionnel, traçable, testé, documenté**, avec backend Flask, frontend Next.js et conteneurisation Docker, en français, devise par défaut **FCFA (XAF)**, contexte comptable **OHADA/Cameroun configurable** (aucune règle fiscale hardcodée).

## 2. Portée

### 2.1 Inclus (MVP vertical complet P0)

- Authentification JWT (login, refresh, logout, changement de mot de passe, profil)
- RBAC : 8 rôles, permissions granulaires `module.action`, contrôlées côté backend
- Produits, catégories, unités, emballages
- Matières premières, catégories, lots, dates d'expiration, fournisseurs
- Fournisseurs & achats : demandes → bons de commande → réceptions partielles → entrée stock
- Recettes versionnées + moteur de calcul des besoins (MRP)
- Stock par mouvements : lots, emplacements, réservations, ajustements, inventaires, FEFO, interdiction de stock négatif
- Production : workflow complet, consommations, sorties, pertes, rendement, coût réel, création de lots
- Traçabilité bidirectionnelle (lot matière → OF → lot produit → commande → client)
- Contrôle qualité : critères configurables, blocage/libération des lots
- Clients, commandes, livraisons partielles
- Facturation : factures, avoirs, paiements partiels, créances
- Comptabilité de base en partie double : plan comptable, journaux, périodes/exercices, écritures équilibrées, taxes configurables, dépenses, banque/caisse, génération automatique d'écritures
- Audit log, notifications, dashboards (direction/production/stock), rapports de base
- Tests unitaires, intégration, sécurité ; Docker Compose ; documentation ; seeds de démonstration

### 2.2 Exclu (V2/V3)

Comptabilité analytique avancée et états réglementaires, paie, maintenance industrielle, IoT, e-commerce, IA prédictive, multi-sites avancé, portail client, application mobile, codes-barres/QR actifs (modèle de données préparé).

## 3. Architecture

Monorepo `GestBoulan/` :

```
backend/        Flask + SQLAlchemy 2 + PostgreSQL + Alembic
frontend/       Next.js App Router + TypeScript + Tailwind + shadcn/ui + RTK Query + Recharts
docs/           documentation technique et fonctionnelle
docker-compose.yml
.env.example
README.md
```

### 3.1 Backend — layering strict

```
routes (blueprints) → schemas (marshmallow) → services (règles métier, transactions)
→ repositories (accès données) → models (SQLAlchemy)
```

- `app/config/` : config par environnement (dev/test/prod)
- `app/extensions/` : db, migrate, jwt, cors, limiter, redis, celery
- `app/models/` : toutes les entités
- `app/schemas/` : marshmallow (validation + sérialisation)
- `app/repositories/` : requêtes réutilisables
- `app/services/` : logique métier, contraintes, transactions
- `app/routes/` : blueprints versionnés `/api/v1/...`
- `app/permissions/` : RBAC, decorators `@require_permission(...)`
- `app/tasks/` : Celery (notifications, jobs lourds)
- `app/utils/` : audit, pagination, helpers, identifiants de lots
- `app/errors/` : gestion d'erreurs homogène `{success, error:{code, message, details}}`

### 3.2 Frontend — organisation par features

```
app/ (routes App Router)   components/ (ui + layout)   features/<module>/ (pages & slices)
services/ (RTK Query API)  store/ (redux)  hooks/  lib/  types/  utils/
```

Thème professionnel industriel sobre : sidebar + topbar + breadcrumbs, KPI cards, tableaux filtrables/paginés, modales, confirmations, toasts, badges de statut, graphiques Recharts.

## 4. Modèle de données (PostgreSQL, entités minimales)

### 4.1 Identité & sécurité
`User, Role, Permission, UserRole, RolePermission, SessionToken(refresh), AuditLog, Notification`

### 4.2 Référentiels
`Unit, ProductCategory, Product (is_finished: boolean), RawMaterialCategory, RawMaterial, Supplier, SupplierContact, SupplierMaterial, Customer, CustomerType(enum), Employee, Department`

### 4.3 Recettes
`Recipe, RecipeVersion (immuable), RecipeIngredient`

### 4.4 Achats
`PurchaseOrder, PurchaseOrderItem, GoodsReceipt, GoodsReceiptItem`

### 4.5 Stock & traçabilité
`StockLocation (site/entrepôt/emplacement), StockBatch (lot matière/produit, dates), StockMovement (type enum, origine, destination, user, ref), StockReservation, StockAdjustment, StockInventory, StockInventoryLine`

### 4.6 Production
`WorkCenter, ProductionOrder, ProductionOrderItem, ProductionConsumption, ProductionOutput, ProductionLoss, ProductionSchedule`

### 4.7 Qualité
`QualityCriterion, QualityControl, QualityResult`

### 4.8 Ventes
`SalesOrder, SalesOrderItem, Delivery, DeliveryItem`

### 4.9 Finance & comptabilité
`Invoice, InvoiceItem, CreditNote, Payment, PaymentMethod, Expense, ExpenseCategory, Tax, TaxRate, FiscalYear, AccountingPeriod, ChartOfAccount, Journal, JournalEntry, JournalEntryLine, BankAccount, CashRegister, CashMovement, CostCenter`

### 4.10 Points de conception clés

- **Stock = mouvements.** Jamais de compteur modifiable directement. `StockMovement` avec `date, article, qty, type, lot, origine, destination, user_id, reference`. Le solde est calculé/agrégé. Contraintes SQL : quantités ≥ 0, `CHECK (quantité > 0)` sur les mouvements, contrôle de solde par transaction + `SELECT ... FOR UPDATE` pour éviter les négatifs en concurrence.
- **Recettes immuables dans le temps.** `RecipeVersion` copiée au moment de la production ; une modification crée une nouvelle version ; jamais de modification rétroactive.
- **Lots** : identifiant `LOT-<TYPE>-<AAAAMMJJ>-<NNN>`. Traçabilité ascendante/descendante via `ProductionConsumption` (lot matière → OF → lot produit) et `DeliveryItem`/`StockMovement` (lot → commande → client).
- **FEFO** : sélection des lots par `date_expiration ASC` pour les consommations (logique par défaut, configurable).
- **Comptabilité en partie double** : `JournalEntry` équilibrée (`SUM(débit)=SUM(crédit)`, refus côté backend), lignes validées protégées (statut), périodes fermées refusant les écritures normales. Génération automatique depuis vente/achat/paiement/expense. Plan comptable & journaux configurables, jamais hardcodés.
- **Devise** : `Currency` configurable, défaut XAF (FCFA), montants stockés en minor unit (centimes) en `NUMERIC`.
- **Suppression logique** : `is_active/deleted_at/cancelled_at` sur données critiques ; archives conservées.
- **Multi-sites préparé** : `StockLocation` avec site/entrepôt, un site par défaut pour le MVP.
- **Audit** : hook central dans les services critiques (création, modification, validation, annulation, paiement, clôture, ajustement stock, version recette, prix).

## 5. Règles métier (extraites du cahier des charges)

1. Accès limité par rôle/permission (contrôle backend).
2. Production non démarrable si matières insuffisantes, sauf autorisation explicite (flag `allow_override`).
3. Recette conservée avec version historique lors d'une production.
4. Tout mouvement de stock a une origine et un utilisateur.
5. Matière expirée non proposée pour une nouvelle production.
6. Lot non conforme → statut `BLOQUÉ`, invendable jusqu'à libération.
7. Production terminée non modifiable librement.
8. Livraison ne peut dépasser la quantité autorisée par la commande.
9. Pas de suppression physique d'historiques ; annulation/archivage.
10. Opérations critiques journalisées (audit).
11. Coût conservé avec les données au moment du calcul.
12. Stocks cohérents avec les mouvements.
13. Seuils/expiration → alertes de notification.
14. Créance client limitée par `limite_credit` ; alerte en cas de dépassement.
15. `TOTAL DÉBIT = TOTAL CRÉDIT` pour toute écriture.
16. Montants : `prix ≥ 0`, `quantité > 0`, `taux ≥ 0`, `date_expiration ≥ date_reception`.

## 6. API REST (`/api/v1`)

Groupes : `auth`, `users`, `roles`, `products`, `raw-materials`, `suppliers`, `purchase-orders`, `goods-receipts`, `recipes`, `stock` (mouvements/ajustements/inventaires/lots), `production-orders` (start/complete/cancel/status), `quality`, `customers`, `orders` (validate/reserve/…), `deliveries`, `invoices` (issue/pay), `payments`, `expenses`, `accounting` (journals/entries/periods/chart), `notifications`, `reports`, `dashboard`, `audit`.

Conventions :
- Statuts HTTP corrects (200/201/204/400/401/403/404/409/422/500)
- Pagination (page/limit) + filtres + tri + recherche
- Erreurs structurées `{success:false, error:{code,message,details}}`
- Authentification Bearer JWT access (15 min) + refresh (7 j), rotation, blacklist au logout
- Rate limiting (auth, écritures sensibles)
- Documentation OpenAPI via Flasgger

## 7. Sécurité

- Mots de passe : bcrypt (via `flask-bcrypt` ou werkzeug `generate_password_hash`)
- JWT access/refresh avec expiration, rotation, invalidation au logout
- RBAC backend + principe du moindre privilège
- Validation serveur systématique (schémas marshmallow + règles services)
- Protection : SQL injection (ORM/paramétré), XSS (échappement frontend), mass assignment (schémas explicites), IDOR (vérification propriété), brute force (rate limiting)
- CORS restrictif (variable d'environnement)
- Headers sécurité (sécurisés via Flask-Talisman en production ou middleware)
- Transactions SQL pour opérations critiques, verrouillage `FOR UPDATE` en concurrence
- Secrets hors code (`.env`), `.env.example` fourni
- Logs de sécurité + audit

## 8. Frontend — écrans

- **Auth** : login, changement de mot de passe, profil
- **Dashboard** : KPI + graphiques (production/jour, ventes/mois, CA, top produits, top clients, pertes, marge, créances, trésorerie)
- **Modules** : Produits, Matières, Fournisseurs, Achats, Recettes, Stock (mouvements, lots, ajustements, inventaire), Production (OF, planning), Qualité, Clients, Commandes, Livraisons, Facturation, Paiements, Dépenses, Rapports, Notifications, Administration (utilisateurs, rôles, paramètres)
- Chaque écran : recherche, filtres, pagination, actions principales, confirmation des opérations sensibles, badges de statut
- Données calculées jamais saisies à la main (ex : besoins MRP calculés par le backend)

## 9. Tests

- **Unitaires** : calcul recettes/besoins, coût, marge, taxes, permissions, comptabilité (équilibre des écritures)
- **Intégration** : achat→réception→stock ; production→consommation→lot ; lot→qualité→blocage/libération ; commande→livraison→facture ; facture→paiement→écriture comptable
- **Sécurité** : non authentifié, mauvais rôle, IDOR, validation, endpoints sensibles, rate limiting
- Fixtures pytest : base de test **PostgreSQL dédiée** (créée par les fixtures) pour les tests d'intégration/concurrence (`FOR UPDATE`, contraintes SQL), SQLite en mémoire uniquement pour les tests unitaires purs ne touchant pas à ces mécanismes ; seed de test réutilisable

## 10. Docker & déploiement

Services `docker-compose.yml` : `postgres`, `redis`, `backend`, `celery_worker`, `celery_beat`, `frontend`, `nginx` (proxy + static). Healthchecks, volumes, réseau interne, `restart: unless-stopped`, variables d'environnement, sauvegarde PostgreSQL documentée (backup/restore/rotation testée).

## 11. Documentation (livrables)

`README.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`, `docs/SECURITY.md`, `docs/DEPLOYMENT.md`, `docs/ACCOUNTING.md`, `docs/PRODUCTION.md`, `docs/STOCK.md`, `docs/TESTING.md`, `docs/UML.md` (diagrammes d'architecture, classes, séquences, déploiement).

## 12. Seeds de démonstration

Produits (Pain classique, Baguette, Pain complet, Croissant, Gâteau chocolat, Madeleine, Biscuit…), matières (Farine, Sucre, Sel, Levure, Œufs, Beurre, Lait, Chocolat, Cacao…), un utilisateur par rôle (mots de passe démo signalés, jamais en production), plan comptable OHADA minimal configurable, données de stock et d'exemple de production.

## 13. Critères d'acceptation (extraits)

- Connexion et accès selon le rôle
- Réception → stock augmenté ; consommation → stock diminué
- MRP correct selon rendement
- OF conserve historique et quantités réelles
- Lot traçable vers production et matières
- Lot non conforme invendable
- Commande respecte la disponibilité
- Livraison met à jour les quantités
- Factures/paiements historisés
- Écritures équilibrées, périodes fermées protégées
- Dashboards reflètent les données
- Opérations critiques auditées
- Tests critiques automatisés et verts
- Restauration de sauvegarde fonctionnelle

## 14. Contraintes transverses

- Pas de librairie inutile ; documenter toute dépendance ajoutée
- Ne pas contourner les erreurs : analyse cause/impact/correction/régression/test
- Aucune règle fiscale supposée définitive sans validation comptable locale
- Ne jamais mettre de secrets dans le code
