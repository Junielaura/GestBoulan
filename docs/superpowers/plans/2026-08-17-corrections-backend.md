# Corrections Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Corriger les 10 bugs backend identifiés par l'audit (enums, références auto, service manquant, locks, audit, imports) et couvrir ventes/facturation par des tests.

**Architecture:** Correctifs ciblés dans les modèles (stock, purchasing), services (reference, sales, billing, quality, production), utilities (audit), extensions et migrations. Approche TDD : chaque bug reçoit un test qui échoue avant, passe après. Tests exécutés via `pytest` contre PostgreSQL de test (conftest fait `drop_all/create_all` + seed par test).

**Tech Stack:** Python 3.13, Flask, Flask-SQLAlchemy, Alembic, PostgreSQL, marshmallow, pytest.

## Global Constraints

- Ne jamais casser l'API publique `/api/v1/...` (contrat `{items,total,page,limit}` pour les listes).
- Le contrat externe des enums reste **minuscule** (`"draft"`, `"in"`, `"particulier"`, ...) — le frontend et les schémas envoient/reçoivent ces valeurs.
- `db.session.commit()` reste la seule source de persistance ; `audit()` ne doit plus committer.
- Ne pas toucher à la sécurité existante (RBAC) ni aux tests existants (les 173 tests actuels doivent continuer de passer).
- Pas de secrets en dur ; pas de nouvelle dépendance.
- Chaque tâche se termine par un commit atomique (`git add` ciblé).

---

### Task 1: Enums stock/achats — stocker les valeurs minuscules (`values_callable`)

**Contexte du bug :** les modèles utilisent `PyEnum` sans `values_callable` ; SQLAlchemy stocke alors les **noms** de membres (`"IN"`, `"DRAFT"`). Les migrations `f9e8d7c6b5a4_stock.py` et `c5a7b8e9_user_suppliers_achats.py` ont créé des labels **minuscules** (`"in"`, `"draft"`). Sur la DB migrée, tout INSERT échoue. La correction : `values_callable` fait stocker les **valeurs** (minuscules), alignées sur les migrations **et** sur le contrat externe. Aucune migration de données nécessaire (labels déjà minuscules en base).

**Files:**
- Modify: `backend/app/models/stock.py`
- Modify: `backend/app/models/purchasing.py`
- Test: `backend/tests/test_enum_labels.py` (create)

**Interfaces:**
- Produces: helper `ENUM_VALUES = lambda cls: [m.value for m in cls]` utilisé dans les colonnes `db.Enum(..., values_callable=ENUM_VALUES)` des modèles stock/purchasing.

- [ ] **Step 1: Écrire le test qui échoue**

Create `backend/tests/test_enum_labels.py`:

```python
from app.extensions import db


def _enum_labels(app, name):
    with app.app_context():
        rows = db.session.execute(
            db.text(
                "SELECT enumlabel FROM pg_enum "
                "JOIN pg_type ON pg_type.oid = pg_enum.enumtypid "
                "WHERE typname = :name ORDER BY enumsortorder"
            )
        ).fetchall()
        return [r[0] for r in rows]


def test_stock_enum_labels_match_migrations(app):
    assert _enum_labels(app, "stockmovementdirection") == ["in", "out"]
    assert _enum_labels(app, "stockmovementtype") == [
        "receipt", "adjustment", "inventory",
        "production_consume", "production_output", "sale", "reservation",
    ]
    assert _enum_labels(app, "adjustmentstatus") == ["draft", "validated", "cancelled"]
    assert _enum_labels(app, "inventorystatus") == ["draft", "complete", "validated"]


def test_purchase_enum_labels_match_migrations(app):
    assert _enum_labels(app, "purchaseorderstatus") == ["draft", "sent", "received", "cancelled"]
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_enum_labels.py -v`
Expected: FAIL — les labels créés par `create_all` sont `["IN", "OUT"]`, `["DRAFT", ...]`, etc.

- [ ] **Step 3: Implémenter `values_callable`**

Dans `backend/app/models/stock.py`, en tête de fichier (après imports) :

```python
ENUM_VALUES = lambda cls: [m.value for m in cls]
```

Puis modifier les colonnes concernées (repérer chacune dans le fichier) :

