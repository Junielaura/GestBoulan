import itertools
import pytest
from decimal import Decimal

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.recipe import (
    Recipe, RecipeIngredient, RecipeVersion, RecipeVersionStatus,
)
from app.models.reference import Product, RawMaterial
from app.models.stock import StockBatch, StockMovement, StockMovementDirection, StockMovementType
from app.services import recipe_service
from app.services.seed_service import ensure_base_data
from app.services import stock_service


_SEQ = itertools.count(1)


def _ucode(prefix="R-T"):
    return f"{prefix}-{next(_SEQ)}"


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _ids(app):
    product = Product.query.filter_by(reference="P-PAIN-001").first()
    farine = RawMaterial.query.filter_by(reference="M-FAR-001").first()
    sel = RawMaterial.query.filter_by(reference="M-SEL-001").first()
    levure = RawMaterial.query.filter_by(reference="M-LEV-001").first()
    return product.id, farine.id, sel.id, levure.id


def _stock_in(app, material_id, qty):
    loc = stock_service.ensure_default_location()
    batch = StockBatch(
        material_id=material_id, location_id=loc.id,
        reference=f"TEST-{material_id}-{qty}-{id(qty)}-{_stock_in.counter}",
        received_at=db.func.now(),
    )
    _stock_in.counter += 1
    db.session.add(batch)
    db.session.flush()
    db.session.add(StockMovement(
        batch_id=batch.id, direction=StockMovementDirection.IN,
        movement_type=StockMovementType.RECEIPT, quantity=qty,
    ))
    db.session.commit()


_stock_in.counter = 0


def _reset_stock(app, material_id):
    batches = StockBatch.query.filter_by(material_id=material_id).all()
    for b in batches:
        StockMovement.query.filter_by(batch_id=b.id).delete()
    StockBatch.query.filter_by(material_id=material_id).delete()
    db.session.commit()


def _create_recipe(app, code=_ucode(), product_ref="P-PAIN-001", yield_qty=100, ingredients=None):
    product = Product.query.filter_by(reference=product_ref).first()
    farine = RawMaterial.query.filter_by(reference="M-FAR-001").first()
    sel = RawMaterial.query.filter_by(reference="M-SEL-001").first()
    levure = RawMaterial.query.filter_by(reference="M-LEV-001").first()
    if ingredients is None:
        ingredients = [
            {"raw_material_id": farine.id, "quantity": "25", "loss_pct": "5"},
            {"raw_material_id": sel.id, "quantity": "0.3", "loss_pct": "0"},
            {"raw_material_id": levure.id, "quantity": "0.5", "loss_pct": "0"},
        ]
    recipe = recipe_service.create_recipe({
        "code": code, "product_id": product.id, "label": "Test",
        "yield_qty": yield_qty, "ingredients": ingredients,
    })
    return recipe.id


def test_create_recipe_creates_recipe_and_draft_version(app):
    with app.app_context():
        code = _ucode()
        rid = _create_recipe(app, code=code)
        db_recipe = db.session.get(Recipe, rid)
        assert db_recipe.code == code
        assert db_recipe.draft_version().version == "1.0"
        assert db_recipe.current_version() is None
        assert len(db_recipe.draft_version().ingredients) == 3


def test_create_recipe_duplicate_code_raises(app):
    with app.app_context():
        dup_code = _ucode()
        _create_recipe(app, code=dup_code)
        with pytest.raises(ConflictError):
            _create_recipe(app, code=dup_code)


def test_create_recipe_unknown_product_raises(app):
    with app.app_context():
        _, farine_id, _, _ = _ids(app)
        with pytest.raises(ValidationError):
            recipe_service.create_recipe({
                "code": "R-UNK-001", "product_id": 999999, "yield_qty": 100,
                "ingredients": [{"raw_material_id": farine_id, "quantity": "1"}],
            })


def _make_unfinished_product(app):
    ref = Product.query.filter_by(reference="P-PAIN-001").first()
    produit = Product(
        reference="P-RAW-TEST-001", label="Produit brut test",
        category_id=ref.category_id, unit_id=ref.unit_id, is_finished=False,
    )
    db.session.add(produit)
    db.session.commit()
    return produit.id


def test_create_recipe_non_finished_product_rejected(app):
    with app.app_context():
        produit_id = _make_unfinished_product(app)
        farine_id = _ids(app)[1]
        with pytest.raises(ValidationError) as exc:
            recipe_service.create_recipe({
                "code": "R-RAW-001", "product_id": produit_id, "yield_qty": 100,
                "ingredients": [{"raw_material_id": farine_id, "quantity": "1"}],
            })
        assert exc.value.code == "PRODUCT_NOT_FINISHED"


