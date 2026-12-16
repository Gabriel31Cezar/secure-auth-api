import pyotp


def test_register_strong_password_validation(client):
    weak_res = client.post(
        "/auth/register",
        json={
            "email": "weak@example.com",
            "username": "weakuser",
            "password": "123",
        },
    )
    assert weak_res.status_code == 422


def test_register_first_user_is_admin_and_second_is_user(client):
    res1 = client.post(
        "/auth/register",
        json={
            "email": "first@example.com",
            "username": "firstadmin",
            "password": "StrongPassword1!",
        },
    )
    assert res1.status_code == 201
    assert res1.json()["role"] == "admin"

    res2 = client.post(
        "/auth/register",
        json={
            "email": "second@example.com",
            "username": "regularuser",
            "password": "StrongPassword1!",
        },
    )
    assert res2.status_code == 201
    assert res2.json()["role"] == "user"


def test_login_refresh_and_logout_blacklist(client):
    client.post(
        "/auth/register",
        json={
            "email": "session@example.com",
            "username": "sessionuser",
            "password": "StrongPassword1!",
        },
    )

    login_res = client.post(
        "/auth/login",
        data={"username": "sessionuser", "password": "StrongPassword1!"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    # Renova o par de tokens usando refresh_token
    refresh_res = client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    new_tokens = refresh_res.json()
    headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}

    # Faz logout revogando o novo access_token
    logout_res = client.post(
        "/auth/logout",
        headers=headers,
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert logout_res.status_code == 200

    # Tentativa de acessar rota protegida com token revogado deve retornar 401
    me_res = client.get("/users/me", headers=headers)
    assert me_res.status_code == 401


def test_two_factor_authentication_flow(client):
    client.post(
        "/auth/register",
        json={
            "email": "2fa@example.com",
            "username": "user2fa",
            "password": "StrongPassword1!",
        },
    )
    login_res = client.post(
        "/auth/login",
        data={"username": "user2fa", "password": "StrongPassword1!"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Configura 2FA
    setup_res = client.post("/auth/2fa/setup", headers=headers)
    assert setup_res.status_code == 200
    secret = setup_res.json()["secret"]
    assert setup_res.json()["qr_code_base64"].startswith("data:image/png;base64,")

    # 2. Ativa 2FA com código TOTP válido
    totp = pyotp.TOTP(secret)
    verify_res = client.post(
        "/auth/2fa/verify",
        headers=headers,
        json={"code": totp.now()},
    )
    assert verify_res.status_code == 200

    # 3. Login sem código 2FA deve falhar (401)
    fail_login = client.post(
        "/auth/login",
        data={"username": "user2fa", "password": "StrongPassword1!"},
    )
    assert fail_login.status_code == 401

    # 4. Login com header X-2FA-Code deve funcionar (200)
    ok_login = client.post(
        "/auth/login",
        data={"username": "user2fa", "password": "StrongPassword1!"},
        headers={"X-2FA-Code": totp.now()},
    )
    assert ok_login.status_code == 200


def test_rbac_audit_logs_forbidden_for_regular_user(client):
    # Primeiro usuário -> admin
    client.post(
        "/auth/register",
        json={
            "email": "admin@example.com",
            "username": "adminboss",
            "password": "StrongPassword1!",
        },
    )
    # Segundo usuário -> user comum
    client.post(
        "/auth/register",
        json={
            "email": "user@example.com",
            "username": "commonuser",
            "password": "StrongPassword1!",
        },
    )

    user_login = client.post(
        "/auth/login",
        data={"username": "commonuser", "password": "StrongPassword1!"},
    )
    user_headers = {"Authorization": f"Bearer {user_login.json()['access_token']}"}

    # Usuário comum bloqueado (403)
    forbidden_res = client.get("/users/audit-logs", headers=user_headers)
    assert forbidden_res.status_code == 403

    # Admin permitido (200)
    admin_login = client.post(
        "/auth/login",
        data={"username": "adminboss", "password": "StrongPassword1!"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    logs_res = client.get("/users/audit-logs", headers=admin_headers)
    assert logs_res.status_code == 200
    assert len(logs_res.json()) >= 1


def test_rate_limiting_on_register(client):
    for i in range(5):
        res = client.post(
            "/auth/register",
            json={
                "email": f"rate{i}@example.com",
                "username": f"rateuser{i}",
                "password": "StrongPassword1!",
            },
        )
        assert res.status_code == 201

    blocked = client.post(
        "/auth/register",
        json={
            "email": "rate6@example.com",
            "username": "rateuser6",
            "password": "StrongPassword1!",
        },
    )
    assert blocked.status_code == 429