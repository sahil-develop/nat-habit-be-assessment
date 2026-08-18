from tests.conftest import signup_and_login


async def test_signup_creates_user_without_leaking_password(client):
    response = await client.post("/auth/signup", json={"email": "a@example.com", "password": "password123"})
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "a@example.com"
    assert "password" not in body
    assert "hashed_password" not in body


async def test_login_succeeds_with_correct_credentials(client):
    await client.post("/auth/signup", json={"email": "a@example.com", "password": "password123"})
    response = await client.post("/auth/login", json={"email": "a@example.com", "password": "password123"})
    assert response.status_code == 200
    assert "access_token" in response.json()


async def test_login_fails_with_wrong_password(client):
    await client.post("/auth/signup", json={"email": "a@example.com", "password": "password123"})
    response = await client.post("/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert response.status_code == 401


async def test_protected_endpoint_rejects_unauthenticated_request(client):
    response = await client.get("/projects")
    assert response.status_code == 401


async def test_protected_endpoint_accepts_valid_token(client):
    token = await signup_and_login(client, "a@example.com")
    response = await client.get("/projects", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
