# Agent.md - Guidelines for Development Agents

## Project: GestBoulan ERP

### Mission
GestBoulan is a complete ERP/MRP system for a bakery and agro-food production facility, covering the full cycle from procurement through production, quality control, sales, delivery, billing, and accounting.

### Core Directives

#### 1. Architecture Respect
- Always follow the layered architecture: `routes/` (blueprints) → `services/` (business logic, transactions) → `repositories/` → `models/` (SQLAlchemy ORM)
- Never bypass service layer CRUD operations with direct model manipulations
- All business logic must go through the appropriate service function

#### 2. RBAC & Security
- All API endpoints must be protected with `@require_permission` decorator
- RBAC is enforced **côté backend uniquement** - never trust frontend permission checks alone
- Admin must NOT have accounting.validate, production.validate, purchase.validate, sales.validate, invoice.issue, or quality.block permissions
- Directeur must NOT have accounting.close_period or accounting.validate

#### 3. Workflow Compliance (CRITICAL - §25)
- **Un événement métier → une transaction contrôlée → des effets cohérents sur les autres modules → une trace d'audit**
- CRUD operations must NOT contourner les workflows métier
- Example: recevoir une commande ne signifie pas simplement modifier `status = received`
- The backend must perform in a transaction:
  1. Validation réception
  2. Création/identification des lots
  3. Mouvement d'entrée stock
  4. Mise à jour quantités reçues
  5. Mise à jour reliquat commande
  6. Audit
  7. Événements associés

#### 4. State Machine Compliance
- Production Order (OF) workflow: `BROUILLON → PLANIFIÉ → VALIDÉ → PRÉPARATION → EN_PRODUCTION → CONTRÔLE_QUALITÉ → TERMINÉ → LIBÉRÉ`
- Sales Order workflow: `draft → validated → reserved → preparing → ready → shipped → delivered`
- Quality Control workflow: `DRAFT → FINALISED`
- Never allow invalid state transitions
- Frontend must use `visible: (row) => row.status === "X"` predicates on workflowActions

#### 5. Stock & Lot Traçabilité
- Stock is **dérivé des mouvements**, jamais stocké directement
- `StockBatch.blocked` must be `True` at creation for product lots, released only at `finalize_control` CONFORME
- `PARTIELLEMENT_CONFORME` must block the lot, NOT release it
- Lots are traçables via `parent_batch_id`, `production_order_id`
- FEFO ordering by expiration date

#### 6. Accounting Integration
- Invoices must generate accounting entries **obligatoirement** (not best-effort)
- If accounting not configured, invoice emission must FAIL with clear error
- Writings must be balanced: `debit = credit` for each `JournalEntryLine`
- Periods closes must be protected (`is_closed` check)
- Never delete posted journal entries - use reversing entries instead

#### 7. JWT & Authentication
- JWT access tokens: 15 minutes expiry
- JWT refresh tokens: 7 days, stored in base with `jti` + `revoked` + `expires_at`
- **CRITICAL**: Frontend must store JWT in httpOnly cookie for server-side protection
- Middleware must verify JWT permissions on protected routes
- Never store secrets in code - use .env variables

#### 8. Error Handling
- All API responses follow: `{ success, data, error }`
- Error format: `{ code: "ERROR_CODE", message: "...", details: {} }`
- HTTP status codes: 201 création, 200 mise à jour, 409 conflit, 422 validation, 404 introuvable, 401 non authentifié, 403 non autorisé
- Validation uses Marshmallow schemas (`app/schemas/`)

#### 9. Testing Standards
- Backend: pytest tests in `/backend/tests/`
- Frontend: Vitest + React Testing Library in `/frontend/tests/`
- Minimum 80% coverage
- RBAC segregation tests must pass
- Quality blocking tests must pass
- Run `python -m pytest` and `npx tsc --noEmit` before committing

#### 10. Documentation Requirements
- All new endpoints must be documented in `docs/API.md`
- Schema changes must update `docs/DATABASE.md`
- Workflow changes must update `docs/ARCHITECTURE.md`
- Critical fixes must be recorded in audit logs
- Keep `Agent.md` updated with current conventions

### Code Conventions

#### Python
- Use type hints where practical
- Marshmallow schemas for all request validation
- SQLAlchemy relationships defined in models
- Transactions with `db.session.commit()` at end of service functions
- Raise `ValidationError` with code for business errors
- Use `db.session.rollback()` on failures

#### TypeScript/React
- Strict TypeScript mode
- Use Zustand for global state, not Redux
- Tailwind CSS with design tokens
- shadcn/ui components
- RTK Query for API caching
- `useRouteGuard` for permission checking
- Components must be responsive (desktop-first)

#### Git
- Commit messages follow conventional format
- Feature branches from `main`
- PR must pass all tests before merge
- Tag releases with version format `vYYYYMMDD-feature`

### Critical Zero-Tolerance Issues

1. **No CRUD bypassing workflows** - Will block merge
2. **Admin must not have operational permissions** - Will block merge  
3. **State transitions must be validated** - Will block merge
4. **Stock must not go negative** - Will block merge
5. **Quality blocks must work correctly** - Will block merge
6. **Accounting must be transactional** - Will block merge

### Conventions de Nomination

| Concept | Nom attendu |
|---------|-------------|
| Rôle admin | `admin` (not `ADMINISTRATEUR`) |
| Rôle directeur | `directeur` |
| Rôle responsable production | `resp_prod` |
| Rôle magasinier | `magasinier` |
| Rôle qualité | `qualite` |
| Rôle commercial | `commercial` |
| Rôle comptable | `comptable` |
| Rôle opérateur | `operateur` |

### Fichiers à Ne Jamais Modifier Sans Raison Impérative
- `backend/app/permissions/permissions.py` - RBAC definitions
- `backend/app/services/production_service.py` - Production workflow
- `backend/app/services/quality_service.py` - Quality workflow
- `backend/app/models/production.py` - Product lot model
- `frontend/middleware.ts` - Route protection
- `frontend/store/authStore.ts` - Auth state

### Signals d'Arrêt Immédiat (Systematic Debugging)
If you encounter any of these, STOP and do not proceed without architectural discussion:
- 3+ fix attempts failing on same issue
- Each fix reveals new problem in different place
- Pattern indicates fundamental architecture problem
- Fix requires "massive refactoring" to implement
- Issue is truly environmental/timing-dependent (document and handle appropriately)

### Processus Obligatoire
1. **Lire les erreurs** - Never skip error messages
2. **Reproduce consistently** - Verify before fixing
3. **Check recent changes** - Git diff before modifying
4. **Gather evidence** - Log data at component boundaries
5. **Trace data flow** - Understand where bad value originates
6. **Form single hypothesis** - One variable at a time
7. **Test minimally** - Smallest possible change
8. **Verify fix** - Ensure tests pass
9. **If 3+ fixes failed** - Question architecture, stop