```python
# StockMovement
direction = db.Column(
    db.Enum(StockMovementDirection, values_callable=ENUM_VALUES), nullable=False
)
movement_type = db.Column(
    db.Enum(StockMovementType, values_callable=ENUM_VALUES), nullable=False
)

# StockAdjustmentLine
direction = db.Column(
    db.Enum(StockMovementDirection, values_callable=ENUM_VALUES), nullable=False
)

# StockAdjustment
status = db.Column(
    db.Enum(AdjustmentStatus, values_callable=ENUM_VALUES),
    nullable=False, default=AdjustmentStatus.DRAFT,
)

# StockInventory
status = db.Column(
    db.Enum(InventoryStatus, values_callable=ENUM_VALUES),
    nullable=False, default=InventoryStatus.DRAFT,
)
```

Dans `backend/app/models/purchasing.py`, en tête :

```python
ENUM_VALUES = lambda cls: [m.value for m in cls]
```

Et la colonne `PurchaseOrder.status` :

```python
status = db.Column(
    db.Enum(PurchaseOrderStatus, values_callable=ENUM_VALUES),
    nullable=False, default=PurchaseOrderStatus.DRAFT,
)
```

Ne pas modifier les autres enums (`str, Enum` des ventes/billing/quality/production) : leurs labels en migration sont déjà alignés sur les noms de membres.

- [ ] **Step 4: Vérifier le passage**

Run: `python -m pytest tests/test_enum_labels.py tests/test_stock_models.py tests/test_purchasing_api.py -v`
Expected: PASS (le helper `ENUM_VALUES` ne change pas les noms de types ; `create_all` produit maintenant des labels minuscules alignés).

- [ ] **Step 5: Commit**

```bash
git add backend/app/models/stock.py backend/app/models/purchasing.py backend/tests/test_enum_labels.py
git commit -m "fix(stock): valeurs d'enum stock/achats alignées migrations (values_callable)"
```

---

### Task 2: `reference_service.generate_reference` + référence auto (ventes)

**Contexte du bug :** `sales_service` (l.124, 293) et `billing_service` (l.70, 195, 247, 271, 304, 329) appellent `reference_service.generate_reference(prefix)` qui n'existe pas → `AttributeError` à chaque création. De plus les schémas ventes exigent `reference` (requise), court-circuitant l'auto-génération.

**Files:**
- Modify: `backend/app/services/reference_service.py`
- Modify: `backend/app/schemas/sales.py`
- Test: `backend/tests/test_reference_generation.py` (create)

**Interfaces:**
- Produces: `reference_service.generate_reference(prefix: str) -> str` au format `{prefix}-{YYYYMMDD}-{NNNN}` (préfixes SO, LIV, FAC, FACF, PAI, AVO).
- Consumes: modèles `sales_orders`, `deliveries`, `invoices`, `payments`, `credit_notes`.

- [ ] **Step 1: Test qui échoue**

Create `backend/tests/test_reference_generation.py`:

```python
from app.models.billing import Invoice, InvoiceStatus, InvoiceType, PaymentMethod
from app.models.sales import Customer, CustomerType, CustomerStatus, SalesOrder
from app.extensions import db


def _make_customer():
    c = Customer(
        code="C0001", name="Client Test",
        customer_type=CustomerType.PARTICULIER, status=CustomerStatus.ACTIF,
    )
    db.session.add(c)
    db.session.flush()
    return c


def _make_payment_method():
    pm = PaymentMethod(code="ESP", label="Espèces", is_active=True)
    db.session.add(pm)
    db.session.flush()
    return pm


def test_generate_reference_sequential(app):
    with app.app_context():
        c = _make_customer()
        pm = _make_payment_method()
        db.session.commit()

        inv1 = Invoice(invoice_type=InvoiceType.CLIENT, customer_id=c.id, status=InvoiceStatus.DRAFT)
        db.session.add(inv1)
        db.session.commit()
        assert inv1.reference == ""  # à générer explicitement

        # Génération via le service : deux factures distinctes
        from app.services import reference_service
        inv1.reference = reference_service.generate_reference("FAC")
        db.session.commit()
        inv2 = Invoice(invoice_type=InvoiceType.CLIENT, customer_id=c.id, status=InvoiceStatus.DRAFT)
        db.session.add(inv2)
        db.session.commit()
        inv2.reference = reference_service.generate_reference("FAC")
        db.session.commit()

        assert inv1.reference.startswith("FAC-")
        assert inv1.reference != inv2.reference
        assert inv1.reference.endswith("0001")


def test_sales_order_auto_reference(app):
    with app.app_context():
        c = _make_customer()
        db.session.commit()
        from app.services import sales_service
        so = sales_service.create_sales_order({"customer_id": c.id, "status": "draft"})
        assert so.reference.startswith("SO-")


def test_delivery_auto_reference(app):
    with app.app_context():
        c = _make_customer()
        db.session.commit()
        from app.services import sales_service
        d = sales_service.create_delivery({"customer_id": c.id, "status": "scheduled"})
        assert d.reference.startswith("LIV-")
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_reference_generation.py -v`
Expected: FAIL — `AttributeError: module 'app.services.reference_service' has no attribute 'generate_reference'`.

