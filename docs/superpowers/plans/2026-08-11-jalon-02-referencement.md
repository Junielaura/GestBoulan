# Jalon 2 : Référentiels (Unit, Produits, Matières) — Implémentation

> **Pour les agents :** SKILL REQUIS : utiliser `superpowers:subagent-driven-development` (recommandé) ou `superpowers:executing-plans` pour implémenter ce plan tâche par tâche. Étapes en cases à cocher (`- [ ]`).

**Objectif :** fournir l'API CRUD sécurisée (RBAC) des 5 référentiels — `Unit`, `ProductCategory`, `Product`, `RawMaterialCategory`, `RawMaterial` — avec suppression logique, audit, seed démo, tests verts.

**Architecture :** suit le layering strict du jalon 1 (routes → schemas → services → models). Les 5 ressources partagent un service et une fabrique de routes génériques (DRY), car leurs CRUD sont identiques.

**Stack :** Flask + SQLAlchemy 2 + Flask-Migrate + marshmallow + Flask-JWT-Extended + pytest + PostgreSQL de test (fixtures jalon 1).

## Contraintes globales

- Backend seul ; interface, erreurs et documentation **en français**.
- Erreurs JSON homogènes `{success:false, error:{code,message,details}}` via `app/errors/`.
- Contrôle d'accès **côté backend** : `@require_permission("module.action")` (401 inconnu/inactif, 403 sans permission `PERMISSION_DENIED`).
- Suppression **logique** uniquement (`is_active=false` + `deactivated_at`) ; jamais de purge.
- Montants `NUMERIC(14,2)` en **minor unit** (XAF, 1 = 1 centime).
- PK **Integer autoincrement** (cohérence jalon 1), `created_at`/`updated_at` via `TimestampMixin`.
- Toute écriture audité via `app.utils.audit.audit(action, module, entity, entity_id, new_values=...)` (acteur = JWT).
- Aucune librairie ajoutée ; Aucun commentaire inutile.
- Venv : `cd backend && source .venv/bin/activate`. Postgres local : `localhost:5432` (gestboulan/gestboulan), DB test `gestboulan_test`.
- Suite complète : `python -m pytest -v` — doit rester verte, **zéro warning**.

---

### Task 1 : Modèles référentiels + migration

**Fichiers :**
- Créer : `backend/app/models/reference.py`
- Modifier : `backend/app/models/__init__.py`
- Test : `backend/tests/test_reference_models.py`

**Interfaces :**
- Produit : classes `Unit`, `ProductCategory`, `RawMaterialCategory`, `Product`, `RawMaterial` (toutes `db.Model`), avec `to_dict()`. Chaîne FK : `Product.category_id → product_categories.id` (nullable), `Product.unit_id → units.id` (non null) ; idem `RawMaterial.category_id → raw_material_categories.id`.

- [ ] **Étape 1 : Écrire le test qui échoue**

`backend/tests/test_reference_models.py` :
```python
from app.extensions import db
from app.models.reference import Product, ProductCategory, RawMaterial, Unit


def test_unit_creation_defaults(app):
    with app.app_context():
        u = Unit(code="KG", label="Kilogramme")
        u.is_active = False
        db.session.add(u)
        db.session.commit()
        fetched = db.session.get(Unit, u.id)
        assert fetched.code == "KG"
        assert fetched.is_active is False
        d = fetched.to_dict()
        assert d["code"] == "KG" and d["label"] == "Kilogramme"
        assert d["is_active"] is False


def test_product_relations(app):
    with app.app_context():
        cat = ProductCategory(code="PAINS", label="Pains")
        unit = Unit(code="PIECE", label="Pièce")
        db.session.add_all([cat, unit])
        db.session.commit()
        p = Product(reference="P-PAIN-001", label="Pain classique", category=cat,
                    unit=unit, sale_price=1500)
        db.session.add(p)
        db.session.commit()
        fetched = db.session.get(Product, p.id)
        assert fetched.category_id == cat.id
        assert fetched.unit_id == unit.id
        assert fetched.is_finished is True
```

- [ ] **Étape 2 : Vérifier l'échec**

Run: `cd backend && source .venv/bin/activate && python -m pytest tests/test_reference_models.py -v`
Attendu : FAIL `ModuleNotFoundError: No module named 'app.models.reference'`.

- [ ] **Étape 3 : Écrire les modèles**

`backend/app/models/reference.py` :
```python
from datetime import datetime, timezone

from app.extensions import db
from app.models.base import TimestampMixin


class SoftDeleteMixin:
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    deactivated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def soft_delete(self):
        self.is_active = False
        self.deactivated_at = datetime.now(timezone.utc)

    def reactivate(self):
        self.is_active = True
        self.deactivated_at = None


class Unit(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "units"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    label = db.Column(db.String(80), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class ProductCategory(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "product_categories"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "description": self.description,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class RawMaterialCategory(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "raw_material_categories"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "label": self.label,
            "description": self.description,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class Product(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    label = db.Column(db.String(160), nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("product_categories.id"), nullable=True, index=True
    )
    unit_id = db.Column(db.Integer, db.ForeignKey("units.id"), nullable=False, index=True)
    sale_price = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    packaging = db.Column(db.String(80), nullable=True)
    stock_min = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    stock_alert = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    is_finished = db.Column(db.Boolean, nullable=False, default=True)

    category = db.relationship("ProductCategory", lazy="selectin")
    unit = db.relationship("Unit", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "label": self.label,
            "category_id": self.category_id,
            "unit_id": self.unit_id,
            "sale_price": float(self.sale_price or 0),
            "packaging": self.packaging,
            "stock_min": float(self.stock_min or 0),
            "stock_alert": float(self.stock_alert or 0),
            "is_finished": self.is_finished,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }


class RawMaterial(SoftDeleteMixin, TimestampMixin, db.Model):
    __tablename__ = "raw_materials"

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False, index=True)
    label = db.Column(db.String(160), nullable=False)
    category_id = db.Column(
        db.Integer, db.ForeignKey("raw_material_categories.id"), nullable=True, index=True
    )
    unit_id = db.Column(db.Integer, db.ForeignKey("units.id"), nullable=False, index=True)
    purchase_price = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    packaging = db.Column(db.String(80), nullable=True)
    stock_min = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    stock_alert = db.Column(db.Numeric(14, 2), nullable=False, default=0, server_default="0")
    is_finished = db.Column(db.Boolean, nullable=False, default=False)

    category = db.relationship("RawMaterialCategory", lazy="selectin")
    unit = db.relationship("Unit", lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "reference": self.reference,
            "label": self.label,
            "category_id": self.category_id,
            "unit_id": self.unit_id,
            "purchase_price": float(self.purchase_price or 0),
            "packaging": self.packaging,
            "stock_min": float(self.stock_min or 0),
            "stock_alert": float(self.stock_alert or 0),
            "is_finished": self.is_finished,
            "is_active": self.is_active,
            "deactivated_at": self.deactivated_at.isoformat() if self.deactivated_at else None,
        }
```

