"""Tests CRUD pour les clients avec versioning."""
import pytest

from app.models.sales import Customer, CustomerType, CustomerStatus


@pytest.fixture
def customer_payload():
    return {
        "code": "CUST-TEST-001",
        "name": "Client Test",
        "email": "client@example.com",
        "phone": "+33987654321",
        "city": "Paris",
        "customer_type": "particulier",
        "status": "actif",
    }


class TestCustomerCRUD:
    def test_create_customer_success(self, client, auth_headers, customer_payload):
        """Création réussie d'un client."""
        headers = auth_headers("admin")
        resp = client.post("/api/v1/sales/customers", json=customer_payload, headers=headers)
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["code"] == customer_payload["code"]
        assert data["status"] == CustomerStatus.ACTIF.value

    def test_create_customer_with_credit_limit(self, client, auth_headers):
        """Création d'un client avec credit_limit."""
        headers = auth_headers("admin")
        payload = {"code": "CUST-CREDIT", "name": "Client Crédit", "credit_limit": 5000}
        resp = client.post("/api/v1/sales/customers", json=payload, headers=headers)
        assert resp.status_code == 201
        assert resp.get_json()["credit_limit"] == 5000

    def test_update_customer_with_version(self, client, auth_headers, customer_payload):
        """Mise à jour avec version."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/sales/customers", json=customer_payload, headers=headers)
        customer_id = created.get_json()["id"]
        version = created.get_json()["version"]

        resp = client.put(
            f"/api/v1/sales/customers/{customer_id}",
            json={"name": "Client modifié", "version": version},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["name"] == "Client modifié"

    def test_update_customer_stale_version(self, client, auth_headers, customer_payload):
        """Erreur 409 si version dépassée."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/sales/customers", json=customer_payload, headers=headers)
        customer_id = created.get_json()["id"]

        resp = client.put(
            f"/api/v1/sales/customers/{customer_id}",
            json={"name": "Ancien", "version": 999},
            headers=headers,
        )
        assert resp.status_code == 409

    def test_soft_delete_customer(self, client, auth_headers, customer_payload):
        """Soft-delete."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/sales/customers", json=customer_payload, headers=headers)
        customer_id = created.get_json()["id"]

        resp = client.delete(f"/api/v1/sales/customers/{customer_id}", headers=headers)
        assert resp.status_code == 200

    def test_reactivate_customer(self, client, auth_headers, customer_payload):
        """Réactivation."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/sales/customers", json=customer_payload, headers=headers)
        customer_id = created.get_json()["id"]

        client.delete(f"/api/v1/sales/customers/{customer_id}", headers=headers)
        resp = client.post(f"/api/v1/sales/customers/{customer_id}/reactivate", headers=headers)
        assert resp.status_code == 200

    def test_reactivate_customer_restores_is_active(self, client, auth_headers, customer_payload):
        """La réactivation doit restaurer is_active à True."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/sales/customers", json=customer_payload, headers=headers)
        customer_id = created.get_json()["id"]

        client.delete(f"/api/v1/sales/customers/{customer_id}", headers=headers)
        resp = client.post(f"/api/v1/sales/customers/{customer_id}/reactivate", headers=headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["is_active"] is True
        assert body["status"] == "actif"

    def test_customer_permission_denied(self, client, auth_headers, customer_payload):
        """Permission denied pour un rôle sans customer.update."""
        admin = auth_headers("admin")
        created = client.post("/api/v1/sales/customers", json=customer_payload, headers=admin)
        customer_id = created.get_json()["id"]

        headers = auth_headers("operateur")
        resp = client.put(
            f"/api/v1/sales/customers/{customer_id}",
            json={"name": "Hacké"},
            headers=headers,
        )
        assert resp.status_code == 403

    def test_customer_status_enum(self, client, auth_headers):
        """Rejet d'un statut client invalide."""
        headers = auth_headers("admin")
        payload = {"code": "CUST-ENUM", "name": "Test", "status": "inexistant"}
        resp = client.post("/api/v1/sales/customers", json=payload, headers=headers)
        assert resp.status_code == 422