def test_create_recipe_empty_ingredients_raises(app):
    with app.app_context():
        product_id, _, _, _ = _ids(app)
        with pytest.raises(ValidationError):
            recipe_service.create_recipe({
                "code": "R-EMPTY-001", "product_id": product_id, "yield_qty": 100,
                "ingredients": [],
            })


def test_create_recipe_duplicate_ingredient_raises(app):
    with app.app_context():
        product_id, farine_id, _, _ = _ids(app)
        with pytest.raises(ValidationError) as exc:
            recipe_service.create_recipe({
                "code": "R-DUPI-001", "product_id": product_id, "yield_qty": 100,
                "ingredients": [
                    {"raw_material_id": farine_id, "quantity": "1"},
                    {"raw_material_id": farine_id, "quantity": "2"},
                ],
            })
        assert exc.value.code == "DUPLICATE_INGREDIENT"


def test_create_recipe_unknown_material_raises(app):
    with app.app_context():
        product_id, _, _, _ = _ids(app)
        with pytest.raises(ValidationError) as exc:
            recipe_service.create_recipe({
                "code": "R-UNM-001", "product_id": product_id, "yield_qty": 100,
                "ingredients": [{"raw_material_id": 999999, "quantity": "1"}],
            })
        assert exc.value.code == "UNKNOWN_RAW_MATERIAL"