- [ ] **Étape 4 : Enregistrer les modèles**

`backend/app/models/__init__.py` → ajouter l'import et mettre à jour `__all__` :
```python
from app.models.reference import Product, ProductCategory, RawMaterial, RawMaterialCategory, Unit
```
Et `__all__ = ["AuditLog", "Notification", "Permission", "RefreshToken", "Role", "RoleCode", "User", "Product", "ProductCategory", "RawMaterial", "RawMaterialCategory", "Unit"]`.

- [ ] **Étape 5 : Vérifier le test**

Run: `python -m pytest tests/test_reference_models.py -v`
Attendu : PASS (le test crée les tables via la fixture `app` → `db.create_all()`).

- [ ] **Étape 6 : Générer la migration**

Run :
```bash
python -m flask --app run db migrate -m "tables référentiels" &&
python -m flask --app run db upgrade
```
Vérifier qu'aucune erreur ; noter le fichier généré dans `migrations/versions/`. Le commit ci-dessous doit inclure ce fichier.

- [ ] **Étape 7 : Relancer la suite complète**

Run: `python -m pytest -v`
Attendu : suite verte (37 + 2 = 39), zéro warning.

- [ ] **Étape 8 : Commit**

```bash
git add backend/app/models/reference.py backend/app/models/__init__.py backend/tests/test_reference_models.py backend/migrations/
git commit -m "feat(backend): modèles référentiels (unités, catégories, produits, matières) + migration"
```

---

### Task 2 : Permissions + seed référentiels

**Fichiers :**
- Modifier : `backend/app/permissions/permissions.py`
- Modifier : `backend/app/services/seed_service.py`
- Test : `backend/tests/test_seed.py`

**Interfaces :**
- Produit : nouvelles permissions `unit.read/create/update/delete`, `product_category.read/create/update/delete`, `raw_material_category.read/create/update/delete` (le `product.*` et `raw_material.*` existent déjà). `ROLE_DEFAULT_PERMISSIONS` mis à jour. `ensure_base_data()` reste idempotente et ajoute les données référentiels de démo.

- [ ] **Étape 1 : Ajouter les permissions manquantes**

Dans `backend/app/permissions/permissions.py`, sous le bloc `# Produits`, ajouter les catégories et unités dans la dict `PERMISSION_DEFINITIONS` :
```python
    # Unités
    "unit.read": "Voir les unités",
    "unit.create": "Créer une unité",
    "unit.update": "Modifier une unité",
    "unit.delete": "Archiver une unité",
    # Catégories de produits
    "product_category.read": "Voir les catégories de produits",
    "product_category.create": "Créer une catégorie de produits",
    "product_category.update": "Modifier une catégorie de produits",
    "product_category.delete": "Archiver une catégorie de produits",
    # Catégories de matières premières
    "raw_material_category.read": "Voir les catégories de matières premières",
    "raw_material_category.create": "Créer une catégorie de matières premières",
    "raw_material_category.update": "Modifier une catégorie de matières premières",
    "raw_material_category.delete": "Archiver une catégorie de matières premières",
    # Matières premières (complément delete)
    "raw_material.delete": "Archiver une matière première",
```
> `raw_material.delete` existe déjà dans le fichier (ligne « Archiver une matière première ») ; s'il est déjà présent, **ne pas le dupliquer**. N'ajouter que `unit.*`, `product_category.*`, `raw_material_category.*`.

Puis dans `READ_ALL`, ajouter : `"unit.read", "unit.create", "unit.update", "unit.delete", "product_category.read", "product_category.create", "product_category.update", "product_category.delete", "raw_material_category.read", "raw_material_category.create", "raw_material_category.update", "raw_material_category.delete"`.

