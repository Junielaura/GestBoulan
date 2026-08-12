import pytest
from decimal import Decimal

from app.extensions import db
from app.models.reference import Product, RawMaterial
from app.models.recipe import (
    Recipe, RecipeIngredient, RecipeVersion, RecipeVersionStatus,
)
from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _make_recipe(app, code, product_ref="P-PAIN-001"):
    with app.app_context():
        product = Product.query.filter_by(reference=product_ref).first()
        recipe = Recipe(code=code, product_id=product.id, label="Test")
        db.session.add(recipe)
        db.session.commit()
        return recipe.id


def test_recipe_unique_code_per_product(app):
    with app.app_context():
        product = Product.query.filter_by(reference="P-PAIN-001").first()
        db.session.add(Recipe(code="R-DUP-001", product_id=product.id))
        db.session.commit()
        db.session.add(Recipe(code="R-DUP-001", product_id=product.id))
        with pytest.raises(Exception):
            db.session.commit()


def test_recipe_yield_qty_must_be_positive(app):
    with app.app_context():
        product = Product.query.filter_by(reference="P-PAIN-001").first()
        recipe = Recipe(code="R-POS-001", product_id=product.id)
        db.session.add(recipe)
        db.session.commit()
        version = RecipeVersion(
            recipe_id=recipe.id, version="1.0",
            status=RecipeVersionStatus.DRAFT.value, yield_qty=Decimal("0"),
        )
        db.session.add(version)
        with pytest.raises(Exception):
            db.session.commit()


def test_recipe_ingredient_quantity_must_be_positive(app):
    rid = _make_recipe(app, code="R-POS-002")
    with app.app_context():
        version = RecipeVersion(
            recipe_id=rid, version="1.0", yield_qty=Decimal("100"),
            status=RecipeVersionStatus.DRAFT.value,
        )
        db.session.add(version)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        db.session.add(RecipeIngredient(
            version_id=version.id, raw_material_id=rm.id, quantity=Decimal("0"),
        ))
        with pytest.raises(Exception):
            db.session.commit()


def test_recipe_ingredient_loss_pct_must_be_non_negative(app):
    rid = _make_recipe(app, code="R-POS-003")
    with app.app_context():
        version = RecipeVersion(
            recipe_id=rid, version="1.0", yield_qty=Decimal("100"),
            status=RecipeVersionStatus.DRAFT.value,
        )
        db.session.add(version)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        db.session.add(RecipeIngredient(
            version_id=version.id, raw_material_id=rm.id,
            quantity=Decimal("1"), loss_pct=Decimal("-1"),
        ))
        with pytest.raises(Exception):
            db.session.commit()


def test_recipe_ingredient_unique_per_version(app):
    rid = _make_recipe(app, code="R-UNI-001")
    with app.app_context():
        version = RecipeVersion(
            recipe_id=rid, version="1.0", yield_qty=Decimal("100"),
            status=RecipeVersionStatus.DRAFT.value,
        )
        db.session.add(version)
        db.session.commit()
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        db.session.add(RecipeIngredient(
            version_id=version.id, raw_material_id=rm.id, quantity=Decimal("10"),
        ))
        db.session.commit()
        db.session.add(RecipeIngredient(
            version_id=version.id, raw_material_id=rm.id, quantity=Decimal("5"),
        ))
        with pytest.raises(Exception):
            db.session.commit()


def test_recipe_to_dict_includes_product(app):
    rid = _make_recipe(app, code="R-DICT-001")
    with app.app_context():
        recipe = db.session.get(Recipe, rid)
        data = recipe.to_dict(include_current=True)
        assert data["code"] == "R-DICT-001"
        assert data["product"] is not None
        assert data["product"]["reference"] == "P-PAIN-001"
        assert data["current_version"] is None


def test_recipe_version_to_dict(app):
    rid = _make_recipe(app, code="R-DICT-002")
    with app.app_context():
        rm = RawMaterial.query.filter_by(reference="M-FAR-001").first()
        version = RecipeVersion(
            recipe_id=rid, version="1.0", yield_qty=Decimal("100"),
            prep_minutes=30, cook_minutes=20, temperature_c=Decimal("220"),
            instructions="Mélanger, pétrir, cuire.",
            status=RecipeVersionStatus.DRAFT.value,
        )
        db.session.add(version)
        db.session.commit()
        version.ingredients.append(RecipeIngredient(
            raw_material_id=rm.id, quantity=Decimal("25"), loss_pct=Decimal("5"),
        ))
        db.session.commit()
        data = version.to_dict(include_ingredients=True)
        assert data["yield_qty"] == 100.0
        assert data["temperature_c"] == 220.0
        assert data["status"] == "draft"
        assert len(data["ingredients"]) == 1
        assert data["ingredients"][0]["raw_material"]["reference"] == "M-FAR-001"


def test_recipe_can_have_multiple_versions(app):
    rid = _make_recipe(app, code="R-MULT-001")
    with app.app_context():
        v1 = RecipeVersion(
            recipe_id=rid, version="1.0", yield_qty=Decimal("100"),
            status=RecipeVersionStatus.CURRENT.value,
        )
        v2 = RecipeVersion(
            recipe_id=rid, version="1.1", yield_qty=Decimal("100"),
            status=RecipeVersionStatus.DRAFT.value,
        )
        db.session.add_all([v1, v2])
        db.session.commit()
        recipe = db.session.get(Recipe, rid)
        assert len(recipe.versions) == 2
        assert recipe.current_version().version == "1.0"
        assert recipe.draft_version().version == "1.1"
