def test_registration_login_and_logout(client):
    response = client.post("/register", data={
        "name": "Kiran Rao",
        "email": "kiran@example.com",
        "password": "a-very-safe-password",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome to EventHub" in response.data
    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200
    response = client.post("/login", data={
        "email": "kiran@example.com",
        "password": "a-very-safe-password",
    })
    assert response.status_code == 302


def test_short_password_is_rejected(client):
    response = client.post("/register", data={
        "name": "Kiran",
        "email": "kiran@example.com",
        "password": "short",
    }, follow_redirects=True)
    assert b"at least 10 characters" in response.data


def test_reset_request_does_not_disclose_account(client, records, app):
    for email in ("asha@example.com", "unknown@example.com"):
        response = client.post("/forgot-password", data={"email": email}, follow_redirects=True)
        assert b"If an account matches that email" in response.data
    assert app.config["TEST_RESET_TOKEN"]
    token = app.config["TEST_RESET_TOKEN"]
    response = client.post(f"/reset-password/{token}", data={"password": "another-safe-password"})
    assert response.status_code == 302