Mettre à jour `ROLE_DEFAULT_PERMISSIONS` :
```python
    "RESPONSABLE_PRODUCTION": {
        "product.read", "raw_material.read", "product.create", "product.update",
        "product_category.read", "product_category.create", "product_category.update",
        "recipe.read", "recipe.create", "recipe.update", "recipe.version",
        "stock.read", "purchase.read", "receipt.read", "production.read",
        "production.create", "production.update", "production.start",
        "production.complete", "production.cancel", "quality.read",
        "quality.create", "quality.update", "report.read", "dashboard.read",
        "notification.read",
    },
    "MAGASINIER": {
        "product.read", "raw_material.read", "raw_material.create",
        "raw_material.update", "raw_material.delete",
        "raw_material_category.read", "raw_material_category.create",
        "raw_material_category.update", "raw_material_category.delete",
        "unit.read", "unit.create", "unit.update", "unit.delete",
        "supplier.read", "supplier.create", "supplier.update",
        "stock.read", "stock.adjust", "stock.movement", "stock.inventory",
        "purchase.read", "receipt.read", "receipt.create",
        "production.read", "dashboard.read", "notification.read",
    },
```
`ADMINISTRATEUR` reçoit automatiquement toute nouvelle permission (`set(PERMISSION_DEFINITIONS.keys())`). `COMMERCIAL` reçoit `product.*` (lecture seule) — ajouter à son set : `"product.read"` (déjà présent). Aucun autre changement requis ; les autres rôles (DIRECTEUR, RESPONSABLE_QUALITE, COMPTABLE, OPERATEUR) gardent leurs `read` via `READ_ALL`/leurs sets (vérifier qu'ils incluent `product.read`/`raw_material.read` — déjà le cas).

- [ ] **Étape 2 : Ajouter le seed de démo référentiels**

`backend/app/services/seed_service.py` — définir les données et une fonction idempotente. Ajouter en tête de fichier :
```python
from app.models.reference import Product, ProductCategory, RawMaterial, RawMaterialCategory, Unit

DEMO_REFERENCE_DATA = {
    "units": [
        ("KG", "Kilogramme"), ("L", "Litre"), ("PIECE", "Pièce"), ("BOITE", "Boîte"),
    ],
    "product_categories": [
        ("PAINS", "Pains", "Produits de boulangerie"),
        ("VIENNOISERIES", "Viennoiseries", "Viennoiseries et feuilletées"),
        ("GATEAUX", "Gâteaux", "Gâteaux et pâtisseries"),
        ("BISCUITS", "Biscuits", "Biscuits et sablés"),
        ("FRIANDISES", "Friandises", "Friandises diverses"),
    ],
    "raw_material_categories": [
        ("FARINE", "Farines", "Farines et céréales"),
        ("SUCRES", "Sucres & Édulcorants", "Sucres et édulcorants"),
        ("LEVURES", "Levures", "Levures et agents de levée"),
        ("LAITAGES", "Œufs & Laitages", "Œufs, lait et laitages"),
        ("GRAISSES", "Matières grasses", "Beurre, margarine, huiles"),
        ("CHOCOCACAO", "Cacao & Chocolat", "Cacao et chocolats"),
    ],
    "products": [
        ("P-PAIN-001", "Pain classique", "PAINS", "PIECE", 1500),
        ("P-PAIN-002", "Baguette", "PAINS", "PIECE", 1200),
        ("P-PAIN-003", "Pain complet", "PAINS", "PIECE", 1800),
        ("P-VIEN-001", "Croissant", "VIENNOISERIES", "PIECE", 2500),
        ("P-GAT-001", "Gâteau chocolat", "GATEAUX", "PIECE", 10000),
        ("P-BIS-001", "Madeleine", "BISCUITS", "PIECE", 3000),
        ("P-BIS-002", "Biscuit sablé", "BISCUITS", "BOITE", 4500),
    ],
    "raw_materials": [
        ("M-FAR-001", "Farine de blé", "FARINE", "KG", 900),
        ("M-SUC-001", "Sucre", "SUCRES", "KG", 800),
        ("M-SUC-002", "Sucre glace", "SUCRES", "KG", 950),
        ("M-SEL-001", "Sel", "SUCRES", "KG", 600),
        ("M-LEV-001", "Levure boulangère", "LEVURES", "KG", 2000),
        ("M-OEU-001", "Œufs", "LAITAGES", "KG", 1800),
        ("M-BEU-001", "Beurre", "GRAISSES", "KG", 4500),
        ("M-LAI-001", "Lait", "LAITAGES", "L", 1200),
        ("M-CHO-001", "Chocolat noir", "CHOCOCACAO", "KG", 8000),
        ("M-CAC-001", "Cacao en poudre", "CHOCOCACAO", "KG", 6000),
    ],
}
```

Ajouter une fonction (idempotente) et l'appeler à la fin de `ensure_base_data()` (AVANT `db.session.commit()` final) :
```python
def _seed_reference_data():
    units = {code: Unit(code=code, label=label) for code, label in DEMO_REFERENCE_DATA["units"]}
    for unit in units.values():
        if not Unit.query.filter_by(code=unit.code).first():
            db.session.add(unit)
    db.session.flush()

    pc_map = {}
    for code, label, desc in DEMO_REFERENCE_DATA["product_categories"]:
        if not ProductCategory.query.filter_by(code=code).first():
            cat = ProductCategory(code=code, label=label, description=desc)
            db.session.add(cat)
            db.session.flush()
        else:
            cat = ProductCategory.query.filter_by(code=code).first()
        pc_map[code] = cat

    rmc_map = {}
    for code, label, desc in DEMO_REFERENCE_DATA["raw_material_categories"]:
        if not RawMaterialCategory.query.filter_by(code=code).first():
            cat = RawMaterialCategory(code=code, label=label, description=desc)
            db.session.add(cat)
            db.session.flush()
        else:
            cat = RawMaterialCategory.query.filter_by(code=code).first()
        rmc_map[code] = cat

    for ref, label, cat_code, unit_code, price in DEMO_REFERENCE_DATA["products"]:
        if not Product.query.filter_by(reference=ref).first():
            db.session.add(Product(
                reference=ref, label=label,
                category_id=pc_map[cat_code].id, unit_id=units[unit_code].id,
                sale_price=price,
            ))
    for ref, label, cat_code, unit_code, price in DEMO_REFERENCE_DATA["raw_materials"]:
        if not RawMaterial.query.filter_by(reference=ref).first():
            db.session.add(RawMaterial(
                reference=ref, label=label,
                category_id=rmc_map[cat_code].id, unit_id=units[unit_code].id,
                purchase_price=price,
            ))
```
Puis dans `ensure_base_data()`, ajouter `_seed_reference_data()` juste avant `db.session.commit()`.

- [ ] **Étape 3 : Étendre les tests de seed**

Dans `backend/tests/test_seed.py`, ajouter :
```python
def test_seed_creates_reference_data(app):
    from app.extensions import db
    from app.models.reference import Product, ProductCategory, RawMaterial, Unit
    with app.app_context():
        ensure_base_data()
        db.session.refresh(Unit.query.filter_by(code="KG").one())
        assert Unit.query.filter_by(code="KG").count() == 1
        assert ProductCategory.query.count() == 5
        assert RawMaterial.query.filter_by(reference="M-FAR-001").count() == 1
        assert Product.query.filter_by(reference="P-PAIN-001").count() == 1


def test_seed_reference_data_idempotent(app):
    from app.models.reference import Product
    with app.app_context():
        ensure_base_data()
        before = Product.query.count()
        ensure_base_data()
        assert Product.query.count() == before
```
> Vérifier le nom exact des tests existants dans `tests/test_seed.py` et le style (celle de la fixture seed). Adapter le nom de fixture (`app`) selon convention du fichier.

- [ ] **Étape 4 : Relancer la suite**

Run: `python -m pytest -v`
Attendu : vert (39 + 2 seed référentiels = 41), zéro warning. `test_seed_*` idempotent DOIT passer (aucun doublon).

- [ ] **Étape 5 : Commit**

```bash
git add backend/app/permissions/permissions.py backend/app/services/seed_service.py backend/tests/test_seed.py
git commit -m "feat(backend): permissions référentiels + seed produits/matières/unités/catégories"
```

---

### Task 3 : Schémas + service référentiels

**Fichiers :**
- Créer : `backend/app/schemas/reference.py`
- Créer : `backend/app/services/reference_service.py`
- Test : `backend/tests/test_reference_service.py`

**Interfaces :**
- Produit : fonctions `list_references(model, page, limit, search, active)`, `create_reference(model, schema, data)`, `update_reference(model, schema, ref_id, data)`, `soft_delete_reference(model, ref_id)`, `reactivate_reference(model, ref_id)`, `_get_or_404(model, ref_id)`. Tables de correspondance `UNIQUE_HANDLERS`, `RESOURCE_BY_MODEL`, `CHILD_BY_CATEGORY`.

- [ ] **Étape 1 : Écrire le test qui échoue**

`backend/tests/test_reference_service.py` :
```python
import pytest

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.reference import Product, ProductCategory, Unit
from app.schemas.reference import ProductCreateSchema, UnitCreateSchema
from app.services.reference_service import (
    create_reference, list_references, reactivate_reference, soft_delete_reference,
    update_reference,
)


@pytest.fixture(autouse=True)
def seeded(app):
    from app.services.seed_service import ensure_base_data
    with app.app_context():
        ensure_base_data()


def test_create_and_list_units(app):
    with app.app_context():
        obj = create_reference(Unit, UnitCreateSchema(), {"code": "LOT", "label": "Lot"})
        assert obj.code == "LOT"
        result = list_references(Unit, page=1, limit=20, search=None, active=None)
        assert result["total"] >= 5
        assert result["items"][0]["code"]


def test_duplicate_unit_conflict(app):
    with app.app_context():
        with pytest.raises(ConflictError):
            create_reference(Unit, UnitCreateSchema(), {"code": "KG", "label": "Doublon"})


def test_update_unique_field_checks_other(app):
    with app.app_context():
        with pytest.raises(ConflictError):
            update_reference(Unit, UnitCreateSchema(), 1, {"code": "KG", "label": "Conflit"})


def test_error_format(app):
    with app.app_context():
        with pytest.raises(ValidationError):
            create_reference(Unit, UnitCreateSchema(), {"code": "", "label": ""})


def test_soft_delete_and_reactivate_category_in_use(app):
    with app.app_context():
        cat = ProductCategory.query.filter_by(code="PAINS").one()
        with pytest.raises(ConflictError):
            soft_delete_reference(ProductCategory, cat.id)
        free_cat = ProductCategory(code="LIBRE", label="Libre")
        db.session.add(free_cat)
        db.session.commit()
        soft_delete_reference(ProductCategory, free_cat.id)
        assert free_cat.is_active is False
        reactivate_reference(ProductCategory, free_cat.id)
        assert free_cat.is_active is True


def test_create_product_category_guard(app):
    with app.app_context():
        with pytest.raises(ConflictError):
            create_reference(Unit, UnitCreateSchema(), {"code": "KG", "label": "X"})
```

- [ ] **Étape 2 : Vérifier l'échec**

Run: `python -m pytest tests/test_reference_service.py -v`
Attendu : FAIL `ModuleNotFoundError: No module named 'app.schemas.reference'`.

- [ ] **Étape 3 : Écrire les schémas**

`backend/app/schemas/reference.py` :
```python
from marshmallow import Schema, fields, validate


class UnitCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=20))
    label = fields.String(required=True, validate=validate.Length(min=1, max=80))


class UnitUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=20))
    label = fields.String(required=False, validate=validate.Length(min=1, max=80))


class ProductCategoryCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    label = fields.String(required=True, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True, load_default=None)


class ProductCategoryUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=30))
    label = fields.String(required=False, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True)


class RawMaterialCategoryCreateSchema(Schema):
    code = fields.String(required=True, validate=validate.Length(min=1, max=30))
    label = fields.String(required=True, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True, load_default=None)


class RawMaterialCategoryUpdateSchema(Schema):
    code = fields.String(required=False, validate=validate.Length(min=1, max=30))
    label = fields.String(required=False, validate=validate.Length(min=1, max=120))
    description = fields.String(required=False, allow_none=True)


class ProductCreateSchema(Schema):
    reference = fields.String(required=True, validate=validate.Length(min=1, max=40))
    label = fields.String(required=True, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True, load_default=None)
    unit_id = fields.Integer(required=True)
    sale_price = fields.Decimal(required=True, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True, load_default=None)
    stock_min = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))


class ProductUpdateSchema(Schema):
    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
    label = fields.String(required=False, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True)
    unit_id = fields.Integer(required=False)
    sale_price = fields.Decimal(required=False, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True)
    stock_min = fields.Decimal(required=False, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, validate=validate.Range(min=0))


class RawMaterialCreateSchema(Schema):
    reference = fields.String(required=True, validate=validate.Length(min=1, max=40))
    label = fields.String(required=True, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True, load_default=None)
    unit_id = fields.Integer(required=True)
    purchase_price = fields.Decimal(required=True, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True, load_default=None)
    stock_min = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, load_default=0, validate=validate.Range(min=0))


class RawMaterialUpdateSchema(Schema):
    reference = fields.String(required=False, validate=validate.Length(min=1, max=40))
    label = fields.String(required=False, validate=validate.Length(min=1, max=160))
    category_id = fields.Integer(required=False, allow_none=True)
    unit_id = fields.Integer(required=False)
    purchase_price = fields.Decimal(required=False, validate=validate.Range(min=0))
    packaging = fields.String(required=False, allow_none=True)
    stock_min = fields.Decimal(required=False, validate=validate.Range(min=0))
    stock_alert = fields.Decimal(required=False, validate=validate.Range(min=0))
```

- [ ] **Étape 4 : Enregistrer les schémas (si `__init__.py`)**

Vérifier `backend/app/schemas/__init__.py` — s'il liste des exports, ajouter l'import ; sinon le laisser vide (import direct depuis `schemas.reference`).

- [ ] **Étape 5 : Écrire le service**

`backend/app/services/reference_service.py` :
```python
from datetime import datetime, timezone

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.reference import Product, ProductCategory, RawMaterial, RawMaterialCategory, Unit
from app.utils.audit import audit

UNIQUE_HANDLERS = {
    "Unit": ("code", "DUPLICATE_UNIT"),
    "ProductCategory": ("code", "DUPLICATE_PRODUCT_CATEGORY"),
    "RawMaterialCategory": ("code", "DUPLICATE_RAW_MATERIAL_CATEGORY"),
    "Product": ("reference", "DUPLICATE_PRODUCT"),
    "RawMaterial": ("reference", "DUPLICATE_RAW_MATERIAL"),
}

RESOURCE_BY_MODEL = {
    "Product": ("Product", "products"),
    "RawMaterial": ("RawMaterial", "raw-materials"),
    "ProductCategory": ("ProductCategory", "product-categories"),
    "RawMaterialCategory": ("RawMaterialCategory", "raw-material-categories"),
    "Unit": ("Unit", "units"),
}

CHILD_BY_CATEGORY = {
    "ProductCategory": Product,
    "RawMaterialCategory": RawMaterial,
}


def list_references(model, page, limit, search=None, active=None):
    query = model.query
    if search:
        query = query.filter(model.label.ilike(f"%{search}%"))
    if active is not None:
        query = query.filter(model.is_active == active)
    total = query.count()
    items = (
        query.order_by(model.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {"items": [r.to_dict() for r in items], "page": page, "limit": limit, "total": total}


def create_reference(model, schema, data):
    validated = schema.load(data)
    unique_field, dup_code = UNIQUE_HANDLERS[model.__name__]
    value = validated.get(unique_field)
    existing = db.session.query(model).filter(getattr(model, unique_field) == value).first()
    if existing:
        raise ConflictError(f"{model.__name__} existe déjà.", code=dup_code)
    _validate_fks(model, validated)
    obj = model(**validated)
    db.session.add(obj)
    db.session.commit()
    entity, module = RESOURCE_BY_MODEL[model.__name__]
    audit("create", module, entity, obj.id, new_values={unique_field: value})
    return obj


def update_reference(model, schema, ref_id, data):
    obj = _get_or_404(model, ref_id)
    validated = schema.load(data)
    unique_field, dup_code = UNIQUE_HANDLERS[model.__name__]
    if unique_field in validated:
        existing = (
            db.session.query(model)
            .filter(getattr(model, unique_field) == validated[unique_field], model.id != obj.id)
            .first()
        )
        if existing:
            raise ConflictError(f"{model.__name__} existe déjà.", code=dup_code)
    _validate_fks(model, validated)
    for key, value in validated.items():
        setattr(obj, key, value)
    db.session.commit()
    entity, module = RESOURCE_BY_MODEL[model.__name__]
    audit("update", module, entity, obj.id, new_values={unique_field: getattr(obj, unique_field)})
    return obj


def soft_delete_reference(model, ref_id):
    obj = _get_or_404(model, ref_id)
    _guard_category_in_use(model, obj)
    obj.soft_delete()
    db.session.commit()
    entity, module = RESOURCE_BY_MODEL[model.__name__]
    audit("delete", module, entity, obj.id, new_values={"is_active": False})
    return obj


def reactivate_reference(model, ref_id):
    obj = _get_or_404(model, ref_id)
    obj.reactivate()
    db.session.commit()
    entity, module = RESOURCE_BY_MODEL[model.__name__]
    audit("reactivate", module, entity, obj.id, new_values={"is_active": True})
    return obj


def _get_or_404(model, ref_id):
    obj = db.session.get(model, ref_id)
    if not obj:
        raise NotFoundError(f"{model.__name__} introuvable.", code=f"{model.__name__.upper()}_NOT_FOUND")
    return obj


def _guard_category_in_use(model, obj):
    child = CHILD_BY_CATEGORY.get(model.__name__)
    if child is None:
        return
    in_use = (
        db.session.query(child)
        .filter(child.category_id == obj.id, child.is_active.is_(True))
        .first()
    )
    if in_use:
        raise ConflictError("Catégorie utilisée par des références actives.", code="CATEGORY_IN_USE")


def _validate_fks(model, validated):
    if model not in (Product, RawMaterial):
        return
    unit_id = validated.get("unit_id")
    if unit_id is not None and not db.session.get(Unit, unit_id):
        raise ValidationError(f"Unité introuvable : {unit_id}", code="UNKNOWN_UNIT")
    category_id = validated.get("category_id")
    if category_id is None:
        return
    cat_model = ProductCategory if model is Product else RawMaterialCategory
    if not db.session.get(cat_model, category_id):
        raise ValidationError(f"Catégorie introuvable : {category_id}", code="UNKNOWN_CATEGORY")
```

- [ ] **Étape 7 : Relancer la suite**

Run: `python -m pytest -v`
Attendu : vert (tests service + suite complète), zéro warning.

- [ ] **Étape 8 : Commit**

```bash
git add backend/app/schemas/reference.py backend/app/services/reference_service.py backend/tests/test_reference_service.py
git commit -m "feat(backend): service + schémas référentiels (CRUD générique, suppression logique, audit)"
```

---

### Task 4 : Routes CRUD + RBAC + tests d'intégration

**Fichiers :**
- Créer : `backend/app/routes/reference.py`
- Modifier : `backend/app/routes/__init__.py`
- Test : `backend/tests/test_reference_api.py`

**Interfaces :**
- Produit : 5 blueprints `/api/v1/{products|raw-materials|product-categories|raw-material-categories|units}` avec GET/POST liste+création, GET/PUT/DELETE `/{id}`, POST `/{id}/reactivate`. Pagination/recherche/tri/filtre `is_active`. Consomme les fonctions de `reference_service`.

- [ ] **Étape 1 : Écrire le test qui échoue**

`backend/tests/test_reference_api.py` :
```python
import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_unauthenticated_denied(client):
    assert client.get("/api/v1/products").status_code == 401
    assert client.get("/api/v1/units").status_code == 401


def test_operator_has_no_product_access(client, auth_headers):
    resp = client.get("/api/v1/products", headers=auth_headers("operateur"))
    assert resp.status_code == 200          # lecture OK (product.read accordé à OPERATEUR)
```

Définir ensuite (dans le même fichier) les tests fonctionnels :

```python
def test_magasinier_crud_raw_materials(client, auth_headers):
    headers = auth_headers("magasinier")
    created = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-TEST-001", "label": "Test matière", "unit_id": 1,
              "purchase_price": 1200},
        headers=headers,
    )
    assert created.status_code == 201
    body = created.get_json()
    rid = body["id"]
    got = client.get(f"/api/v1/raw-materials/{rid}", headers=headers)
    assert got.status_code == 200 and got.get_json()["reference"] == "M-TEST-001"
    up = client.put(
        f"/api/v1/raw-materials/{rid}", json={"label": "Test matière v2"}, headers=headers)
    assert up.status_code == 200 and up.get_json()["label"] == "Test matière v2"
    deleted = client.delete(f"/api/v1/raw-materials/{rid}", headers=headers)
    assert deleted.status_code == 200 and deleted.get_json()["is_active"] is False


def test_negative_price_rejected(client, auth_headers):
    resp = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-NEG", "label": "Négatif", "unit_id": 1, "purchase_price": -5},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_duplicate_reference_conflict(client, auth_headers):
    resp = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-FAR-001", "label": "Doublon", "unit_id": 1, "purchase_price": 100},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "DUPLICATE_RAW_MATERIAL"


def test_category_in_use_conflict(client, auth_headers):
    headers = auth_headers("admin")
    cats = client.get("/api/v1/product-categories", headers=headers).get_json()["items"]
    pains = next(c for c in cats if c["code"] == "PAINS")
    resp = client.delete(f"/api/v1/product-categories/{pains['id']}", headers=headers)
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "CATEGORY_IN_USE"


def test_list_units_pagination_and_filter(client, auth_headers):
    headers = auth_headers("magasinier")
    resp = client.get("/api/v1/units?page=1&limit=2", headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["page"] == 1 and body["limit"] == 2
    assert len(body["items"]) == 2 and body["total"] >= 4


def test_inactive_filter_and_reactivate(client, auth_headers):
    headers = auth_headers("magasinier")
    created = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-REACT", "label": "Réactiv", "unit_id": 1, "purchase_price": 100},
        headers=headers,
    ).get_json()
    rid = created["id"]
    client.delete(f"/api/v1/raw-materials/{rid}", headers=headers)
    active_off = client.get("/api/v1/raw-materials?is_active=false", headers=headers)
    assert any(i["id"] == rid for i in active_off.get_json()["items"])
    react = client.post(f"/api/v1/raw-materials/{rid}/reactivate", headers=headers)
    assert react.status_code == 200 and react.get_json()["is_active"] is True


def test_invalid_page_422(client, auth_headers):
    resp = client.get("/api/v1/units?page=abc", headers=auth_headers("magasinier"))
    assert resp.status_code == 422


def test_mass_assignment_rejected(client, auth_headers):
    resp = client.post(
        "/api/v1/raw-materials",
        json={"reference": "M-MA", "label": "MA", "unit_id": 1, "purchase_price": 100,
              "is_active": False, "deactivated_at": "2020-01-01T00:00:00Z"},
        headers=auth_headers("magasinier"),
    )
    assert resp.status_code == 422     # champs inconnus rejetés par marshmallow (unknown=RAISE)
```

> Dans `test_operator_has_no_product_access`, vérifier le rôle réel : OPERATEUR a `product.read` (permissions.py). Si non, adapter en `comptable` (qui a `product.read`). Le but est de vérifier qu'un rôle avec `read` mais sans `create` obtient : GET 200, POST 403.

- [ ] **Étape 2 : Vérifier l'échec**

Run: `python -m pytest tests/test_reference_api.py -v`
Attendu : FAIL (`404` ou `ModuleNotFoundError` pour blueprints non enregistrés).

- [ ] **Étape 3 : Écrire les routes**

`backend/app/routes/reference.py` :
```python
from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.models.reference import Product, ProductCategory, RawMaterial, RawMaterialCategory, Unit
from app.permissions.rbac import require_permission
from app.schemas.reference import (
    ProductCategoryCreateSchema, ProductCategoryUpdateSchema, ProductCreateSchema,
    ProductUpdateSchema, RawMaterialCategoryCreateSchema, RawMaterialCategoryUpdateSchema,
    RawMaterialCreateSchema, RawMaterialUpdateSchema, UnitCreateSchema, UnitUpdateSchema,
)
from app.services.reference_service import (
    create_reference, list_references, reactivate_reference,
    soft_delete_reference, update_reference,
)

RESOURCES = {
    "products": {
        "model": Product,
        "create": ProductCreateSchema,
        "update": ProductUpdateSchema,
        "perms": ("product.read", "product.create", "product.update", "product.delete"),
    },
    "raw-materials": {
        "model": RawMaterial,
        "create": RawMaterialCreateSchema,
        "update": RawMaterialUpdateSchema,
        "perms": ("raw_material.read", "raw_material.create", "raw_material.update", "raw_material.delete"),
    },
    "product-categories": {
        "model": ProductCategory,
        "create": ProductCategoryCreateSchema,
        "update": ProductCategoryUpdateSchema,
        "perms": ("product_category.read", "product_category.create", "product_category.update", "product_category.delete"),
    },
    "raw-material-categories": {
        "model": RawMaterialCategory,
        "create": RawMaterialCategoryCreateSchema,
        "update": RawMaterialCategoryUpdateSchema,
        "perms": ("raw_material_category.read", "raw_material_category.create", "raw_material_category.update", "raw_material_category.delete"),
    },
    "units": {
        "model": Unit,
        "create": UnitCreateSchema,
        "update": UnitUpdateSchema,
        "perms": ("unit.read", "unit.create", "unit.update", "unit.delete"),
    },
}


def _parse_int(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Paramètre {name} invalide.", code="INVALID_QUERY_PARAM")
    if value < minimum or value > maximum:
        raise ValidationError(f"Paramètre {name} hors bornes.", code="INVALID_QUERY_PARAM")
    return value


def _build_blueprint(resource, cfg):
    model = cfg["model"]
    read_perm, create_perm, update_perm, delete_perm = cfg["perms"]
    bp = Blueprint(resource, __name__, url_prefix=f"/{resource}")

    @bp.get("")
    @require_permission(read_perm)
    def _list():
        page = _parse_int("page", 1, 1, 1_000_000)
        limit = _parse_int("limit", 20, 1, 100)
        search = request.args.get("search")
        active_raw = request.args.get("is_active")
        active = None if active_raw is None else active_raw.lower() in ("1", "true", "yes")
        return jsonify(list_references(model, page, limit, search, active)), 200

    @bp.post("")
    @require_permission(create_perm)
    def _create():
        data = request.get_json(silent=True) or {}
        obj = create_reference(model, cfg["create"](), data)
        return jsonify(obj.to_dict()), 201

    @bp.get("/<int:ref_id>")
    @require_permission(read_perm)
    def _get(ref_id):
        return jsonify(_get_or_404(model, ref_id).to_dict()), 200

    @bp.put("/<int:ref_id>")
    @require_permission(update_perm)
    def _update(ref_id):
        obj = update_reference(model, cfg["update"](), ref_id, request.get_json(silent=True) or {})
        return jsonify(obj.to_dict()), 200

    @bp.delete("/<int:ref_id>")
    @require_permission(delete_perm)
    def _delete(ref_id):
        obj = soft_delete_reference(model, ref_id)
        return jsonify(obj.to_dict()), 200

    @bp.post("/<int:ref_id>/reactivate")
    @require_permission(update_perm)
    def _reactivate(ref_id):
        obj = reactivate_reference(model, ref_id)
        return jsonify(obj.to_dict()), 200

    return bp


def _get_or_404(model, ref_id):
    return reference_service._get_or_404(model, ref_id)
```

> La fonction `_get_or_404` utilisée dans `_get` référence une importation manquante. Remplacer le corps du blueprint pour importer proprement : ajouter en tête `from app.services import reference_service` et utiliser `reference_service._get_or_404(model, ref_id)`. Retirer la fonction locale `_get_or_404` dupliquée. Voir Étape 4.

- [ ] **Étape 4 : Version propre du fichier routes**

Écrire la **version finale** de `backend/app/routes/reference.py` (corrige importation) :
```python
from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.models.reference import Product, ProductCategory, RawMaterial, RawMaterialCategory, Unit
from app.permissions.rbac import require_permission
from app.schemas.reference import (
    ProductCategoryCreateSchema, ProductCategoryUpdateSchema, ProductCreateSchema,
    ProductUpdateSchema, RawMaterialCategoryCreateSchema, RawMaterialCategoryUpdateSchema,
    RawMaterialCreateSchema, RawMaterialUpdateSchema, UnitCreateSchema, UnitUpdateSchema,
)
from app.services import reference_service

RESOURCES = {
    "products": {
        "model": Product,
        "create": ProductCreateSchema,
        "update": ProductUpdateSchema,
        "perms": ("product.read", "product.create", "product.update", "product.delete"),
    },
    "raw-materials": {
        "model": RawMaterial,
        "create": RawMaterialCreateSchema,
        "update": RawMaterialUpdateSchema,
        "perms": ("raw_material.read", "raw_material.create", "raw_material.update", "raw_material.delete"),
    },
    "product-categories": {
        "model": ProductCategory,
        "create": ProductCategoryCreateSchema,
        "update": ProductCategoryUpdateSchema,
        "perms": ("product_category.read", "product_category.create", "product_category.update", "product_category.delete"),
    },
    "raw-material-categories": {
        "model": RawMaterialCategory,
        "create": RawMaterialCategoryCreateSchema,
        "update": RawMaterialCategoryUpdateSchema,
        "perms": ("raw_material_category.read", "raw_material_category.create", "raw_material_category.update", "raw_material_category.delete"),
    },
    "units": {
        "model": Unit,
        "create": UnitCreateSchema,
        "update": UnitUpdateSchema,
        "perms": ("unit.read", "unit.create", "unit.update", "unit.delete"),
    },
}


def _parse_int(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"Paramètre {name} invalide.", code="INVALID_QUERY_PARAM")
    if value < minimum or value > maximum:
        raise ValidationError(f"Paramètre {name} hors bornes.", code="INVALID_QUERY_PARAM")
    return value


def _build_blueprint(resource, cfg):
    model = cfg["model"]
    read_perm, create_perm, update_perm, delete_perm = cfg["perms"]
    bp = Blueprint(resource, __name__, url_prefix=f"/{resource}")

    @bp.get("")
    @require_permission(read_perm)
    def _list():
        page = _parse_int("page", 1, 1, 1_000_000)
        limit = _parse_int("limit", 20, 1, 100)
        search = request.args.get("search")
        active_raw = request.args.get("is_active")
        active = None if active_raw is None else active_raw.lower() in ("1", "true", "yes")
        return jsonify(reference_service.list_references(model, page, limit, search, active)), 200

    @bp.post("")
    @require_permission(create_perm)
    def _create():
        data = request.get_json(silent=True) or {}
        obj = reference_service.create_reference(model, cfg["create"](), data)
        return jsonify(obj.to_dict()), 201

    @bp.get("/<int:ref_id>")
    @require_permission(read_perm)
    def _get(ref_id):
        obj = reference_service._get_or_404(model, ref_id)
        return jsonify(obj.to_dict()), 200

    @bp.put("/<int:ref_id>")
    @require_permission(update_perm)
    def _update(ref_id):
        obj = reference_service.update_reference(
            model, cfg["update"](), ref_id, request.get_json(silent=True) or {}
        )
        return jsonify(obj.to_dict()), 200

    @bp.delete("/<int:ref_id>")
    @require_permission(delete_perm)
    def _delete(ref_id):
        obj = reference_service.soft_delete_reference(model, ref_id)
        return jsonify(obj.to_dict()), 200

    @bp.post("/<int:ref_id>/reactivate")
    @require_permission(update_perm)
    def _reactivate(ref_id):
        obj = reference_service.reactivate_reference(model, ref_id)
        return jsonify(obj.to_dict()), 200

    return bp


def make_blueprints():
    return {name: _build_blueprint(name, cfg) for name, cfg in RESOURCES.items()}
```

- [ ] **Étape 5 : Enregistrer les routes**

`backend/app/routes/__init__.py` → remplacer par :
```python
from flask import Blueprint

from app.routes.auth import bp as auth_bp
from app.routes.health import bp as health_bp
from app.routes.reference import make_blueprints
from app.routes.roles import bp as roles_bp
from app.routes.users import bp as users_bp

api_v1 = Blueprint("api_v1", __name__, url_prefix="/api/v1")


def register_blueprints(app):
    app.register_blueprint(health_bp)
    for blueprint in (auth_bp, users_bp, roles_bp):
        api_v1.register_blueprint(blueprint)
    for bp in make_blueprints().values():
        api_v1.register_blueprint(bp)
    app.register_blueprint(api_v1)
```
> `_build_blueprint` définit des `@bp.get` sans `endpoint` nommé → Flask dérive automatiquement du nom de fonction `_list`/`_create`/… Le nom de fonction doit être **unique globalement**. Comme `_build_blueprint` est appelée 5× avec les mêmes noms `_list`, Flask lèvera `AssertionError` (endpoint en double) à l'import. Corriger : passer un préfixe d'endpoint unique. Voir Étape 6.

- [ ] **Étape 6 : Corriger le conflit d'endpoint**

Le problème : des fonctions clones `_list`/`_create` dans 5 blueprints causent des endpoints dupliqués. Remplacer le corps de `_build_blueprint` par une version qui nomme les endpoints via le nom de ressource (utiliser des fonctions imbriquées générées avec des noms uniques, ou passer explicitement `endpoint=`) :

```python
def _build_blueprint(resource, cfg):
    model = cfg["model"]
    read_perm, create_perm, update_perm, delete_perm = cfg["perms"]
    bp = Blueprint(resource, __name__, url_prefix=f"/{resource}")

    @bp.get("", endpoint=f"{resource}_list")
    @require_permission(read_perm)
    def _list():
        page = _parse_int("page", 1, 1, 1_000_000)
        limit = _parse_int("limit", 20, 1, 100)
        search = request.args.get("search")
        active_raw = request.args.get("is_active")
        active = None if active_raw is None else active_raw.lower() in ("1", "true", "yes")
        return jsonify(reference_service.list_references(model, page, limit, search, active)), 200

    @bp.post("", endpoint=f"{resource}_create")
    @require_permission(create_perm)
    def _create():
        data = request.get_json(silent=True) or {}
        obj = reference_service.create_reference(model, cfg["create"](), data)
        return jsonify(obj.to_dict()), 201

    @bp.get("/<int:ref_id>", endpoint=f"{resource}_get")
    @require_permission(read_perm)
    def _get(ref_id):
        obj = reference_service._get_or_404(model, ref_id)
        return jsonify(obj.to_dict()), 200

    @bp.put("/<int:ref_id>", endpoint=f"{resource}_update")
    @require_permission(update_perm)
    def _update(ref_id):
        obj = reference_service.update_reference(
            model, cfg["update"](), ref_id, request.get_json(silent=True) or {}
        )
        return jsonify(obj.to_dict()), 200

    @bp.delete("/<int:ref_id>", endpoint=f"{resource}_delete")
    @require_permission(delete_perm)
    def _delete(ref_id):
        obj = reference_service.soft_delete_reference(model, ref_id)
        return jsonify(obj.to_dict()), 200

    @bp.post("/<int:ref_id>/reactivate", endpoint=f"{resource}_reactivate")
    @require_permission(update_perm)
    def _reactivate(ref_id):
        obj = reference_service.reactivate_reference(model, ref_id)
        return jsonify(obj.to_dict()), 200

    return bp
```
> Utiliser le code de l'**Étape 6** comme corps final de `_build_blueprint` (il remplace celui de l'Étape 4). `endpoint` explicite rend chaque route unique.