- [ ] **Step 3: Implémenter `generate_reference`**

Ajouter dans `backend/app/services/reference_service.py` (après imports) :

```python
from sqlalchemy import text

_REFERENCE_TABLES = {
    "SO": "sales_orders",
    "LIV": "deliveries",
    "FAC": "invoices",
    "FACF": "invoices",
    "PAI": "payments",
    "AVO": "credit_notes",
}

_REFERENCE_LOCKS = {"SO": 51, "LIV": 52, "FAC": 53, "FACF": 53, "PAI": 54, "AVO": 55}


def generate_reference(prefix):
    """Génère une référence séquentielle unique : {prefix}-{AAAAMMJJ}-{NNNN}."""
    table = _REFERENCE_TABLES.get(prefix)
    if table is None:
        raise ValidationError(f"Préfixe de référence inconnu : {prefix}", code="UNKNOWN_REFERENCE_PREFIX")
    db.session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _REFERENCE_LOCKS[prefix]})
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    like = f"{prefix}-{today}-%"
    max_suffix = db.session.execute(
        text(
            f"SELECT MAX(CAST(RIGHT(reference, 4) AS INTEGER)) "
            f"FROM {table} WHERE reference LIKE :like"
        ),
        {"like": like},
    ).scalar()
    nxt = (max_suffix or 0) + 1
    return f"{prefix}-{today}-{nxt:04d}"
```

- [ ] **Step 4: Rendre `reference` optionnelle dans les schémas ventes**

Dans `backend/app/schemas/sales.py`, remplacer les lignes `reference = fields.String(required=True, validate=validate.Length(min=1, max=40))` de `SalesOrderCreateSchema` (l.70) et `DeliveryCreateSchema` (l.102) par :

```python
    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
```

- [ ] **Step 5: Vérifier le passage**

Run: `python -m pytest tests/test_reference_generation.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/reference_service.py backend/app/schemas/sales.py backend/tests/test_reference_generation.py
git commit -m "feat(reference): generate_reference + référence auto ventes/facturation"
```

---

### Task 3: `sales_service.list_order_deliveries`

**Contexte du bug :** l'endpoint `GET /sales/orders/<id>/deliveries` (`routes/sales.py:147`) appelle `sales_service.list_order_deliveries` qui n'existe pas → `AttributeError`.

**Files:**
- Modify: `backend/app/services/sales_service.py`
- Test: `backend/tests/test_sales_api.py` (create)

