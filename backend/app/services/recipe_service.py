from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable, List, Optional

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.recipe import (
    Recipe, RecipeIngredient, RecipeVersion, RecipeVersionStatus,
)
from app.models.reference import Product, RawMaterial
from app.services import stock_service
from app.utils.audit import audit

_RECURRING_VERSIONS = (RecipeVersionStatus.DRAFT, RecipeVersionStatus.CURRENT, RecipeVersionStatus.ARCHIVED)

_STATUS_DRAFT = RecipeVersionStatus.DRAFT.value
_STATUS_CURRENT = RecipeVersionStatus.CURRENT.value
_STATUS_ARCHIVED = RecipeVersionStatus.ARCHIVED.value

_QTY_QUANT = Decimal("0.001")


def _material_farine_id():
    with db.session.no_autoflush:
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        return rm.id if rm else None


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(_QTY_QUANT, rounding=ROUND_HALF_UP)


def _get_recipe_or_404(recipe_id):
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe:
        raise NotFoundError("Recette introuvable.", code="RECIPE_NOT_FOUND")
    return recipe


def _get_version_or_404(recipe, version_id):
    version = db.session.get(RecipeVersion, version_id)
    if not version or version.recipe_id != recipe.id:
        raise NotFoundError("Version de recette introuvable.", code="RECIPE_VERSION_NOT_FOUND")
    return version


def get_current_version(recipe_id):
    """Retourne la version `current` d'une recette (point d'intégration jalon 6).

    Lève RECIPE_NOT_FOUND (recette inconnue) ou RECIPE_NOT_VERSIONABLE
    (aucune version publiée). La version figée par l'OF ne change plus jamais.
    """
    recipe = _get_recipe_or_404(recipe_id)
    current = recipe.current_version()
    if not current:
        raise ConflictError(
            "Aucune version publiée pour cette recette.",
            code="RECIPE_NOT_VERSIONABLE",
        )
    return current


def _resolve_version(recipe_id=None, version_id=None):
    if version_id is not None:
        version = db.session.get(RecipeVersion, version_id)
        if not version:
            raise NotFoundError("Version de recette introuvable.", code="RECIPE_VERSION_NOT_FOUND")
        return version
    recipe = _get_recipe_or_404(recipe_id)
    current = recipe.current_version()
    if not current:
        raise ConflictError(
            "Aucune version publiée pour cette recette.",
            code="RECIPE_NOT_VERSIONABLE",
        )
    return current


def _validate_ingredients(ingredients, *, require_material=True):
    if not ingredients:
        raise ValidationError(
            "Une recette doit contenir au moins un ingrédient.",
            code="EMPTY_INGREDIENTS",
        )
    seen = set()
    for ing in ingredients:
        rm_id = ing.get("raw_material_id")
        if rm_id is None:
            raise ValidationError("Matière première requise.", code="INGREDIENT_MISSING_MATERIAL")
        if require_material:
            rm = db.session.get(RawMaterial, rm_id)
            if not rm:
                raise ValidationError(
                    f"Matière première introuvable : {rm_id}",
                    code="UNKNOWN_RAW_MATERIAL",
                )
        if rm_id in seen:
            raise ValidationError(
                "Une même matière ne peut pas apparaître deux fois dans la recette.",
                code="DUPLICATE_INGREDIENT",
            )
        seen.add(rm_id)
        qty = ing.get("quantity")
        if qty is None or Decimal(str(qty)) <= 0:
            raise ValidationError(
                "La quantité d'ingrédient doit être strictement positive.",
                code="INVALID_INGREDIENT_QUANTITY",
            )
        loss = ing.get("loss_pct") or 0
        if Decimal(str(loss)) < 0:
            raise ValidationError(
                "Les pertes théoriques doivent être positives ou nulles.",
                code="INVALID_LOSS_PCT",
            )


def _validate_yield(yield_qty):
    if yield_qty is None or Decimal(str(yield_qty)) <= 0:
        raise ValidationError(
            "Le rendement doit être strictement positif.",
            code="INVALID_YIELD_QTY",
        )


def _validate_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        raise ValidationError(
            f"Produit introuvable : {product_id}",
            code="UNKNOWN_PRODUCT",
        )
    if not product.is_finished:
        raise ValidationError(
            "Le produit cible doit être un produit fini.",
            code="PRODUCT_NOT_FINISHED",
        )
    return product


def _guard_unique_code(code, exclude_id=None):
    q = Recipe.query.filter(Recipe.code == code)
    if exclude_id is not None:
        q = q.filter(Recipe.id != exclude_id)
    if q.first():
        raise ConflictError("Code recette déjà utilisé.", code="DUPLICATE_RECIPE_CODE")


