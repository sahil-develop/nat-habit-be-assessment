from tests.conftest import signup_and_login


async def _setup_tasks(client):
    token = await signup_and_login(client, "alice@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = (await client.post("/projects", json={"name": "Project"}, headers=headers)).json()
    bob = (await client.post("/auth/signup", json={"email": "bob@example.com", "password": "password123"})).json()

    async def create(title, status, assignee_id=None, due_date=None):
        payload = {"title": title, "status": status}
        if assignee_id is not None:
            payload["assignee_id"] = assignee_id
        if due_date is not None:
            payload["due_date"] = due_date
        await client.post(f"/projects/{project['id']}/tasks", json=payload, headers=headers)

    await create("Todo task", "todo", assignee_id=bob["id"], due_date="2026-08-10T00:00:00Z")
    await create("In progress task", "in_progress", due_date="2026-08-20T00:00:00Z")
    await create("Done task", "done")

    return headers


async def test_filter_by_status(client):
    headers = await _setup_tasks(client)
    response = await client.get("/tasks?status=todo", headers=headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Todo task"


async def test_filter_by_assignee(client):
    headers = await _setup_tasks(client)
    tasks = (await client.get("/tasks", headers=headers)).json()["items"]
    bob_id = next(t["assignee_id"] for t in tasks if t["assignee_id"] is not None)

    response = await client.get(f"/tasks?assignee={bob_id}", headers=headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Todo task"


async def test_filter_by_due_date_range(client):
    headers = await _setup_tasks(client)
    response = await client.get("/tasks?due_from=2026-08-15T00:00:00Z&due_to=2026-08-31T00:00:00Z", headers=headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "In progress task"


async def test_pagination(client):
    headers = await _setup_tasks(client)
    response = await client.get("/tasks?page=1&limit=2", headers=headers)
    body = response.json()
    assert body["total"] == 3
    assert body["page"] == 1
    assert body["limit"] == 2
    assert len(body["items"]) == 2

    response = await client.get("/tasks?page=2&limit=2", headers=headers)
    body = response.json()
    assert len(body["items"]) == 1
