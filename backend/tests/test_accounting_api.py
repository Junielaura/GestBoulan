"""Tests CRUD pour le module Comptabilité (accounts, exercices, périodes, journaux, écritures)."""
import pytest


def _iso(date: str) -> str:
    return f"{date}T00:00:00"


class TestAccountCRUD:
    def test_create_account_success(self, client, auth_headers):
        headers = auth_headers("comptable")
        payload = {"code": "101TEST", "name": "Compte Test", "account_type": "CAPITAL"}
        resp = client.post("/api/v1/accounting/accounts", json=payload, headers=headers)
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["code"] == "101TEST"
        assert data["is_active"] is True

    def test_list_accounts_contains_created(self, client, auth_headers):
        headers = auth_headers("comptable")
        client.post(
            "/api/v1/accounting/accounts",
            json={"code": "102TEST", "name": "Compte Liste", "account_type": "ACTIF"},
            headers=headers,
        )
        resp = client.get("/api/v1/accounting/accounts", headers=headers)
        assert resp.status_code == 200
        codes = [a["code"] for a in resp.get_json()]
        assert "102TEST" in codes

    def test_create_account_invalid_type(self, client, auth_headers):
        headers = auth_headers("comptable")
        resp = client.post(
            "/api/v1/accounting/accounts",
            json={"code": "X", "name": "Bad", "account_type": "INCONNU"},
            headers=headers,
        )
        assert resp.status_code == 400

    def test_create_account_permission_denied(self, client, auth_headers):
        headers = auth_headers("operateur")
        resp = client.post(
            "/api/v1/accounting/accounts",
            json={"code": "103TEST", "name": "Interdit", "account_type": "ACTIF"},
            headers=headers,
        )
        assert resp.status_code == 403


class TestFiscalYearCRUD:
    def test_create_fiscal_year_success(self, client, auth_headers):
        headers = auth_headers("comptable")
        payload = {
            "code": "FY2026",
            "name": "Exercice 2026",
            "start_date": _iso("2026-01-01"),
            "end_date": _iso("2026-12-31"),
        }
        resp = client.post("/api/v1/accounting/fiscal-years", json=payload, headers=headers)
        assert resp.status_code == 201
        assert resp.get_json()["code"] == "FY2026"

    def test_create_fiscal_year_permission_denied(self, client, auth_headers):
        headers = auth_headers("operateur")
        resp = client.post(
            "/api/v1/accounting/fiscal-years",
            json={
                "code": "FYDENY",
                "name": "Deny",
                "start_date": _iso("2026-01-01"),
                "end_date": _iso("2026-12-31"),
            },
            headers=headers,
        )
        assert resp.status_code == 403


class TestAccountingPeriodCRUD:
    def _create_period(self, client, headers, fy_id):
        payload = {
            "code": "P1",
            "name": "Période 1",
            "fiscal_year_id": fy_id,
            "number": 1,
            "start_date": _iso("2026-01-01"),
            "end_date": _iso("2026-03-31"),
        }
        return client.post("/api/v1/accounting/accounting-periods", json=payload, headers=headers)

    def test_create_period_and_close(self, client, auth_headers):
        headers = auth_headers("comptable")
        fy = client.post(
            "/api/v1/accounting/fiscal-years",
            json={
                "code": "FY-P",
                "name": "Exercice P",
                "start_date": _iso("2026-01-01"),
                "end_date": _iso("2026-12-31"),
            },
            headers=headers,
        ).get_json()
        resp = self._create_period(client, headers, fy["id"])
        assert resp.status_code == 201
        period_id = resp.get_json()["id"]

        close = client.post(f"/api/v1/accounting/accounting-periods/{period_id}/close", headers=headers)
        assert close.status_code == 200
        assert close.get_json()["is_closed"] is True

    def test_close_period_permission_denied(self, client, auth_headers):
        headers = auth_headers("comptable")
        fy = client.post(
            "/api/v1/accounting/fiscal-years",
            json={
                "code": "FY-CP",
                "name": "Exercice CP",
                "start_date": _iso("2026-01-01"),
                "end_date": _iso("2026-12-31"),
            },
            headers=headers,
        ).get_json()
        period_id = self._create_period(client, headers, fy["id"]).get_json()["id"]

        deny = client.post(
            f"/api/v1/accounting/accounting-periods/{period_id}/close",
            headers=auth_headers("operateur"),
        )
        assert deny.status_code == 403


