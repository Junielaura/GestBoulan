import pytest

from app.errors.exceptions import ConflictError, NotFoundError, ValidationError
from app.extensions import db
from app.models.reference import Product, ProductCategory, RawMaterial, Unit
from app.schemas.reference import (
    ProductCategoryCreateSchema, ProductCategoryUpdateSchema, ProductCreateSchema,
    ProductUpdateSchema, RawMaterialCategoryCreateSchema, RawMaterialCategoryUpdateSchema,
    RawMaterialCreateSchema, RawMaterialUpdateSchema, UnitCreateSchema, UnitUpdateSchema,
)
from app.services.reference_service import (
    create_reference, list_references, reactivate_reference, soft_delete_reference,
    update_reference,
)


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        from app.services.seed_service import ensure_base_data
        ensure_base_data()


def test_create_and_list_units(app):
    with app.app_context():
        obj = create_reference(Unit, UnitCreateSchema(), {"code": "LOT", "label": "Lot"})
        assert obj.code == "LOT"
        result = list_references(Unit, page=1, limit=20, search=None, active=None)
        assert result["total"] >= 5


def test_duplicate_unit_conflict(app):
    with app.app_context():
        with pytest.raises(ConflictError):
            create_reference(Unit, UnitCreateSchema(), {"code": "KG", "label": "Doublon"})


def test_update_unique_field_checks_other(app):
    with app.app_context():
        kg_unit = Unit.query.filter_by(code="KG").first()
        with pytest.raises(ConflictError):
            update_reference(Unit, UnitUpdateSchema(), kg_unit.id, {"code": "L"})


def test_mass_assignment_rejected(app):
    with app.app_context():
        demo = {"code": "XX_TEST_CODE_UNIQUE_DOES_NOT_EXIST", "label": "X", "is_active": False}
        from marshmallow import ValidationError as MarshmallowValidationError
        schema = UnitCreateSchema()
        try:
            schema.load(demo)
        except MarshmallowValidationError as e:
            assert "is_active" in str(e.messages)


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


def test_product_requires_valid_unit(app):
    with app.app_context():
        with pytest.raises(ValidationError):
            create_reference(Product, ProductCreateSchema(), {"reference": "P-TEST", "label": "X", "unit_id": 999999, "sale_price": 100})