from tests.conftest import signup_and_login


async def _setup_alice_project_and_task(client):
    token_alice = await signup_and_login(client, "alice@example.com")
    headers_alice = {"Authorization": f"Bearer {token_alice}"}

    project = (await client.post("/projects", json={"name": "Alice's Project"}, headers=headers_alice)).json()
    task = (
        await client.post(f"/projects/{project['id']}/tasks", json={"title": "Alice's Task"}, headers=headers_alice)
    ).json()

    token_bob = await signup_and_login(client, "bob@example.com")
    headers_bob = {"Authorization": f"Bearer {token_bob}"}

    return project, task, headers_alice, headers_bob


async def test_user_cannot_view_another_users_project(client):
    project, _task, _headers_alice, headers_bob = await _setup_alice_project_and_task(client)
    response = await client.get(f"/projects/{project['id']}", headers=headers_bob)
    assert response.status_code == 404


async def test_user_cannot_modify_another_users_project(client):
    project, _task, _headers_alice, headers_bob = await _setup_alice_project_and_task(client)
    response = await client.patch(f"/projects/{project['id']}", json={"name": "Hijacked"}, headers=headers_bob)
    assert response.status_code == 404


async def test_user_cannot_delete_another_users_project(client):
    project, _task, _headers_alice, headers_bob = await _setup_alice_project_and_task(client)
    response = await client.delete(f"/projects/{project['id']}", headers=headers_bob)
    assert response.status_code == 404


async def test_user_cannot_access_another_users_task_directly(client):
    _project, task, _headers_alice, headers_bob = await _setup_alice_project_and_task(client)
    response = await client.get(f"/tasks/{task['id']}", headers=headers_bob)
    assert response.status_code == 404


async def test_user_cannot_see_another_users_notifications(client):
    _project, task, headers_alice, headers_bob = await _setup_alice_project_and_task(client)

    # reassign the task to a third user - bob's notification feed must stay empty
    signup_resp = await client.post("/auth/signup", json={"email": "carol@example.com", "password": "password123"})
    carol_id = signup_resp.json()["id"]
    await client.patch(f"/tasks/{task['id']}", json={"assignee_id": carol_id}, headers=headers_alice)

    response = await client.get("/notifications", headers=headers_bob)
    assert response.status_code == 200
    assert response.json() == []
