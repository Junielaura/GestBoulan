from flask import Blueprint, jsonify, request

from app.errors.exceptions import ValidationError
from app.permissions.rbac import require_permission
from app.services import recipe_service
from app.schemas.recipe import (
    RecipeCreateSchema, RecipeUpdateSchema, RecipeVersionCreateSchema,
    TargetQuantitySchema,
)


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


def _page_params(limit_default=20):
    page = _parse_int("page", 1, 1, 1_000_000)
    limit = _parse_int("limit", limit_default, 1, 100)
    return page, limit


def build_recipes_blueprint():
    bp = Blueprint("recipes", __name__, url_prefix="/recipes")

    @bp.get("", endpoint="list")
    @require_permission("recipe.read")
    def _list():
        page, limit = _page_params()
        search = request.args.get("search")
        out = recipe_service.list_recipes(page, limit, search=search)
        return jsonify(out), 200

    @bp.post("", endpoint="create")
    @require_permission("recipe.create")
    def _create():
        data = RecipeCreateSchema().load(request.get_json(silent=True) or {})
        recipe = recipe_service.create_recipe(data)
        return jsonify(recipe_service.get_recipe(recipe.id)), 201

    @bp.get("/<int:recipe_id>", endpoint="get")
    @require_permission("recipe.read")
    def _get(recipe_id):
        include_archived = request.args.get("include_archived") in ("1", "true", "yes")
        return jsonify(recipe_service.get_recipe(recipe_id, include_archived=include_archived)), 200

    @bp.get("/<int:recipe_id>/versions/<int:version_id>", endpoint="get_version")
    @require_permission("recipe.read")
    def _get_version(recipe_id, version_id):
        return jsonify(recipe_service.get_version_detail(recipe_id, version_id)), 200

    @bp.put("/<int:recipe_id>", endpoint="update")
    @require_permission("recipe.update")
    def _update(recipe_id):
        data = RecipeUpdateSchema().load(request.get_json(silent=True) or {})
        recipe = recipe_service.update_recipe(recipe_id, data)
        return jsonify(recipe_service.get_recipe(recipe.id)), 200

    @bp.post("/<int:recipe_id>/publish", endpoint="publish")
    @require_permission("recipe.publish")
    def _publish(recipe_id):
        version_id = (request.get_json(silent=True) or {}).get("version_id")
        recipe = recipe_service.publish_recipe(recipe_id, version_id=version_id)
        return jsonify(recipe_service.get_recipe(recipe.id)), 200

    @bp.post("/<int:recipe_id>/versions", endpoint="version")
    @require_permission("recipe.version")
    def _version(recipe_id):
        data = RecipeVersionCreateSchema().load(request.get_json(silent=True) or {})
        recipe = recipe_service.version_recipe(recipe_id, data if data else None)
        return jsonify(recipe_service.get_recipe(recipe.id)), 200

    @bp.post("/<int:recipe_id>/requirements", endpoint="requirements")
    @require_permission("recipe.read")
    def _requirements(recipe_id):
        data = TargetQuantitySchema().load(request.get_json(silent=True) or {})
        needs = recipe_service.compute_requirements(recipe_id=recipe_id, target_qty=data["target_qty"])
        return jsonify({"requirements": needs}), 200

    @bp.post("/<int:recipe_id>/availability", endpoint="availability")
    @require_permission("recipe.read")
    def _availability(recipe_id):
        data = TargetQuantitySchema().load(request.get_json(silent=True) or {})
        result = recipe_service.check_availability(recipe_id=recipe_id, target_qty=data["target_qty"])
        return jsonify(result), 200

    return bp
