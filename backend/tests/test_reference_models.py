from app.extensions import db
from app.models.reference import Product, ProductCategory, RawMaterial, Unit


def test_unit_creation_defaults(app):
    with app.app_context():
        u = Unit(code="TEST_KG", label="Kilogramme")
        u.is_active = False
        db.session.add(u)
        db.session.commit()
        fetched = db.session.get(Unit, u.id)
        assert fetched.code == "TEST_KG"
        assert fetched.is_active is False
        d = fetched.to_dict()
        assert d["code"] == "TEST_KG" and d["label"] == "Kilogramme"
        assert d["is_active"] is False


def test_product_relations(app):
    with app.app_context():
        cat = ProductCategory(code="TEST_PAINS", label="Pains")
        unit = Unit(code="TEST_PIECE", label="Pièce")
        db.session.add_all([cat, unit])
        db.session.commit()
        p = Product(reference="P-TEST-001", label="Pain classique", category=cat,
                    unit=unit, sale_price=1500)
        db.session.add(p)
        db.session.commit()
        fetched = db.session.get(Product, p.id)
        assert fetched.category_id == cat.id
        assert fetched.unit_id == unit.id
        assert fetched.is_finished is True