def test_update_recipe_creates_new_draft_and_archives_current(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        farine = _ids(app)[1]
        recipe_service.update_recipe(rid, {
            "label": "Nouveau libellé",
            "ingredients": [{"raw_material_id": farine, "quantity": "26"}],
        })
        db_recipe = db.session.get(Recipe, rid)
        assert db_recipe.label == "Nouveau libellé"
        assert db_recipe.current_version().version == "1.0"
        draft = db_recipe.draft_version()
        assert draft is not None
        assert draft.version == "1.1"
        assert draft.ingredients[0].quantity == Decimal("26")


def test_update_recipe_modifies_existing_draft(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        farine = _ids(app)[1]
        recipe_service.update_recipe(rid, {
            "label": "Draft edited",
            "ingredients": [{"raw_material_id": farine, "quantity": "27"}],
        })
        db_recipe = db.session.get(Recipe, rid)
        drafts = [v for v in db_recipe.versions if v.status == "draft"]
        assert len(drafts) == 1
        assert db_recipe.draft_version().ingredients[0].quantity == Decimal("27")
        assert db_recipe.label == "Draft edited"


def test_publish_recipe_archives_previous_current(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        recipe_service.version_recipe(rid)
        db_recipe = db.session.get(Recipe, rid)
        assert db_recipe.draft_version().version == "1.1"
        recipe_service.publish_recipe(rid)
        db_recipe = db.session.get(Recipe, rid)
        current = db_recipe.current_version()
        assert current.version == "1.1"
        archived = [v for v in db_recipe.versions if v.status == "archived"]
        assert len(archived) == 1
        assert archived[0].version == "1.0"


def test_publish_recipe_without_draft_raises(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        with pytest.raises(ConflictError) as exc:
            recipe_service.publish_recipe(rid)
        assert exc.value.code == "RECIPE_NOT_VERSIONABLE"


def test_update_recipe_on_archived_version_rejected(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        recipe_service.version_recipe(rid)
        recipe_service.publish_recipe(rid)
        farine = _ids(app)[1]
        current = db.session.get(Recipe, rid).current_version()
        with pytest.raises(ConflictError) as exc:
            recipe_service._update_version_content(current, {
                "yield_qty": 100,
                "ingredients": [{"raw_material_id": farine, "quantity": "10"}],
            })
        assert exc.value.code == "RECIPE_VERSION_LOCKED"


def test_compute_requirements_proportional(app):
    with app.app_context():
        _, farine_id, sel_id, levure_id = _ids(app)
        rid = _create_recipe(app, code=_ucode(), ingredients=[
            {"raw_material_id": farine_id, "quantity": "25", "loss_pct": "0"},
            {"raw_material_id": sel_id, "quantity": "0.3", "loss_pct": "0"},
            {"raw_material_id": levure_id, "quantity": "0.5", "loss_pct": "0"},
        ])
        recipe_service.publish_recipe(rid)
        needs = recipe_service.compute_requirements(recipe_id=rid, target_qty=100)
        farine_need = next(n for n in needs if n["reference"] == "M-FAR-001")
        assert farine_need["quantity"] == Decimal("25.000")
        sel_need = next(n for n in needs if n["reference"] == "M-SEL-001")
        assert sel_need["quantity"] == Decimal("0.300")


def test_compute_requirements_scaled(app):
    with app.app_context():
        _, farine_id, sel_id, levure_id = _ids(app)
        rid = _create_recipe(app, code=_ucode(), yield_qty=100, ingredients=[
            {"raw_material_id": farine_id, "quantity": "25", "loss_pct": "0"},
            {"raw_material_id": sel_id, "quantity": "0.3", "loss_pct": "0"},
            {"raw_material_id": levure_id, "quantity": "0.5", "loss_pct": "0"},
        ])
        recipe_service.publish_recipe(rid)
        needs = recipe_service.compute_requirements(recipe_id=rid, target_qty=1000)
        farine_need = next(n for n in needs if n["reference"] == "M-FAR-001")
        assert farine_need["quantity"] == Decimal("250.000")
        sel_need = next(n for n in needs if n["reference"] == "M-SEL-001")
        assert sel_need["quantity"] == Decimal("3.000")


def test_compute_requirements_applies_loss_pct(app):
    with app.app_context():
        _, farine_id, _, _ = _ids(app)
        rid = _create_recipe(app, code=_ucode(), ingredients=[
            {"raw_material_id": farine_id, "quantity": "25", "loss_pct": "5"},
        ])
        recipe_service.publish_recipe(rid)
        needs = recipe_service.compute_requirements(recipe_id=rid, target_qty=100)
        farine_need = next(n for n in needs if n["reference"] == "M-FAR-001")
        assert farine_need["quantity"] == Decimal("26.250")


def test_compute_requirements_with_explicit_version(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        version_id = recipe_service.get_recipe(rid)["current_version"]["id"]
        needs = recipe_service.compute_requirements(version_id=version_id, target_qty=50)
        farine_need = next(n for n in needs if n["reference"] == "M-FAR-001")
        assert farine_need["quantity"] == Decimal("13.125")


def test_compute_requirements_invalid_target_raises(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        with pytest.raises(ValidationError) as exc:
            recipe_service.compute_requirements(recipe_id=rid, target_qty=0)
        assert exc.value.code == "INVALID_TARGET_QUANTITY"


def test_compute_requirements_recipe_not_found(app):
    with app.app_context():
        with pytest.raises(NotFoundError):
            recipe_service.compute_requirements(recipe_id=999999, target_qty=10)


def test_check_availability_ok(app):
    with app.app_context():
        _, farine_id, _, _ = _ids(app)
        _reset_stock(app, farine_id)
        rid = _create_recipe(app, code=_ucode(), ingredients=[
            {"raw_material_id": farine_id, "quantity": "25", "loss_pct": "0"},
        ])
        recipe_service.publish_recipe(rid)
        _stock_in(app, farine_id, Decimal("200"))
        result = recipe_service.check_availability(recipe_id=rid, target_qty=100)
        assert result["ok"] is True
        farine_row = next(r for r in result["items"] if r["reference"] == "M-FAR-001")
        assert farine_row["status"] == "ok"
        assert farine_row["available"] == Decimal("200.000")


def test_check_availability_insufficient(app):
    with app.app_context():
        _, farine_id, _, _ = _ids(app)
        _reset_stock(app, farine_id)
        rid = _create_recipe(app, code=_ucode(), ingredients=[
            {"raw_material_id": farine_id, "quantity": "25", "loss_pct": "0"},
        ])
        recipe_service.publish_recipe(rid)
        _stock_in(app, farine_id, Decimal("1"))
        result = recipe_service.check_availability(recipe_id=rid, target_qty=100)
        assert result["ok"] is False
        farine_row = next(r for r in result["items"] if r["reference"] == "M-FAR-001")
        assert farine_row["status"] == "insufficient"
        assert farine_row["shortfall"] == Decimal("24.000")


def test_version_recipe_creates_new_draft(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        recipe_service.version_recipe(rid)
        db_recipe = db.session.get(Recipe, rid)
        assert db_recipe.draft_version().version == "1.1"
        assert db_recipe.current_version().version == "1.0"


def test_get_recipe_includes_current_and_draft(app):
    with app.app_context():
        rid = _create_recipe(app, code=_ucode())
        recipe_service.publish_recipe(rid)
        recipe_service.version_recipe(rid)
        out = recipe_service.get_recipe(rid)
        assert out["current_version"] is not None
        assert out["current_version"]["version"] == "1.0"
        assert out["draft_version"] is not None
        assert out["draft_version"]["version"] == "1.1"


def test_list_recipes_filtered_by_search(app):
    with app.app_context():
        _create_recipe(app, code=_ucode())
        lst_code = _ucode()
        _create_recipe(app, code=lst_code)
        out = recipe_service.list_recipes(search=lst_code)
        assert out["total"] == 1
        assert out["items"][0]["code"] == lst_code


def test_next_version_number_increments_minor(app):
    with app.app_context():
        assert recipe_service._next_version_number("1.0") == "1.1"
        assert recipe_service._next_version_number("1.9") == "1.10"
        assert recipe_service._next_version_number("2.0") == "2.1"


def test_recipe_unknown_raises_not_found(app):
    with app.app_context():
        with pytest.raises(NotFoundError):
            recipe_service.get_recipe(999999)
