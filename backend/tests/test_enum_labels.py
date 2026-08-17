from app.extensions import db


def _enum_labels(app, name):
    with app.app_context():
        rows = db.session.execute(
            db.text(
                "SELECT enumlabel FROM pg_enum "
                "JOIN pg_type ON pg_type.oid = pg_enum.enumtypid "
                "WHERE typname = :name ORDER BY enumsortorder"
            ),
            {"name": name},
        ).fetchall()
        return [r[0] for r in rows]


def test_stock_enum_labels_match_migrations(app):
    assert _enum_labels(app, "stockmovementdirection") == ["in", "out"]
    assert _enum_labels(app, "stockmovementtype") == [
        "receipt", "adjustment", "inventory",
        "production_consume", "production_output", "sale", "reservation",
    ]
    assert _enum_labels(app, "adjustmentstatus") == ["draft", "validated", "cancelled"]
    assert _enum_labels(app, "inventorystatus") == ["draft", "complete", "validated"]


def test_purchase_enum_labels_match_migrations(app):
    assert _enum_labels(app, "purchaseorderstatus") == ["draft", "sent", "received", "cancelled"]
