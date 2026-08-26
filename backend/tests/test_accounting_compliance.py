"""Conformité comptable : périodes fermées, gardes de workflow, audit, lecture."""
import pytest


@pytest.fixture
def admin_headers(client):
    # Le comptable détient accounting.create/validate/close_period/read
    # nécessaires aux mutations comptables (l'admin en est exclu — M4, §7/§23).
    r = client.post("/api/v1/auth/login", json={"identifier": "comptable", "password": "Comptable@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


@pytest.fixture
def auditor_headers(client):
    # Admin : seul rôle avec audit.read parmi les comptes de démo.
    r = client.post("/api/v1/auth/login", json={"identifier": "admin", "password": "Admin@123456"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


@pytest.fixture
def accounting_setup(client, admin_headers):
    """Crée exercice, période ouverte, journal et deux comptes."""
    fy = client.post("/api/v1/accounting/fiscal-years", headers=admin_headers, json={
        "code": "FY-2026", "name": "Exercice 2026",
        "start_date": "2026-01-01T00:00:00", "end_date": "2026-12-31T00:00:00",
    })
    assert fy.status_code == 201, fy.get_json()
    fy_id = fy.get_json()["id"]

    period = client.post("/api/v1/accounting/accounting-periods", headers=admin_headers, json={
        "code": "P-2026-01", "name": "Janvier 2026", "fiscal_year_id": fy_id, "number": 1,
        "start_date": "2026-01-01T00:00:00", "end_date": "2026-01-31T00:00:00",
    })
    assert period.status_code == 201, period.get_json()
    period_id = period.get_json()["id"]

    journal = client.post("/api/v1/accounting/journals", headers=admin_headers, json={
        "code": "VTE", "name": "Journal des ventes", "journal_type": "VENTE",
    })
    assert journal.status_code == 201, journal.get_json()
    journal_id = journal.get_json()["id"]

    acc1 = client.post("/api/v1/accounting/accounts", headers=admin_headers, json={
        "code": "411", "name": "Clients", "account_type": "ACTIF",
    })
    assert acc1.status_code == 201, acc1.get_json()
    acc2 = client.post("/api/v1/accounting/accounts", headers=admin_headers, json={
        "code": "700", "name": "Ventes", "account_type": "REVENUS",
    })
    assert acc2.status_code == 201, acc2.get_json()

    return {
        "period_id": period_id,
        "journal_id": journal_id,
        "acc_debit": acc1.get_json()["id"],
        "acc_credit": acc2.get_json()["id"],
    }


def _entry_payload(setup, **overrides):
    payload = {
        "period_id": setup["period_id"],
        "journal_id": setup["journal_id"],
        "description": "Écriture de test",
        "entry_date": "2026-01-15T00:00:00",
        "lines": [
            {"account_id": setup["acc_debit"], "debit": 100, "credit": 0},
            {"account_id": setup["acc_credit"], "debit": 0, "credit": 100},
        ],
    }
    payload.update(overrides)
    return payload


def test_create_entry_in_closed_period_returns_409(client, admin_headers, accounting_setup):
    period_id = accounting_setup["period_id"]
    resp = client.post(f"/api/v1/accounting/accounting-periods/{period_id}/close",
                       headers=admin_headers)
    assert resp.status_code == 200, resp.get_json()

    resp = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                       json=_entry_payload(accounting_setup))
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "PERIOD_CLOSED"


def test_close_period_with_posted_entries_allowed(client, admin_headers, accounting_setup):
    created = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                          json=_entry_payload(accounting_setup))
    assert created.status_code == 201, created.get_json()
    entry_id = created.get_json()["id"]

    posted = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/post",
                         headers=admin_headers)
    assert posted.status_code == 200, posted.get_json()

    resp = client.post(f"/api/v1/accounting/accounting-periods/{accounting_setup['period_id']}/close",
                       headers=admin_headers)
    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()["is_closed"] is True


def test_cancel_posted_entry_returns_409(client, admin_headers, accounting_setup):
    created = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                          json=_entry_payload(accounting_setup))
    entry_id = created.get_json()["id"]
    client.post(f"/api/v1/accounting/journal-entries/{entry_id}/post", headers=admin_headers)

    resp = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/cancel",
                       headers=admin_headers)
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "ENTRY_ALREADY_POSTED"


def test_get_journal_entries_endpoint(client, admin_headers, accounting_setup):
    created = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                          json=_entry_payload(accounting_setup))
    assert created.status_code == 201, created.get_json()

    resp = client.get("/api/v1/accounting/journal-entries", headers=admin_headers)
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == created.get_json()["id"]


def test_accounting_operations_are_audited(client, admin_headers, auditor_headers, accounting_setup):
    created = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                          json=_entry_payload(accounting_setup))
    entry_id = created.get_json()["id"]
    client.post(f"/api/v1/accounting/journal-entries/{entry_id}/post", headers=admin_headers)

    resp = client.get("/api/v1/audit?module=accounting", headers=auditor_headers)
    assert resp.status_code == 200
    actions = [log["action"] for log in resp.get_json()["items"]]
    assert "create" in actions
    assert "post" in actions


def test_reverse_posted_entry_creates_reversal(client, admin_headers, accounting_setup):
    created = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                          json=_entry_payload(accounting_setup))
    assert created.status_code == 201, created.get_json()
    entry_id = created.get_json()["id"]
    posted = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/post",
                         headers=admin_headers)
    assert posted.status_code == 200, posted.get_json()

    resp = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/reverse",
                       headers=admin_headers)
    assert resp.status_code == 201, resp.get_json()
    body = resp.get_json()
    assert body["status"] == "postee"
    assert body["reversal_of_id"] == entry_id


def test_double_reverse_returns_409(client, admin_headers, accounting_setup):
    created = client.post("/api/v1/accounting/journal-entries", headers=admin_headers,
                          json=_entry_payload(accounting_setup))
    entry_id = created.get_json()["id"]
    client.post(f"/api/v1/accounting/journal-entries/{entry_id}/post", headers=admin_headers)
    client.post(f"/api/v1/accounting/journal-entries/{entry_id}/reverse", headers=admin_headers)

    resp = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/reverse",
                       headers=admin_headers)
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "ALREADY_REVERSED"