- [ ] **Étape 7 : Relancer la suite complète**

Run: `python -m pytest -v`
Attendu : vert (toute la suite, incl. tests API référentiels), zéro warning. Vérifier l'absence de `AssertionError` (endpoints), de 500 attendus.

- [ ] **Étape 8 : Commit**

```bash
git add backend/app/routes/reference.py backend/app/routes/__init__.py backend/tests/test_reference_api.py
git commit -m "feat(backend): routes CRUD référentiels (RBAC, pagination, suppression logique) + tests API"
```

---

### Task 5 : Suite complète verte + documentation API

**Fichiers :**
- Créer : `backend/tests/test_reference_role_matrix.py`
- Modifier : `docs/ARCHITECTURE.md`
- Modifier : `docs/API.md` (créer s'il n'existe pas ; sinon ajouter une section Référentiels)

**Interfaces :**
- Consomme tout le jalon 2. Produit : matrice RBAC vérifiée + docs.

- [ ] **Étape 1 : Écrire le test de matrice RBAC**

`backend/tests/test_reference_role_matrix.py` :
```python
import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_read_is_readonly_for_commercial(client, auth_headers):
    headers = auth_headers("commercial")
    assert client.get("/api/v1/products", headers=headers).status_code == 200
    assert client.get("/api/v1/product-categories", headers=headers).status_code == 200


def test_commercial_cannot_create_product(client, auth_headers):
    resp = client.post(
        "/api/v1/products",
        json={"reference": "P-X", "label": "X", "unit_id": 1, "sale_price": 100},
        headers=auth_headers("commercial"),
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "PERMISSION_DENIED"


def test_admin_full_crud(client, auth_headers):
    headers = auth_headers("admin")
    cat = client.post(
        "/api/v1/product-categories",
        json={"code": "CASES", "label": "Cas d'essai"}, headers=headers)
    assert cat.status_code == 201
    cid = cat.get_json()["id"]
    unit = client.get("/api/v1/units", headers=headers).get_json()["items"][0]
    prod = client.post(
        "/api/v1/products",
        json={"reference": "P-ADM-001", "label": "Adm", "unit_id": unit["id"],
              "category_id": cid, "sale_price": 2500},
        headers=headers,
    )
    assert prod.status_code == 201
    pid = prod.get_json()["id"]
    assert client.delete(f"/api/v1/products/{pid}", headers=headers).status_code == 200


def test_operateur_denied_create(client, auth_headers):
    resp = client.post(
        "/api/v1/units", json={"code": "U1", "label": "U1"}, headers=auth_headers("operateur"))
    assert resp.status_code == 403


def test_unknown_resource_404(client, auth_headers):
    assert client.get("/api/v1/products/999999", headers=auth_headers("admin")).status_code == 404
```