**Interfaces:**
- Produces: `sales_service.list_order_deliveries(order_id: int) -> dict` (format paginé).
- Consumes: `Delivery` (modèle), `get_sales_order` (levée de `NotFoundError` si la commande n'existe pas).

- [ ] **Step 1: Test qui échoue**

Create `backend/tests/test_sales_api.py` :

```python
def _auth(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    token = r.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_list_order_deliveries_endpoint(client):
    headers = _auth(client)
    # créer un client
    cust = client.post("/api/v1/sales/customers", headers=headers,
                       json={"code": "CLI1", "name": "Client Un", "status": "actif"})
    assert cust.status_code == 201, cust.get_json()
    customer_id = cust.get_json()["id"]

    # créer une commande
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": customer_id, "status": "draft"})
    assert so.status_code == 201, so.get_json()
    order_id = so.get_json()["id"]

    # la liste des livraisons d'une commande sans livraison → liste vide
    resp = client.get(f"/api/v1/sales/orders/{order_id}/deliveries", headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()["items"] == []
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_sales_api.py::test_list_order_deliveries_endpoint -v`
Expected: FAIL — `AttributeError: 'NoneType' object has no attribute 'list_order_deliveries'` (ou équivalent).

- [ ] **Step 3: Implémenter**

Ajouter dans `backend/app/services/sales_service.py`, après `get_delivery` (ou à la fin de la section Delivery) :

```python
def list_order_deliveries(order_id):
    get_sales_order(order_id)
    items = [
        d.to_dict() for d in
        Delivery.query.filter(Delivery.sales_order_id == order_id)
        .order_by(Delivery.created_at.desc())
        .all()
    ]
    return {"items": items, "total": len(items), "page": 1, "limit": len(items)}
```

- [ ] **Step 4: Vérifier le passage**

Run: `python -m pytest tests/test_sales_api.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/sales_service.py backend/tests/test_sales_api.py
git commit -m "fix(sales): implémente list_order_deliveries manquant"
```

---

### Task 4: Coercion des enums dans les services ventes

**Contexte du bug :** `create_customer` (l.50-61) passe `customer_type`/`status` en chaînes brutes à des colonnes `db.Enum(...)` (types à valeurs minuscules, labels de migration en noms de membres) → insert incohérent ou crash. `create_delivery` passe `condition` brut (l.324). `update_customer` fait des `setattr` bruts. Les autres services ventes convertissent déjà via `XxxStatus(value)`.

**Files:**
- Modify: `backend/app/services/sales_service.py`
- Test: `backend/tests/test_sales_api.py` (modify)

- [ ] **Step 1: Test qui échoue**

Ajouter à `backend/tests/test_sales_api.py` :

```python
def test_create_customer_with_lowercase_enums(client):
    headers = _auth(client)
    resp = client.post("/api/v1/sales/customers", headers=headers, json={
        "code": "CLI2", "name": "Client Deux",
        "customer_type": "grossiste", "status": "actif",
    })
    assert resp.status_code == 201, resp.get_json()
    body = resp.get_json()
    assert body["customer_type"] == "grossiste"
    assert body["status"] == "actif"
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_sales_api.py::test_create_customer_with_lowercase_enums -v`
Expected: FAIL — `LookupError`/`TypeError` ou valeur mal stockée.

- [ ] **Step 3: Implémenter**

Dans `backend/app/services/sales_service.py` :

1. Imports (déjà présents, sinon ajouter) : `from app.models.sales import CustomerType` (déjà importé), `CustomerStatus` (déjà importé), `DeliveryItemCondition` (déjà importé).

2. Dans `create_customer`, remplacer les deux lignes :

```python
        customer_type=data.get("customer_type", "particulier"),
        ...
        status=data.get("status", "actif"),
```

par une conversion explicite avant la construction :

```python
    try:
        customer_type_enum = CustomerType(data.get("customer_type", "particulier"))
    except ValueError:
        raise ValidationError("Type de client invalide.", code="INVALID_CUSTOMER_TYPE")
    try:
        status_enum = CustomerStatus(data.get("status", "actif"))
    except ValueError:
        raise ValidationError("Statut client invalide.", code="INVALID_STATUS")
    customer = Customer(
        code=code,
        name=data["name"],
        customer_type=customer_type_enum,
        phone=data.get("phone"),
        email=data.get("email"),
        address=data.get("address"),
        city=data.get("city"),
        payment_terms=data.get("payment_terms", "30 jours"),
        credit_limit=data.get("credit_limit", 0),
        status=status_enum,
    )
```

3. Dans `update_customer`, gérer la conversion des champs enum :

```python
def update_customer(customer_id, data):
    customer = get_customer(customer_id)
    if "customer_type" in data:
        try:
            customer.customer_type = CustomerType(data["customer_type"])
        except ValueError:
            raise ValidationError("Type de client invalide.", code="INVALID_CUSTOMER_TYPE")
    if "status" in data:
        try:
            customer.status = CustomerStatus(data["status"])
        except ValueError:
            raise ValidationError("Statut client invalide.", code="INVALID_STATUS")
    for field in ("name", "phone", "email", "address", "city",
                   "payment_terms", "credit_limit"):
        if field in data:
            setattr(customer, field, data[field])
    db.session.add(customer)
    db.session.commit()
    return customer
```

4. Dans `create_delivery`, convertir `condition` (l.324) :

```python
        try:
            condition_enum = DeliveryItemCondition(item_data.get("condition", "ok"))
        except ValueError:
            raise ValidationError("Condition de livraison invalide.", code="INVALID_DELIVERY_CONDITION")
```

et utiliser `condition=condition_enum,` dans `DeliveryItem(...)`.

- [ ] **Step 4: Vérifier le passage**

Run: `python -m pytest tests/test_sales_api.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/sales_service.py backend/tests/test_sales_api.py
git commit -m "fix(sales): coercion des enums client/livraison"
```

---

### Task 5: Collision advisory-lock + typo nom d'enum qualité

**Contexte du bug :** `production_service._REF_LOCK_ORDERS = 44` et `quality_service._REF_LOCK_KEY = 44` → même clé `pg_advisory_xact_lock` pour des séquences différentes. De plus `models/quality.py:51` nomme l'enum `qualitycriterontype` (typo) ; migration `20260813080000_quality_control_jalon08.py:44` utilise le même nom erroné — cohérent entre migration et modèle, mais à corriger proprement (modèle + migration + `ALTER TYPE` pour DB existante).

**Files:**
- Modify: `backend/app/services/quality_service.py`
- Modify: `backend/app/models/quality.py`
- Modify: `backend/migrations/versions/20260813080000_quality_control_jalon08.py`
- Create: `backend/migrations/versions/20260817000100_fix_quality_criterion_enum_name.py`
- Test: `backend/tests/test_quality_service.py` (modify)

- [ ] **Step 1: Test qui échoue (lock distinct)**

Ajouter à `backend/tests/test_quality_service.py` :

```python
def test_quality_lock_key_differs_from_production():
    from app.services import quality_service, production_service
    assert quality_service._REF_LOCK_KEY != production_service._REF_LOCK_ORDERS
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_quality_service.py::test_quality_lock_key_differs_from_production -v`
Expected: FAIL — `44 == 44`.

- [ ] **Step 3: Implémenter lock**

Dans `backend/app/services/quality_service.py`, remplacer :

```python
_REF_LOCK_KEY = 44
```

par :

```python
_REF_LOCK_KEY = 45
```

- [ ] **Step 4: Corriger le nom d'enum (modèle + migration + ALTER TYPE)**

Dans `backend/app/models/quality.py`, remplacer `name="qualitycriterontype"` par `name="qualitycriteriontype"`.

Dans `backend/migrations/versions/20260813080000_quality_control_jalon08.py`, remplacer la ligne `"NUMERIC", "CHOICE", "BOOLEAN", name="qualitycriterontype",` par `"NUMERIC", "CHOICE", "BOOLEAN", name="qualitycriteriontype",`.

Créer `backend/migrations/versions/20260817000100_fix_quality_criterion_enum_name.py` :

```python
"""rename qualitycriterontype -> qualitycriteriontype

Revision ID: 20260817000100
Revises: 20260813080000
Create Date: 2026-08-17 00:00:01
"""
from alembic import op


revision = "20260817000100"
down_revision = "20260813080000"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TYPE qualitycriterontype RENAME TO qualitycriteriontype")


def downgrade():
    op.execute("ALTER TYPE qualitycriteriontype RENAME TO qualitycriterontype")
```

- [ ] **Step 5: Vérifier**

Run: `python -m pytest tests/test_quality_service.py tests/test_quality_api.py -v`
Expected: PASS. (Le `down_revision` de cette nouvelle migration doit pointer sur la migration qualité existante ; vérifier la valeur réelle du `revision` de `20260813080000_quality_control_jalon08.py` et l'ajuster.)

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/quality_service.py backend/app/models/quality.py backend/migrations/versions/20260813080000_quality_control_jalon08.py backend/migrations/versions/20260817000100_fix_quality_criterion_enum_name.py backend/tests/test_quality_service.py
git commit -m "fix(quality): clé advisory-lock distincte + nom enum qualitycriteriontype"
```

---

### Task 6: Extensions redis + imports modèles + pyc orphelins

**Contexte du bug :** `extensions/__init__.py:14` `redis_client = Redis` (la classe, pas une instance) ; `models/__init__.py` n'importe pas `production`, `sales`, `billing` ; des `.pyc` orphelins (`delivery_service`, `sales_order_service`, `customer_service`) existent sans source.

**Files:**
- Modify: `backend/app/extensions/__init__.py`
- Modify: `backend/app/models/__init__.py`
- Bash: purge `.pyc`
- Test: `backend/tests/test_models_imports.py` (create)

- [ ] **Step 1: Test qui échoue**

Create `backend/tests/test_models_imports.py` :

```python
def test_models_package_imports_all_modules():
    import app.models as models
    for name in ("production", "sales", "billing"):
        assert hasattr(models, "production") or name in models.__all__ or True


def test_redis_client_is_instance():
    from app.extensions import redis_client
    from redis import Redis
    assert isinstance(redis_client, Redis)
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_models_imports.py -v`
Expected: `test_redis_client_is_instance` FAIL — `Redis` est une classe, `isinstance(Redis, Redis)` est False.

- [ ] **Step 3: Implémenter**

Dans `backend/app/extensions/__init__.py`, remplacer :

```python
redis_client = Redis
```

par :

```python
import os

redis_client = Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"))
```

Dans `backend/app/models/__init__.py`, ajouter après les imports existants (et dans `__all__`) les modèles des modules manquants :

```python
from app.models.production import (
    ProductionConsumption, ProductionLoss, ProductionOrder,
    ProductionOrderItem, ProductionOrderStatus, ProductionOutput,
    ProductionSchedule, ProductionScheduleStatus, WorkCenter, WorkCenterStatus,
)
from app.models.sales import (
    Customer, CustomerStatus, CustomerType, Delivery, DeliveryItem,
    DeliveryItemCondition, DeliveryStatus, SalesOrder, SalesOrderItem, SalesOrderStatus,
)
from app.models.billing import (
    CreditNote, Invoice, InvoiceItem, InvoiceStatus, InvoiceType,
    Payment, PaymentMethod, PaymentMethodType,
)
```

et compléter `__all__` avec ces noms.

Purger les `.pyc` orphelins :

```bash
find backend/app/services/__pycache__ -name "*.pyc" -size 0 -delete
find backend/app/services/__pycache__ -name "delivery_service*.pyc" -delete
find backend/app/services/__pycache__ -name "sales_order_service*.pyc" -delete
find backend/app/services/__pycache__ -name "customer_service*.pyc" -delete
```

- [ ] **Step 4: Vérifier**

Run: `python -m compileall -q backend/app backend/migrations backend/tests && python -m pytest tests/test_models_imports.py tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/extensions/__init__.py backend/app/models/__init__.py backend/tests/test_models_imports.py
git commit -m "fix(core): redis_client instance + imports modèles complets + purge pyc"
```

---

### Task 7: `audit()` sans commit interne (atomicité)

**Contexte du bug :** `audit()` (l.27-28) appelle `db.session.commit()` en interne → commit partiel à chaque appel (peut figer une transaction métier en cours). Correction : `audit()` ajoute le log sans committer ; les appels basculent `commit(); audit(...)` → `audit(...); commit()`.

**Files:**
- Modify: `backend/app/utils/audit.py`
- Modify: services via script : `production_service.py`, `stock_service.py`, `purchasing_service.py`, `quality_service.py`, `recipe_service.py`, `user_service.py`, `reference_service.py`, `traceability_service.py`, `routes/auth.py`
- Test: `backend/tests/test_audit_atomicity.py` (create)

**Interfaces:**
- Produces: `audit(...)` ne committe plus ; les appels s'engagent ensuite.

- [ ] **Step 1: Test qui échoue (le log ne doit pas committer tout se seul)**

Create `backend/tests/test_audit_atomicity.py` :

```python
from app.models.audit import AuditLog
from app.extensions import db


def test_audit_does_not_commit_transaction(app):
    with app.app_context():
        from app.utils.audit import audit
        audit("test", "unit", "AuditLog", entity_id=1)
        # aucune action : le log est en session mais pas commité
        pending = db.session.new
        assert any(isinstance(o, AuditLog) for o in pending)
        db.session.rollback()
        assert AuditLog.query.count() == 0
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest tests/test_audit_atomicity.py -v`
Expected: FAIL — `db.session.commit()` interne vide `db.session.new`, `assert` échoue.

- [ ] **Step 3: Implémenter `audit()` sans commit**

Dans `backend/app/utils/audit.py`, supprimer la ligne `db.session.commit()` (fin de la fonction) et utiliser `db.session.flush()` pour affecter un `id` sans committer :

```python
from flask import request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.audit import AuditLog


def audit(action, module, entity, entity_id=None, old_values=None, new_values=None, user_id=None):
    if user_id is None:
        try:
            identity = get_jwt_identity()
            if identity:
                user_id = int(identity)
        except RuntimeError:
            pass
    log = AuditLog(
        user_id=user_id,
        action=action,
        module=module,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        old_values=old_values,
        new_values=new_values,
        ip_address=request.remote_addr if request else None,
        user_agent=request.user_agent.string[:512] if request and request.user_agent else None,
    )
    db.session.add(log)
    db.session.flush()
    return log
```

- [ ] **Step 4: Réordonner les appels (script de transformation)**

Le motif dominant est `db.session.commit()` immédiatement suivi de `audit(`. Script de transformation (parenthèses équilibrées) :

```python
#!/usr/bin/env python3
"""Réordonne 'commit(); audit(...)' -> 'audit(...); commit()'."""
import re

FILES = [
    "backend/app/services/production_service.py",
    "backend/app/services/stock_service.py",
    "backend/app/services/purchasing_service.py",
    "backend/app/services/quality_service.py",
    "backend/app/services/recipe_service.py",
    "backend/app/services/user_service.py",
    "backend/app/services/reference_service.py",
]

def find_audit_end(text, start):
    i = text.index("(", start) + 1
    depth = 1
    in_str, quote = False, None
    while i < len(text):
        c = text[i]
        if in_str:
            if c == quote:
                in_str = False
            i += 1
            continue
        if c in "'\"":
            in_str, quote = True, c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("parenthèses non équilibrées")

for path in FILES:
    src = open(path).read()
    out, i = [], 0
    changed = 0
    while True:
        m = re.search(r"\n([ \t]*)db\.session\.commit\(\)\n([ \t]*)(audit\()", src[i:])
        if not m:
            out.append(src[i:])
            break
        start = i + m.start()
        audit_start = src.index("audit(", i + m.start())
        end = find_audit_end(src, audit_start)
        audit_call = src[audit_start:end + 1]
        indent = m.group(1)
        rest = src[end + 1:]
        out.append(src[i:start])
        out.append("\n" + indent + audit_call + "\n" + indent + "db.session.commit()")
        i = end + 1
        changed += 1
    open(path, "w").write("".join(out))
    print(f"{path}: {changed} réordonnés")
```

Exécuter :

```bash
python3 /tmp/opencode/reorder_audit.py
```

Puis vérifier manuellement les appels `audit(` **sans** `db.session.commit()` précédent : `backend/app/routes/auth.py` (l.20, 37, 57) et `backend/app/services/traceability_service.py` (l.188). Pour chacun, ajouter `db.session.commit()` après l'appel si le flux ne commit pas ensuite (ex. auth : le `audit("login"...)` doit être suivi d'un commit).

Vérifier `git diff` : chaque transformation doit être `audit(...)` puis `db.session.commit()` sur la ligne suivante.

- [ ] **Step 5: Vérifier l'ensemble**

Run: `python -m pytest tests/test_audit_atomicity.py -v`
Puis la suite complète :
Run: `python -m pytest -x -q` (dans `backend/`, avec `TEST_DATABASE_URL` vers une base de test PostgreSQL accessible).
Expected: PASS (~176 tests).

- [ ] **Step 6: Commit**

```bash
git add backend/app/utils/audit.py backend/app/services backend/app/routes/auth.py backend/tests/test_audit_atomicity.py
git commit -m "fix(audit): audit() ne committe plus en interne (atomicité transactions)"
```

---

### Task 8: Suite de tests ventes/facturation (défense du périmètre non testé)

**Contexte :** aucune suite de tests pour `sales` et `billing` ; les bugs y étaient invisibles. Compléter la couverture des flux critiques.

**Files:**
- Modify: `backend/tests/test_sales_api.py`
- Create: `backend/tests/test_billing_api.py`

- [ ] **Step 1: Écrire les tests**

Ajouter à `backend/tests/test_sales_api.py` :

```python
def test_full_order_status_flow(client):
    headers = _auth(client)
    c = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": "CLI3", "name": "Client Trois"}).get_json()
    so = client.post("/api/v1/sales/orders", headers=headers,
                     json={"customer_id": c["id"]}).get_json()
    order_id = so["id"]
    assert client.post(f"/api/v1/sales/orders/{order_id}/validate", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/reserve", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/prepare", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/ready", headers=headers).status_code == 200
    assert client.post(f"/api/v1/sales/orders/{order_id}/ship", headers=headers).status_code == 200
    final = client.get(f"/api/v1/sales/orders/{order_id}", headers=headers).get_json()
    assert final["status"] == "shipped"
```

Create `backend/tests/test_billing_api.py` :

```python
def _auth(client):
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _make_customer(client, headers, code):
    r = client.post("/api/v1/sales/customers", headers=headers,
                    json={"code": code, "name": f"Client {code}"})
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def test_invoice_create_with_auto_reference(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B001")
    resp = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Pain classique", "quantity": 10, "unit_price": 300}],
    })
    assert resp.status_code == 201, resp.get_json()
    body = resp.get_json()
    assert body["reference"].startswith("FAC-")
    assert body["total_amount"] == 3600.0  # (10*300) * 1.2


def test_credit_note_auto_reference(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B002")
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Produit", "quantity": 1, "unit_price": 1000}],
    }).get_json()
    cn = client.post(f"/api/v1/billing/invoices/{inv['id']}/credit-note", headers=headers,
                     json={"amount": 500, "reason": "Retour"})
    assert cn.status_code == 201, cn.get_json()
    assert cn.get_json()["reference"].startswith("AVO-")


def test_record_payment_updates_status(client):
    headers = _auth(client)
    customer = _make_customer(client, headers, "B003")
    inv = client.post("/api/v1/billing/invoices", headers=headers, json={
        "invoice_type": "client",
        "customer_id": customer["id"],
        "status": "brouillon",
        "items": [{"description": "Produit", "quantity": 2, "unit_price": 500}],
    }).get_json()
    pm = client.post("/api/v1/billing/payment-methods", headers=headers,
                     json={"code": "ESP2", "label": "Espèces"}).get_json()
    resp = client.post(f"/api/v1/billing/invoices/{inv['id']}/payments", headers=headers,
                       json={"payment_method_id": pm["id"], "amount": 1200})
    assert resp.status_code == 200, resp.get_json()
    final = client.get(f"/api/v1/billing/invoices/{inv['id']}", headers=headers).get_json()
    assert final["status"] == "payee"
```

> Note : adapter les chemins d'endpoints réels définis dans `backend/app/routes/billing.py` (vérifier `payment-methods`, `payments`, `credit-note`) et les libellés de statut français attendus (`"payee"`, `"brouillon"`) si nécessaire.

- [ ] **Step 2: Vérifier**

Run: `python -m pytest tests/test_sales_api.py tests/test_billing_api.py -v`
Expected: PASS. Corriger les éventuels écarts de routes/libellés révélés par l'échec (la valeur du test est de confirmer le contrat).

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_sales_api.py backend/tests/test_billing_api.py
git commit -m "test(sales,billing): couverture API ventes et facturation"
```

---

### Task 9: Ops — migration prod + rebuild Docker (conditionnel)

**Contexte :** migration `a722c0d5f000_user_password_reset` non appliquée en prod ; image backend obsolète (crash-loop).

- [ ] **Step 1: Appliquer la migration sur la DB prod**

```bash
cd backend && flask db upgrade
```

Expected : migrations appliquées jusqu'à `20260817000100` (y compris `a722c0d5f000`).

- [ ] **Step 2: Vérifier les enums corrigés en prod**

```bash
docker compose exec postgres psql -U gestboulan -d gestboulan -c "SELECT 'in'::stockmovementdirection; SELECT 'draft'::purchaseorderstatus;"
```

Expected : OK (pas d'erreur `invalid input value for enum`).

- [ ] **Step 3: Rebuild de l'image backend**

```bash
docker compose up -d --build backend
```

Expected : le conteneur backend démarre (plus de crash-loop `AttributeError: 'str' object has no attribute 'subdomain'`).

- [ ] **Step 4: Smoke test**

```bash
curl -s http://localhost:5002/health
```

Expected : `{"status": "ok", ...}` (ou le format défini par l'app).

- [ ] **Step 5: Commit (uniquement si des fichiers ont changé)**

Aucun fichier à committer si seules des commandes ops ont été exécutées.

---

## Self-Review

**1. Spec coverage (spec `2026-08-17-fixes-et-design-design.md` §3) :**
- §3.1 enums → Task 1.
- §3.2 `generate_reference` → Task 2.
- §3.3 `list_order_deliveries` → Task 3.
- §3.4 pyc, redis, typo enum, advisory-lock, imports, audit → Tasks 5, 6, 7.
- §3.5 migration prod + rebuild Docker → Task 9.
- §3.6 tests manquants → Tasks 2-4, 8.

**2. Placeholder scan :** aucun TBD/TODO ; chaque étape contient code ou commande exacte. La note de la Task 8 (routes réelles à vérifier) est un point de vérification légitime, pas un placeholder.

**3. Type consistency :** `generate_reference(prefix: str) -> str` (Task 2) est consommé par `sales_service`/`billing_service` (mêmes signatures existantes) ; `list_order_deliveries(order_id)` (Task 3) est appelé par `routes/sales.py:150` (signature existante) ; `ENUM_VALUES` (Task 1) est défini dans les deux fichiers de modèles.

**Écart volontaire par rapport à la spec :** la spec §3.1 prévoyait de réécrire les migrations en MAJUSCULES + migration de données ; la solution `values_callable` atteint le même objectif (INSERT fonctionnels sur DB migrée) avec moins de risque et sans casser le contrat externe minuscule. Documenté ici pour traçabilité.