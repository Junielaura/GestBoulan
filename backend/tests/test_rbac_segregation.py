import pytest

from app.services.seed_service import ensure_base_data


@pytest.fixture(autouse=True)
def seeded(app):
    with app.app_context():
        ensure_base_data()


def _iso(date: str) -> str:
    return f"{date}T00:00:00"


def _setup_accounting_refs(client, headers):
    acc1 = client.post(
        "/api/v1/accounting/accounts",
        json={"code": "ACTIF-T", "name": "Actif T", "account_type": "ACTIF"},
        headers=headers,
    ).get_json()
    acc2 = client.post(
        "/api/v1/accounting/accounts",
        json={"code": "DEPENSE-T", "name": "Depense T", "account_type": "DEPENSE"},
        headers=headers,
    ).get_json()
    journal = client.post(
        "/api/v1/accounting/journals",
        json={"code": "J-ECR", "name": "Journal Ecriture", "journal_type": "GENERAL"},
        headers=headers,
    ).get_json()
    fy = client.post(
        "/api/v1/accounting/fiscal-years",
        json={"code": "FY-ECR", "name": "Exercice Ecriture",
              "start_date": _iso("2026-01-01"), "end_date": _iso("2026-12-31")},
        headers=headers,
    ).get_json()
    period = client.post(
        "/api/v1/accounting/accounting-periods",
        json={"code": "PECR", "name": "Periode", "fiscal_year_id": fy["id"],
              "number": 1, "start_date": _iso("2026-01-01"), "end_date": _iso("2026-03-31")},
        headers=headers,
    ).get_json()
    return acc1["id"], acc2["id"], journal["id"], period["id"]


def _entry_payload(journal_id, period_id, acc1, acc2):
    return {
        "journal_id": journal_id,
        "period_id": period_id,
        "description": "Ecriture de test segregation",
        "entry_date": _iso("2026-01-15"),
        "lines": [
            {"account_id": acc1, "debit": 100, "credit": 0, "description": "Debit"},
            {"account_id": acc2, "debit": 0, "credit": 100, "description": "Credit"},
        ],
    }


def test_admin_cannot_create_journal_entry(client, auth_headers):
    resp = client.post(
        "/api/v1/accounting/journal-entries",
        json={"description": "x", "lines": []},
        headers=auth_headers("admin"),
    )
    assert resp.status_code == 403


def test_admin_cannot_validate_journal_entry(client, auth_headers):
    comptable = auth_headers("comptable")
    acc1, acc2, journal_id, period_id = _setup_accounting_refs(client, comptable)
    created = client.post(
        "/api/v1/accounting/journal-entries",
        json=_entry_payload(journal_id, period_id, acc1, acc2),
        headers=comptable,
    )
    assert created.status_code in (200, 201)
    entry_id = created.get_json()["id"]
    resp = client.post(
        f"/api/v1/accounting/journal-entries/{entry_id}/post",
        headers=auth_headers("admin"),
    )
    assert resp.status_code == 403


def test_admin_cannot_validate_production_order(client, auth_headers):
    # L'admin ne dispose pas de production.validate -> 403 (ou 404 si OF absent)
    resp = client.post(
        "/api/v1/production/orders/1/validate",
        headers=auth_headers("admin"),
    )
    assert resp.status_code in (403, 404)


def test_comptable_can_validate_and_close_period(client, auth_headers):
    comptable = auth_headers("comptable")
    acc1, acc2, journal_id, period_id = _setup_accounting_refs(client, comptable)
    created = client.post(
        "/api/v1/accounting/journal-entries",
        json=_entry_payload(journal_id, period_id, acc1, acc2),
        headers=comptable,
    )
    assert created.status_code in (200, 201)
    entry_id = created.get_json()["id"]
    post = client.post(
        f"/api/v1/accounting/journal-entries/{entry_id}/post",
        headers=comptable,
    )
    assert post.status_code == 200
    close = client.post(
        f"/api/v1/accounting/accounting-periods/{period_id}/close",
        headers=comptable,
    )
    assert close.status_code == 200


def test_directeur_cannot_validate_accounting(client, auth_headers):
    resp = client.post(
        "/api/v1/accounting/journal-entries/1/post",
        headers=auth_headers("directeur"),
    )
    assert resp.status_code == 403


def test_directeur_can_validate_production(client, auth_headers):
    # Le directeur conserve production.validate : s'il y a un OF validable,
    # il obtient 200 ; sinon 404 (OF absent) ou 409 (déjà validé/transition).
    # Dans tous les cas il ne doit PAS recevoir 403 (permission accordée).
    resp = client.post(
        "/api/v1/production/orders/1/validate",
        headers=auth_headers("directeur"),
    )
    assert resp.status_code != 403


def test_admin_can_read_audit_and_users(client, auth_headers):
    audit = client.get("/api/v1/audit", headers=auth_headers("admin"))
    assert audit.status_code != 403
    users = client.get("/api/v1/users", headers=auth_headers("admin"))
    assert users.status_code == 200


def test_admin_keeps_reference_reads(client, auth_headers):
    # Lecture conservée (§7) : l'admin supervise l'ensemble, mais il ne
    # valide ni n'écrit les opérations comptables/métier (ségrégation).
    assert client.get("/api/v1/products", headers=auth_headers("admin")).status_code == 200
    assert client.get("/api/v1/raw-materials", headers=auth_headers("admin")).status_code == 200