def _attach_ingredients(version, ingredients_data):
    for ing in ingredients_data:
        version.ingredients.append(RecipeIngredient(
            raw_material_id=ing["raw_material_id"],
            quantity=Decimal(str(ing["quantity"])),
            loss_pct=Decimal(str(ing.get("loss_pct") or 0)),
        ))


def _next_version_number(current: str) -> str:
    if not current:
        return "1.0"
    parts = current.split(".")
    if len(parts) < 2 or not parts[-1].isdigit():
        return f"{current}.1"
    head, tail = parts[:-1], parts[-1]
    new_tail = int(tail) + 1
    return ".".join(head + [str(new_tail)])


def _next_version_for_recipe(recipe) -> str:
    highest = None
    for v in recipe.versions:
        if v.version and v.version[0].isdigit():
            if highest is None or v.version > highest:
                highest = v.version
    if highest is None:
        return "1.0"
    return _next_version_number(highest)


def create_recipe(data):
    code = data.get("code")
    if not code:
        raise ValidationError("Code recette requis.", code="INVALID_RECIPE_CODE")
    product_id = data.get("product_id")
    yield_qty = data.get("yield_qty")
    ingredients = data.get("ingredients") or []

    _validate_product(product_id)
    _validate_yield(yield_qty)
    _validate_ingredients(ingredients)
    _guard_unique_code(code)

    recipe = Recipe(
        code=code,
        product_id=product_id,
        label=data.get("label"),
    )
    version = RecipeVersion(
        version="1.0",
        status=_STATUS_DRAFT,
        yield_qty=Decimal(str(yield_qty)),
        prep_minutes=data.get("prep_minutes"),
        cook_minutes=data.get("cook_minutes"),
        temperature_c=Decimal(str(data["temperature_c"])) if data.get("temperature_c") not in (None, "") else None,
        instructions=data.get("instructions"),
    )
    _attach_ingredients(version, ingredients)
    recipe.versions.append(version)
    db.session.add(recipe)
    audit("create", "recipes", "Recipe", recipe.id, new_values={"code": recipe.code})
    db.session.commit()
    return recipe


def get_recipe(recipe_id, include_archived=False):
    recipe = _get_recipe_or_404(recipe_id)
    out = recipe.to_dict(include_current=True)
    out["draft_version"] = recipe.draft_version().to_dict(include_ingredients=True) if recipe.draft_version() else None
    if include_archived:
        out["archived_versions"] = [
            v.to_dict(include_ingredients=True)
            for v in recipe.versions if v.status == _STATUS_ARCHIVED
        ]
    return out


def get_version_detail(recipe_id, version_id):
    recipe = _get_recipe_or_404(recipe_id)
    version = _get_version_or_404(recipe, version_id)
    return version.to_dict(include_ingredients=True)


