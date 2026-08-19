"""Tests CRUD pour les fournisseurs avec versioning."""
import pytest

from app.models.purchasing import Supplier


@pytest.fixture
def supplier_payload():
    return {
        "code": "SUP-TEST-001",
        "name": "Fournisseur Test",
        "email": "test@example.com",
        "phone": "+33123456789",
    }


class TestSupplierCRUD:
    def test_create_supplier_success(self, client, auth_headers, supplier_payload):
        """Création réussie d'un fournisseur."""
        headers = auth_headers("admin")
        resp = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["code"] == supplier_payload["code"]
        assert data["is_active"] is True
        assert data["version"] == 1

    def test_create_supplier_duplicate_code(self, client, auth_headers, supplier_payload):
        """Rejet d'un fournisseur avec code déjà utilisé."""
        headers = auth_headers("admin")
        resp1 = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        assert resp1.status_code == 201
        resp2 = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        assert resp2.status_code == 409
        assert resp2.get_json()["error"]["code"] == "DUPLICATE_SUPPLIER"

    def test_update_supplier_with_version(self, client, auth_headers, supplier_payload):
        """Mise à jour en_ENV with version correct."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        supplier_id = created.get_json()["id"]
        version = created.get_json()["version"]

        resp = client.put(
            f"/api/v1/suppliers/{supplier_id}",
            json={"name": "Nom modifié", "version": version},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.get_json()["name"] == "Nom modifié"

    def test_update_supplier_stale_version_conflict(self, client, auth_headers, supplier_payload):
        """Mise à jour rejetée si version stale."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        supplier_id = created.get_json()["id"]

        resp = client.put(
            f"/api/v1/suppliers/{supplier_id}",
            json={"name": "Ancienne", "version": 0},
            headers=headers,
        )
        assert resp.status_code == 409
        assert resp.get_json()["error"]["code"] == "STALE_VERSION"

    def test_soft_delete_supplier(self, client, auth_headers, supplier_payload):
        """Soft-delete active."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        supplier_id = created.get_json()["id"]

        resp = client.delete(f"/api/v1/suppliers/{supplier_id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["is_active"] is False

    def test_reactivate_supplier(self, client, auth_headers, supplier_payload):
        """Réactivation du fournisseur."""
        headers = auth_headers("admin")
        created = client.post("/api/v1/suppliers", json=supplier_payload, headers=headers)
        supplier_id = created.get_json()["id"]

        client.delete(f"/api/v1/suppliers/{supplier_id}", headers=headers)
        resp = client.post(
            f"/api/v1/suppliers/{supplier_id}/reactivate", headers=headers
        )
        assert resp.status_code == 200
        assert resp.get_json()["is_active"] is True

    def test_get_supplier_not_found(self, client, auth_headers):
        """Erreur 404 si fournisseur introuvable."""
        headers = auth_headers("admin")
        resp = client.get("/api/v1/suppliers/99999", headers=headers)
        assert resp.status_code == 404

    def test_soft_delete_permission_denied(self, client, auth_headers, supplier_payload):
        """Interdit pour un rôle sans permission supplier.delete."""
        admin = auth_headers("admin")
        created = client.post("/api/v1/suppliers", json=supplier_payload, headers=admin)
        supplier_id = created.get_json()["id"]

        headers = auth_headers("operateur")
        resp = client.delete(f"/api/v1/suppliers/{supplier_id}", headers=headers)
        assert resp.status_code == 403