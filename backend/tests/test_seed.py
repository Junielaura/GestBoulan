import pytest

from app.extensions import db
from app.models.reference import Product, ProductCategory, RawMaterial, Unit, RawMaterialCategory
from app.models.security import Permission, Role, User
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS
from app.services.seed_service import ensure_base_data, _seed_reference_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def test_ensure_base_data_creates_permissions_roles_and_admin(app):
    with app.app_context():
        ensure_base_data()
        assert Permission.query.count() == len(PERMISSION_DEFINITIONS)
        assert Role.query.count() == len(ROLE_DEFAULT_PERMISSIONS)
        admin = User.query.filter_by(username="admin").first()
        assert admin is not None
        assert "ADMINISTRATEUR" in admin.role_codes
        assert admin.has_permission("product.read")


def test_ensure_base_data_is_idempotent(app):
    with app.app_context():
        ensure_base_data()
        ensure_base_data()
        assert Permission.query.count() == len(PERMISSION_DEFINITIONS)
        assert Role.query.count() == len(ROLE_DEFAULT_PERMISSIONS)
        assert User.query.filter_by(username="admin").count() == 1


def test_seed_creates_reference_data(app):
    with app.app_context():
        ensure_base_data()
        for code in ("KG", "L", "PIECE", "BOITE"):
            assert Unit.query.filter_by(code=code).count() == 1
        assert ProductCategory.query.filter_by(code="PAINS").count() == 1
        assert RawMaterial.query.filter_by(reference="M-FAR-001").count() == 1
        assert Product.query.filter_by(reference="P-PAIN-001").count() == 1


def test_seed_reference_data_idempotent(app):
    with app.app_context():
        ensure_base_data()
        before = Product.query.count()
        ensure_base_data()
        assert Product.query.count() == before


def test_seed_returns_products(app):
    with app.app_context():
        ensure_base_data()
        for ref in ("P-PAIN-001", "P-VIEN-001", "P-GAT-001"):
            assert Product.query.filter_by(reference=ref).count() == 1
        for ref in ("M-FAR-001", "M-CHO-001", "M-CAC-001"):
            assert RawMaterial.query.filter_by(reference=ref).count() == 1


def test_default_stock_location_seeded(app):
    with app.app_context():
        from app.models.stock import StockLocation
        assert StockLocation.query.filter_by(code="DEFAULT").first() is not None


def test_seed_creates_demo_recipes(app):
    with app.app_context():
        from app.models.recipe import Recipe, RecipeVersionStatus
        for code, product_ref in (("R-PAIN-001", "P-PAIN-001"), ("R-VIEN-001", "P-VIEN-001")):
            recipe = Recipe.query.filter_by(code=code).first()
            assert recipe is not None
            product = Product.query.filter_by(reference=product_ref).first()
            assert recipe.product_id == product.id
            current = recipe.current_version()
            assert current is not None
            assert current.status == RecipeVersionStatus.CURRENT.value
            assert len(current.ingredients) >= 1


def test_seed_recipes_idempotent(app):
    with app.app_context():
        from app.models.recipe import Recipe
        before = Recipe.query.count()
        ensure_base_data()
        assert Recipe.query.count() == before


def test_seed_creates_demo_production_order(app):
    with app.app_context():
        from app.models.production import ProductionOrder, ProductionOrderStatus
        order = ProductionOrder.query.filter_by(reference="OF-SEED-200").first()
        assert order is not None
        assert order.qty_prevue == 200
        assert order.status == ProductionOrderStatus.BROUILLON
        assert order.work_center_id is not None


def test_seed_production_idempotent(app):
    with app.app_context():
        from app.models.production import ProductionOrder
        before = ProductionOrder.query.count()
        ensure_base_data()
        assert ProductionOrder.query.count() == before


def test_seed_creates_demo_quality_criteria(app):
    with app.app_context():
        from app.services.seed_service import seed_quality_demo
        from app.models.quality import QualityCriterion, QualityTargetType
        seed_quality_demo()
        for code in ("QC-ASP-001", "QC-COU-001", "QC-ODE-001", "QC-TEX-001",
                     "QC-POI-001", "QC-EMB-001", "QC-ETI-001", "QC-CON-001"):
            crit = QualityCriterion.query.filter_by(code=code).first()
            assert crit is not None, f"critère {code} manquant"
            assert crit.target_type == QualityTargetType.BATCH


def test_seed_quality_idempotent(app):
    with app.app_context():
        from app.services.seed_service import seed_quality_demo
        from app.models.quality import QualityCriterion
        seed_quality_demo()
        before = QualityCriterion.query.count()
        seed_quality_demo()
        assert QualityCriterion.query.count() == before