class TestJournalCRUD:
    def test_create_journal_success(self, client, auth_headers):
        headers = auth_headers("comptable")
        payload = {"code": "J-ACH", "name": "Journal Achat", "journal_type": "ACHAT"}
        resp = client.post("/api/v1/accounting/journals", json=payload, headers=headers)
        assert resp.status_code == 201
        assert resp.get_json()["code"] == "J-ACH"

    def test_create_journal_invalid_type(self, client, auth_headers):
        headers = auth_headers("comptable")
        resp = client.post(
            "/api/v1/accounting/journals",
            json={"code": "J-BAD", "name": "Bad", "journal_type": "INCONNU"},
            headers=headers,
        )
        assert resp.status_code == 400


class TestJournalEntryLifecycle:
    def _setup_refs(self, client, headers):
        acc1 = client.post(
            "/api/v1/accounting/accounts",
            json={"code": "ACTIF-T", "name": "Actif T", "account_type": "ACTIF"},
            headers=headers,
        ).get_json()
        acc2 = client.post(
            "/api/v1/accounting/accounts",
            json={"code": "DEPENSE-T", "name": "Dépense T", "account_type": "DEPENSE"},
            headers=headers,
        ).get_json()
        journal = client.post(
            "/api/v1/accounting/journals",
            json={"code": "J-ECR", "name": "Journal Ecriture", "journal_type": "GENERAL"},
            headers=headers,
        ).get_json()
        fy = client.post(
            "/api/v1/accounting/fiscal-years",
            json={
                "code": "FY-ECR",
                "name": "Exercice Ecriture",
                "start_date": _iso("2026-01-01"),
                "end_date": _iso("2026-12-31"),
            },
            headers=headers,
        ).get_json()
        period = client.post(
            "/api/v1/accounting/accounting-periods",
            json={
                "code": "PECR",
                "name": "Période Ecriture",
                "fiscal_year_id": fy["id"],
                "number": 1,
                "start_date": _iso("2026-01-01"),
                "end_date": _iso("2026-03-31"),
            },
            headers=headers,
        ).get_json()
        return acc1["id"], acc2["id"], journal["id"], period["id"]

    def test_create_post_reverse_entry(self, client, auth_headers):
        headers = auth_headers("comptable")
        acc1, acc2, journal_id, period_id = self._setup_refs(client, headers)

        entry = client.post(
            "/api/v1/accounting/journal-entries",
            json={
                "journal_id": journal_id,
                "period_id": period_id,
                "description": "Écriture de test",
                "entry_date": _iso("2026-01-15"),
                "lines": [
                    {"account_id": acc1, "debit": 100, "credit": 0, "description": "Débit"},
                    {"account_id": acc2, "debit": 0, "credit": 100, "description": "Crédit"},
                ],
            },
            headers=headers,
        )
        assert entry.status_code in (200, 201)
        entry_id = entry.get_json()["id"]

        post = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/post", headers=headers)
        assert post.status_code == 200
        assert post.get_json()["status"] == "postee"

        reverse = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/reverse", headers=headers)
        assert reverse.status_code == 201

        reverse_again = client.post(
            f"/api/v1/accounting/journal-entries/{entry_id}/reverse", headers=headers
        )
        assert reverse_again.status_code == 409
        assert reverse_again.get_json()["error"]["code"] == "ALREADY_REVERSED"

    def test_reverse_unposted_entry_fails(self, client, auth_headers):
        headers = auth_headers("comptable")
        acc1, acc2, journal_id, period_id = self._setup_refs(client, headers)

        entry = client.post(
            "/api/v1/accounting/journal-entries",
            json={
                "journal_id": journal_id,
                "period_id": period_id,
                "description": "Écriture non postée",
                "entry_date": _iso("2026-01-15"),
                "lines": [
                    {"account_id": acc1, "debit": 50, "credit": 0},
                    {"account_id": acc2, "debit": 0, "credit": 50},
                ],
            },
            headers=headers,
        ).get_json()
        entry_id = entry["id"]

        reverse = client.post(f"/api/v1/accounting/journal-entries/{entry_id}/reverse", headers=headers)
        assert reverse.status_code == 409
        assert reverse.get_json()["error"]["code"] == "ENTRY_NOT_POSTED"
