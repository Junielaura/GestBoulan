# Contrôle Qualité Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implémenter le module contrôle qualité — critères paramétrables, contrôles lot/OF, blocage auto NON_CONFORME (+cascade j7) et libération, lot bloqué non consommable (409 BATCH_BLOCKED).

**Architecture:** 1 modèle `quality` (criterion/control/result, enums, soft-delete, audit) + service (create/record/finalize/release) qui orchestre `stock_service.block/unblock` + `traceability_service.impact_of_blocked_batch`; intégration `fefo_lots`/`_apply_out_guarded` pour refuser les lots bloqués ; routes RBAC sur /quality/*.

**Tech Stack:** Flask 3, SQLAlchemy 2, marshmallow, JWT-RBAC, pytest (`_reset_db` autouse isolation par test), Alembic, PostgreSQL dev 5434.

## Global Constraints

- Python 3.13, style repo (services plats, `audit()`, `AppError`, enums `PyEnum`, `db.Model`).
- Enums: `QualityResultStatus(CONFORME, NON_CONFORME, PARTIELLEMENT_CONFORME)`, `QualityControlStatus(DRAUGHT, FINALISED)`, `QualityTargetType(BATCH, ORDER)`, `QualityCriterionCategory(APPEARANCE, PHYSICAL, ...)`, `QualityCriterionType(NUMERIC, CHOICE, BOOLEAN)`.
- RBAC: réutiliser rôle existant `RESPONSABLE_QUALITE` (demo `qualite`) ; droits `quality.criterion.read/create`, `quality.control.read/create/finalize`, `quality.batch.release`.
- `PARTIELLEMENT_CONFORME` et `CONFORME` libèrent le lot ; `NON_CONFORME` → blocage + cascade.
- Portée stock: protection `BATCH_BLOCKED` sur `material_available`/`fefo_lots`/`_apply_out_guarded` ; vente = jalon 9 (non implémenté).
- Conventions commits: `feat(backend): ... (jalon 08)`.

---

### Task 1: Modèles + migration + tests modèles

**Files:**
- Create: `backend/app/models/quality.py`
- Create: `backend/migrations/versions/20260813_quality_control.py`
- Create: `backend/tests/test_quality_models.py`

**Interfaces:**
- Consumes: `app.models.reference.Product`, `app.models.stock.StockBatch`, `app.extensions.db`, patterns `PyEnum`/`db.Model`/`soft-delete` de `models/production.py`.
- Produces: modèles `QualityCriterion`, `QualityControl`, `QualityResult` + enums ; `QualityControl.compute_overall()` → statut global.

**Steps:**

- [ ] **Step 1: Write failing tests** (`test_quality_models.py`)
```python
def test_create_control_unique_reference(app):
    ...QualityControl(reference="QC-001", target_type=...) unique violation → IntegrityError/ConflictError
def test_result_unique_control_criterion(app):
    # UNIQUE(control_id, criterion_id)
def test_overall_status_all_conforme(app):
    assert control.compute_overall() == QualityResultStatus.CONFORME
def test_overall_status_has_non_conforme(app):
    assert control.compute_overall() == QualityResultStatus.NON_CONFORME
def test_target_mutually_exclusive():
    # batch_id XOR order_id
```

- [ ] **Step 2: Run to verify fail**
Run: `pytest backend/tests/test_quality_models.py -q` → FAIL (import error)
Expected: `ModuleNotFoundError: No module named 'app.models.quality'`

- [ ] **Step 3: Implement models + migration**

`backend/app/models/quality.py`:
```python
import enum
from app.extensions import db
from app.models.reference import Product
from app.models.stock import StockBatch
from app.models.production import ProductionOrder

class QualityResultStatus(str, enum.Enum):
    CONFORME = "CONFORME"
    NON_CONFORME = "NON_CONFORME"
    PARTIELLEMENT_CONFORME = "PARTIELLEMENT_CONFORME"

class QualityControlStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    FINALISED = "FINALISED"

class QualityTargetType(str, enum.Enum):
    BATCH = "BATCH"
    ORDER = "ORDER"

class QualityCriterionCategory(str, enum.Enum):
    APPEARANCE = "APPEARANCE"      # aspect, couleur, odeur
    PHYSICAL = "PHYSICAL"          # texture, poids, emballage
    COMPLIANCE = "COMPLIANCE"      # étiquetage, conformité

class QualityCriterionType(str, enum.Enum):
    NUMERIC = "NUMERIC"
    CHOICE = "CHOICE"
    BOOLEAN = "BOOLEAN"

def _qc_default_criteria(): ...

class QualityCriterion(db.Model):
    __tablename__ = "quality_criteria"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    target_type = db.Column(db.Enum(QualityTargetType), nullable=False)
    category = db.Column(db.Enum(QualityCriterionCategory), nullable=False)
    criterion_type = db.Column(db.Enum(QualityCriterionType), nullable=False)
    value_min = db.Column(db.Numeric(14, 3), nullable=True)
    value_max = db.Column(db.Numeric(14, 3), nullable=True)
    unit = db.Column(db.String(20), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    def to_dict(self): ...

class QualityControl(db.Model):
    __tablename__ = "quality_controls"
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    target_type = db.Column(db.Enum(QualityTargetType), nullable=False)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=True, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey("production_orders.id"), nullable=True, index=True)
    status = db.Column(db.Enum(QualityControlStatus), nullable=False, default=QualityControlStatus.DRAFT)
    criterion_ids = db.Column(db.JSON, nullable=False)  # list[int]
    overall_status = db.Column(db.Enum(QualityResultStatus), nullable=True)
    release_reason = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    __table_args__ = (
        db.CheckConstraint(
            "(batch_id IS NOT NULL)::int + (order_id IS NOT NULL)::int = 1",
            name="ck_control_target_xor",
        ),
    )
    results = db.relationship("QualityResult", backref="control", lazy="selectin", cascade="all, delete-orphan")
    def compute_overall(self):
        from collections import Counter
        statuses = Counter(r.result for r in self.results)
        if QualityResultStatus.NON_CONFORME.value in statuses: return QualityResultStatus.NON_CONFORME
        if QualityResultStatus.PARTIELLEMENT_CONFORME.value in statuses: return QualityResultStatus.PARTIELLEMENT_CONFORME
        return QualityResultStatus.CONFORME
    def to_dict(self): ...

class QualityResult(db.Model):
    __tablename__ = "quality_results"
    id = ...
    control_id = db.Column(db.Integer, db.ForeignKey("quality_controls.id", ondelete="CASCADE"), nullable=False)
    criterion_id = db.Column(db.Integer, db.ForeignKey("quality_criteria.id"), nullable=False)
    result = db.Column(db.Enum(QualityResultStatus), nullable=False)
    value = db.Column(db.String(80), nullable=True)
    notes = db.Column(db.String(255), nullable=True)
    __table_args__ = (db.UniqueConstraint("control_id", "criterion_id", name="uq_control_criterion"),)
    criterion = db.relationship("QualityCriterion", lazy="selectin")
    def to_dict(self): ...
```

`backend/migrations/versions/20260813_quality_control.py`:
```python
"""quality control models jalon 08

Revision ID: 20260813080000
Revises: a7f3c9d2e1b4
"""
from alembic import op
import sqlalchemy as sa
revision = "20260813080000"
down_revision = "a7f3c7b5c1c"  # -> after j5? chain: j5 r3c1p3s... -> a7f. Use down_revision = "a7f3c9d2e1b4"
branch_labels = None; depends_on = None

def upgrade():
    op.create_table("quality_criteria",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("label", sa.String(120), nullable=False),
        sa.Column("target_type", sa.Enum("BATCH","ORDER",name="qualitytargettype"), nullable=False),
        sa.Column("category", sa.Enum("APPEARANCE","PHYSICAL","COMPLIANCE",name="qualitycategorycriteron")), # keep consistent
        sa.Column("criterion_type", sa.Enum("NUMERIC","CHOICE","BOOLEAN",name="qualitycriterontype")),
        sa.Column("value_min", sa.Numeric(14,3)), sa.Column("value_max", sa.Numeric(14,3)),
        sa.Column("unit", sa.String(20)), sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_quality_criteria_code"), sa.Index("ix_quality_criteria_code", "code"))
    op.create_table("quality_controls",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("target_type", sa.Enum("BATCH","ORDER",name="qualitytargettype"), nullable=False),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("stock_batches.id")),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("production_orders.id")),
        sa.Column("status", sa.Enum("DRAFT","FINALISED",name="qualitycontrolstatus"), server_default="DRAFT"),
        sa.Column("criterion_ids", sa.JSON(), nullable=False),
        sa.Column("overall_status", sa.Enum("CONFORME","NON_CONFORME","PARTIELLEMENT_CONFORME",name="qualityresultstatus")),
        sa.Column("release_reason", sa.String(255)),
        sa.Column("created_at",...).sa.Column("updated_at",...),
        sa.UniqueConstraint("reference", name="uq_quality_controls_reference"))
    op.create_table("quality_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("control_id", sa.Integer(), sa.ForeignKey("quality_controls.id", ondelete="CASCADE"), nullable=False),
        sa.Column("criterion_id", sa.Integer(), sa.ForeignKey("quality_criteria.id"), nullable=False),
        sa.Column("result", sa.Enum("CONFORME","NON_CONFORME","PARTIELLEMENT_CONFORME",name="qualityresultstatus"), nullable=False),
        sa.Column("value", sa.String(80)), sa.Column("notes", sa.String(255)),
        sa.Column("created_at",...),
        sa.UniqueConstraint("control_id","criterion_id",name="uq_control_criterion"))
    # constraint XOR target
    op.create_check_constraint("ck_quality_control_target_xor","quality_controls",
        "(batch_id IS NOT NULL)::int + (order_id IS NOT NULL)::int = 1")

def downgrade():
    op.drop_table("quality_results"); op.drop_table("quality_controls"); op.drop_table("quality_criteria")
    op.execute("DROP TYPE IF EXISTS qualityresultstatus ...")
```
> Note: `down_revision` doit pointer sur la tête courante du HEAD commit (j7 = a7f3c9d2e1b4). Vérifier `git log --oneline -- migrations`.

- [ ] **Step 4: Run tests** → PASS
- [ ] **Step 5: Commit** `models + migration + tests qualité`

---

### Task 2: Permissions quality + RBAC

**Files:**
- Modify: `backend/app/permissions/permissions.py`
- Modify: `backend/tests/test_quality_api.py` (RBAC partiels) — or fold dans task 7

**Interfaces:**
- Consumes: patterns RBAC de jalon 6.
- Produces: droits `quality.criterion.read/create`, `quality.control.read/create/finalize`, `quality.batch.release`, affectation `RESPONSABLE_QUALITE` ← tout, `DIRECTEUR`/`ADMIN` ← tout, `RESPONSABLE_PRODUCTION` ← lecture.

**Steps:**
- [ ] **Step 1: Write failing test** (`test_quality_api.py::test_finalize_requires_quality_role`) — qualiticien/resp_prod OK, OP 403.
- [ ] **Step 2: Run to verify fail** → 404/no route.
- [ ] **Step 3: Add permissions** (definitions + READ_ALL `quality.read` + rôles).
- [ ] **Step 4: Run** → PASS (403 RBAC ok).
- [ ] **Step 5: Commit** `quality permissions + RBAC`

---

### Task 3: Schémas marshmallow

**Files:**
- Create: `backend/app/schemas/quality.py`

**Interfaces:**
- Consumes: `app.schemas.purchasing`/`stock` patterns (marshmallow, `ValidationError`).
- Produces: `QualityCriterionCreateSchema`, `QualityCriterionSchema`, `QualityControlCreateSchema`, `QualityResultCreateSchema`, `QualityControlSchema`.

**Steps:**
- [ ] **Step 1: Write failing test** (schema validation: missing target → 422; bad enum → 422).
- [ ] **Step 2-5:** impl minimal + commit `schemas quality`.

---

### Task 4: Service qualité + stock_service block/release

**Files:**
- Create: `backend/app/services/quality_service.py`
- Modify: `backend/app/services/stock_service.py` (`block_batch`/`release_batch` + `BATCH_BLOCKED` dans `_apply_out_guarded`)

**Interfaces:**
- Consumes: `models.quality`, `stock_service` (block/release/_apply_out_guarded), `traceability_service.impact_of_blocked_batch`, `audit()`.
- Produces: `create_control`, `record_result`, `finalize_control` (blocage+cascade/libération), `release_batch`, `list_controls`.

**Steps:**
- [ ] **Step 1: Write failing tests** (`test_quality_service.py`) :
```python
def test_finalize_non_conforme_blocks_batch_and_cascades(app, monkeypatch)
def test_finalize_conforme_releases_batch(app)
def test_finalize_partiellement_conforme_releases(app)
def test_record_result_requires_open_control(app)
def test_release_batch_requires_quality_role(app)  # via service identity
```
- [ ] **Step 2: Run to verify fail**.
- [ ] **Step 3: Implement**
  - `stock_service.block_batch(batch_id, reason=None, user_id=None)` ; `release_batch(...)`.
  - `_apply_out_guarded` → si batch.blocked → `ConflictError(code=BATCH_BLOCKED)`.
  - `quality_service.create_control(target_type, batch_id=None, order_id=None, criterion_ids=None)` ; `record_result` ; `finalize_control` : compute_overall ; NON_CONFORME → block_batch + impact_of_blocked_batch(apply=True) ; sinon release_batch ; status FINALISED.
  - `release_batch(batch_id, reason, user_id)` → stock_service.release_batch + audit.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `quality service + stock block/release + BATCH_BLOCKED`.

---

### Task 5: Routes + enregistrement

**Files:**
- Create: `backend/app/routes/quality.py`
- Modify: `backend/app/routes/__init__.py` (`build_quality_blueprint`)

**Interfaces:**
- Consumes: `quality_service`, patterns `routes/production.py` (Blueprint, `require_permission`).
- Produces: CRUD /criteria, /controls, /results, /finalize, /release.

**Steps:**
- [ ] **Step 1: Write failing tests** (`test_quality_api.py` : create control 201, list 200, finalize 200, release 200).
- [ ] **Step 2: Run fail**.
- [ ] **Step 3: Implement routes + register bp** (RBAC sur chaque endpoint).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `routes quality + registration`.

---

### Task 6: Seed démo

**Files:**
- Modify: `backend/app/services/seed_service.py` (`_seed_quality`)
- Modify: `backend/tests/test_seed.py` (tests seed quality)

**Interfaces:** Consumes: `models.quality`, `models.stock` (lot produit). Produces: `_seed_quality()` idempotent.

**Steps:**
- [ ] **Step 1: Write failing test** (`test_seed_creates_demo_quality_criteria`).
- [ ] **Step 2-3: Implement `_seed_quality()` + appel `ensure_base_data()`** : critères 8 (aspect, couleur, odeur, texture, poids, emballage, étiquetage, conformité) pour BATCH ; contrôle d'exemple si lot produit dispo.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `seed quality + tests`.

---

### Task 7: Tests service + API + RBAC + BATCH_BLOCKED

**Files:**
- (extend) `tests/test_quality_service.py`, `tests/test_quality_api.py`

**Steps (écrits dans tasks 1/4/5, consolidation ici):**
- [ ] **Step 1: Tests BATCH_BLOCKED** : lot bloqué → `consume`/`_apply_out_guarded` lève 409 BATCH_BLOCKED ; `fefo_lots` ne rend pas le lot bloqué.
- [ ] **Step 2: RBAC API** : resp_prod lit (200), opérateur 403 sur finalize/release, qualite finalise+libère (200), magasinier lecture (200) mais 403 sur finalize.
- [ ] **Step 3: Run full quality suite + seed**.
- [ ] **Step 4: Commit** `tests integration quality`.

---

### Task 8: Docs

**Files:**
- Modify: `docs/ARCHITECTURE.md` (section « Contrôle Qualité (jalon 08) »)

**Steps:**
- [ ] **Step 1: Add section** (modèles, service, API, intégration stock/production/traçabilité, permissions, portée vente jalon 09).
- [ ] **Step 2: Commit** `docs jalon 08`.

## Exécution finale
- [ ] Run `pytest backend/tests/ -q` → vert jalons 1-8.
- [ ] Verrouillage migration alembic cohérent (down_revision → a7f3c9d2e1b4 / current head).
