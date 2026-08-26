def test_forgot_password_does_not_leak_token(client):
    r = client.post("/api/v1/auth/forgot-password", json={"email": "admin@example.com"})
    assert r.status_code == 200
    body = r.get_json()
    assert "reset_token" not in body
    assert "message" in body
