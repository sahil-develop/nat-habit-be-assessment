from tests.conftest import signup_and_login


async def _setup_project(client):
    token = await signup_and_login(client, "alice@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = (await client.post("/projects", json={"name": "Project"}, headers=headers)).json()
    return headers, project["id"]


async def test_create_task(client):
    headers, project_id = await _setup_project(client)
    response = await client.post(f"/projects/{project_id}/tasks", json={"title": "Task 1"}, headers=headers)
    assert response.status_code == 201
    assert response.json()["status"] == "todo"


async def test_update_task(client):
    headers, project_id = await _setup_project(client)
    task = (await client.post(f"/projects/{project_id}/tasks", json={"title": "Task 1"}, headers=headers)).json()

    response = await client.patch(f"/tasks/{task['id']}", json={"title": "Renamed"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Renamed"


async def test_delete_task(client):
    headers, project_id = await _setup_project(client)
    task = (await client.post(f"/projects/{project_id}/tasks", json={"title": "Task 1"}, headers=headers)).json()

    response = await client.delete(f"/tasks/{task['id']}", headers=headers)
    assert response.status_code == 204

    response = await client.get(f"/tasks/{task['id']}", headers=headers)
    assert response.status_code == 404


async def test_change_task_status(client):
    headers, project_id = await _setup_project(client)
    task = (await client.post(f"/projects/{project_id}/tasks", json={"title": "Task 1"}, headers=headers)).json()

    response = await client.patch(f"/tasks/{task['id']}", json={"status": "in_progress"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


async def test_reassign_task(client):
    headers, project_id = await _setup_project(client)
    task = (await client.post(f"/projects/{project_id}/tasks", json={"title": "Task 1"}, headers=headers)).json()

    bob = (await client.post("/auth/signup", json={"email": "bob@example.com", "password": "password123"})).json()
    response = await client.patch(f"/tasks/{task['id']}", json={"assignee_id": bob["id"]}, headers=headers)
    assert response.status_code == 200
    assert response.json()["assignee_id"] == bob["id"]


async def test_assignee_must_exist(client):
    headers, project_id = await _setup_project(client)
    task = (await client.post(f"/projects/{project_id}/tasks", json={"title": "Task 1"}, headers=headers)).json()

    response = await client.patch(f"/tasks/{task['id']}", json={"assignee_id": 999999}, headers=headers)
    assert response.status_code == 400
