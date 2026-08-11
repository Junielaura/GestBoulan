def test_mass_assignment_rejected(client, auth_headers):
    # is_active et roles sont des champs INCONNUS du schéma UserCreateSchema
    # (marshmallow 3 → unknown=RAISE par défaut) → 422 VALIDATION_ERROR.
    resp = client.post(
        "/api/v1/users",
        json={
            "username": "hacker",
            "email": "hacker@gestboulan.local",
            "password": "MotDePasse!1",
            "is_active": True,
            "roles": ["ADMINISTRATEUR"],
        },
        headers=auth_headers("admin"),
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_invalid_json_returns_422(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "", "password": "x"},
    )
    assert resp.status_code == 422
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_error_format_is_uniform(client, auth_headers):
    resp = client.get("/api/v1/users/99999", headers=auth_headers("admin"))
    assert resp.status_code == 404
    body = resp.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "USER_NOT_FOUND"
    assert "message" in body["error"]


def test_unknown_route_returns_json_404(client):
    resp = client.get("/api/v1/route-inconnue")
    assert resp.status_code == 404
    assert resp.get_json()["success"] is False