def list_recipes(page=1, limit=20, search=None):
    query = Recipe.query
    if search:
        like = f"%{search}%"
        query = query.filter(db.or_(Recipe.code.ilike(like), Recipe.label.ilike(like)))
    total = query.count()
    items = (
        query.order_by(Recipe.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [r.to_dict(include_current=True) for r in items],
        "page": page, "limit": limit, "total": total,
    }


def _update_version_content(version, data, *, force_replace_ingredients=False):
    if not version.is_editable():
        raise ConflictError(
            "Une version publiée ou archivée est immuable.",
            code="RECIPE_VERSION_LOCKED",
        )
    if "yield_qty" in data and data["yield_qty"] is not None:
        y = Decimal(str(data["yield_qty"]))
        _validate_yield(y)
        version.yield_qty = y
    for key in ("prep_minutes", "cook_minutes", "instructions", "temperature_c"):
        if key in data:
            value = data[key]
            if key == "temperature_c" and value not in (None, ""):
                value = Decimal(str(value))
            setattr(version, key, value)
    if "ingredients" in data and (data["ingredients"] is not None or force_replace_ingredients):
        ingredients = data.get("ingredients") or []
        _validate_ingredients(ingredients)
        version.ingredients = []
        db.session.flush()
        _attach_ingredients(version, ingredients)


def update_recipe(recipe_id, data):
    recipe = _get_recipe_or_404(recipe_id)

    if "product_id" in data and data["product_id"] is not None:
        _validate_product(data["product_id"])
        recipe.product_id = data["product_id"]
    if "label" in data:
        recipe.label = data["label"]

    draft = recipe.draft_version()
    if draft is not None:
        _update_version_content(draft, data)
    else:
        current = recipe.current_version()
        new_version = RecipeVersion(
            recipe_id=recipe.id,
            version=_next_version_for_recipe(recipe),
            status=_STATUS_DRAFT,
            yield_qty=current.yield_qty if current else Decimal("1"),
            prep_minutes=current.prep_minutes if current else None,
            cook_minutes=current.cook_minutes if current else None,
            temperature_c=current.temperature_c if current else None,
            instructions=current.instructions if current else None,
        )
        if current:
            for ing in current.ingredients:
                new_version.ingredients.append(RecipeIngredient(
                    raw_material_id=ing.raw_material_id,
                    quantity=ing.quantity,
                    loss_pct=ing.loss_pct,
                ))
        recipe.versions.append(new_version)
        db.session.flush()
        _update_version_content(new_version, data, force_replace_ingredients=True)

    audit("update", "recipes", "Recipe", recipe.id, new_values={"code": recipe.code})
    db.session.commit()
    return recipe


def publish_recipe(recipe_id, version_id=None):
    recipe = _get_recipe_or_404(recipe_id)
    if version_id is not None:
        version = _get_version_or_404(recipe, version_id)
    else:
        version = recipe.draft_version()
    if version is None or version.status != _STATUS_DRAFT:
        raise ConflictError(
            "Aucune version brouillon à publier.",
            code="RECIPE_NOT_VERSIONABLE",
        )
    for v in recipe.versions:
        if v.status == _STATUS_CURRENT:
            v.status = _STATUS_ARCHIVED
    version.status = _STATUS_CURRENT
    audit("publish", "recipes", "RecipeVersion", version.id, new_values={"version": version.version})
    db.session.commit()
    return recipe


def version_recipe(recipe_id, data=None):
    recipe = _get_recipe_or_404(recipe_id)
    current = recipe.current_version()
    if current is None:
        raise ConflictError(
            "Impossible de créer une nouvelle version sans version courante.",
            code="RECIPE_NOT_VERSIONABLE",
        )
    new_version = RecipeVersion(
        recipe_id=recipe.id,
        version=_next_version_for_recipe(recipe),
        status=_STATUS_DRAFT,
        yield_qty=current.yield_qty,
        prep_minutes=current.prep_minutes,
        cook_minutes=current.cook_minutes,
        temperature_c=current.temperature_c,
        instructions=current.instructions,
    )
    for ing in current.ingredients:
        new_version.ingredients.append(RecipeIngredient(
            raw_material_id=ing.raw_material_id,
            quantity=ing.quantity,
            loss_pct=ing.loss_pct,
        ))
    recipe.versions.append(new_version)
    if data:
        _update_version_content(new_version, data)
    audit("version", "recipes", "RecipeVersion", new_version.id, new_values={"version": new_version.version})
    db.session.commit()
    return recipe


def compute_requirements(recipe_id=None, version_id=None, target_qty=None):
    if target_qty is None:
        raise ValidationError("Quantité cible requise.", code="INVALID_TARGET_QUANTITY")
    target = Decimal(str(target_qty))
    if target <= 0:
        raise ValidationError(
            "La quantité cible doit être strictement positive.",
            code="INVALID_TARGET_QUANTITY",
        )

    version = _resolve_version(recipe_id=recipe_id, version_id=version_id)
    yield_qty = Decimal(version.yield_qty)
    ratio = target / yield_qty

    needs = []
    for ing in version.ingredients:
        base = Decimal(ing.quantity) * ratio
        with_loss = base * (Decimal(1) + Decimal(ing.loss_pct or 0) / Decimal(100))
        needs.append({
            "raw_material_id": ing.raw_material_id,
            "reference": ing.raw_material.reference if ing.raw_material else None,
            "label": ing.raw_material.label if ing.raw_material else None,
            "unit_code": ing.raw_material.unit.code if ing.raw_material and ing.raw_material.unit else None,
            "quantity": _quantize(with_loss),
        })
    return needs


def check_availability(recipe_id=None, version_id=None, target_qty=None):
    needs = compute_requirements(recipe_id=recipe_id, version_id=version_id, target_qty=target_qty)
    items = []
    all_ok = True
    for need in needs:
        available = stock_service.material_available(need["raw_material_id"]) or Decimal("0")
        needed = need["quantity"]
        status = "ok" if available >= needed else "insufficient"
        shortfall = max(Decimal("0"), needed - Decimal(str(available)))
        if status != "ok":
            all_ok = False
        items.append({
            "raw_material_id": need["raw_material_id"],
            "reference": need["reference"],
            "label": need["label"],
            "unit_code": need["unit_code"],
            "needed": needed,
            "available": _quantize(Decimal(str(available))),
            "status": status,
            "shortfall": _quantize(shortfall),
        })
    return {"ok": all_ok, "items": items}
