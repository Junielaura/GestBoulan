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
        obj = reference_service.update_reference(model, cfg["update"](), ref_id, request.get_json(silent=True) or {})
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


def make_blueprints():
    return {name: _build_blueprint(name, cfg) for name, cfg in RESOURCES.items()}