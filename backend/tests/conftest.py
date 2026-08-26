import os
from datetime import date

import pytest

from app import create_app
from app.extensions import db
from app.services.seed_service import ensure_base_data

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql://gestboulan:gestboulan@localhost:5434/gestboulan_test",
)


@pytest.fixture(scope="session")
def app():
    application = create_app("testing")
    application.config["SQLALCHEMY_DATABASE_URI"] = TEST_DATABASE_URL
    with application.app_context():
        db.drop_all()
        db.create_all()
        ensure_base_data()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture(autouse=True)
def _reset_db(app):
    """Reinitialise la base entre chaque test (isolation) sans recreer l'app."""
    with app.app_context():
        db.drop_all()
        db.create_all()
        ensure_base_data()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client):
    def _headers(username="admin"):
        demo = {
            "admin": "Admin@123456",
            "directeur": "Directeur@123456",
            "resp_prod": "Production@123456",
            "magasinier": "Magasinier@123456",
            "qualite": "Qualite@123456",
            "commercial": "Commercial@123456",
            "comptable": "Comptable@123456",
            "operateur": "Operateur@123456",
        }
        login = client.post(
            "/api/v1/auth/login",
            json={"identifier": username, "password": demo[username]},
        )
        assert login.status_code == 200
        token = login.get_json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture()
def accounting_defaults(app):
    """Seed un plan comptable minimal + période ouverte.

    Nécessaire depuis M7 : émettre/éditer une facture ou enregistrer un règlement
    exige qu'une période comptable ouverte, un journal et les comptes de base existent
    (voir `test_issue_invoice_fails_without_accounting` qui, au contraire, vérifie
    que l'émission échoue sans ce seed).
    """
    from app.models.accounting import (
        Account, AccountType, Journal, JournalType, AccountingPeriod, FiscalYear,
    )

    with app.app_context():
        fy = FiscalYear(
            code="FYTEST", name="2026", start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31), status="ouverte", is_closed=False,
        )
        db.session.add(fy)
        db.session.flush()  # fy.id must be materialized before the period references it
        period = AccountingPeriod(
            fiscal_year_id=fy.id, code="PTEST", name="Période test", number=1,
            start_date=date(2026, 1, 1), end_date=date(2026, 12, 31),
            status="ouverte", is_closed=False,
        )
        db.session.add(period)
        sales_journal = Journal(
            code="VTE-TEST", name="Ventes",
            journal_type=JournalType.SALES, is_active=True,
        )
        bank_journal = Journal(
            code="BQ-TEST", name="Banque",
            journal_type=JournalType.BANK, is_active=True,
        )
        db.session.add_all([sales_journal, bank_journal])
        revenue = Account(
            code="701-TEST", name="Ventes de marchandises",
            account_type=AccountType.REVENUE, is_active=True,
        )
        bank = Account(
            code="512-TEST", name="Banque - compte courant",
            account_type=AccountType.ASSET, is_active=True,
        )
        db.session.add_all([revenue, bank])
        db.session.commit()
        yield {
            "period_id": period.id,
            "sales_journal_id": sales_journal.id,
            "bank_journal_id": bank_journal.id,
            "revenue_id": revenue.id,
            "bank_account_id": bank.id,
        }