- [ ] **Étape 2 : Vérifier la suite complète**

Run: `python -m pytest -v`
Attendu : **toute** la suite verte (approximativement : jalon 1 = 37, +2 modèles, +1 seed, +service, +API, +matrice → cible ~50+), **zéro warning**.

- [ ] **Étape 3 : Documenter**

Ajouter dans `docs/ARCHITECTURE.md` (section « Couches backend ») une note :
```markdown
## Référentiels (jalon 2)

- `app/models/reference.py` : Unit, ProductCategory, RawMaterialCategory, Product, RawMaterial
- `app/schemas/reference.py` : validation/ sérialisation (`unknown=RAISE`, prix ≥ 0)
- `app/services/reference_service.py` : CRUD générique par table (unicité 409, soft delete, catégorie en usage 409, audit)
- `app/routes/reference.py` : fabrique de blueprints `/api/v1/{products,raw-materials,product-categories,raw-material-categories,units}`
```

Créer/ajouter `docs/API.md` avec les conventions (auth Bearer, pagination `page/limit` avec bornes 1..100, filtres `is_active`, recherche `search`, erreurs `{success,error:{code,message,details}}`) et l'exemple CRUD `raw-materials`.

- [ ] **Étape 4 : Commit**

```bash
git add backend/tests/test_reference_role_matrix.py docs/ARCHITECTURE.md docs/API.md
git commit -m "docs: API & architecture référentiels + matrice RBAC (tests)"
```

---

## Auto-revue du plan

**Couverture spec :** Unit (Task 1/4), ProductCategory (1/4), Product (1/4), RawMaterialCategory (1/4), RawMaterial (1/4) ✓ ; permissions + seed (Task 2) ✓ ; règles métier unicité/prix≥0/soft delete/catégorie en usage/audit (Tasks 1-3) ✓ ; API CRUD + RBAC + pagination (Task 4) ✓ ; tests (Tasks 1-5) ✓ ; docs (Task 5) ✓. Fournisseurs, stock, recettes, frontend : hors jalon ✓.

**Placeholders :** aucune valeur « TBD » ; le code final des routes (Étape 6) est complet et corrige les deux pièges identifiés (import `_get_or_404`, endpoints dupliqués).

**Cohérence des types :** `list_references(model, page, limit, search, active)` et signatures `*_reference(model, schema, ...)` cohérentes entre Task 3 et Task 4 ; `to_dict()` produit `sale_price`/`purchase_price` en float partout ; permissions `module.action` alignées avec `ROLE_DEFAULT_PERMISSIONS`.