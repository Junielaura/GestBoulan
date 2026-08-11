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

MODEL_CODE_MAP = {
    "Unit": "UNIT",
    "ProductCategory": "PRODUCT_CATEGORY",
    "RawMaterialCategory": "RAW_MATERIAL_CATEGORY",
    "Product": "PRODUCT",
    "RawMaterial": "RAW_MATERIAL",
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
        code = MODEL_CODE_MAP.get(model.__name__, model.__name__.upper()) + "_NOT_FOUND"
        raise NotFoundError(f"{model.__name__} introuvable.", code=code)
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