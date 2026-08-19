from datetime import datetime, timedelta, timezone

from app.workers.tasks import check_overdue_tasks
from tests.conftest import signup_and_login


async def test_reassignment_queues_a_background_job(client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        "app.tasks.router.create_reassignment_notification.delay",
        lambda task_id, assignee_id: calls.append((task_id, assignee_id)),
    )

    token = await signup_and_login(client, "alice@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = (await client.post("/projects", json={"name": "Project"}, headers=headers)).json()
    task = (await client.post(f"/projects/{project['id']}/tasks", json={"title": "Task"}, headers=headers)).json()

    bob = (await client.post("/auth/signup", json={"email": "bob@example.com", "password": "password123"})).json()
    await client.patch(f"/tasks/{task['id']}", json={"assignee_id": bob["id"]}, headers=headers)

    assert calls == [(task["id"], bob["id"])]


async def test_overdue_task_generates_one_notification_without_duplicates(client):
    token = await signup_and_login(client, "alice@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = (await client.post("/projects", json={"name": "Project"}, headers=headers)).json()
    bob = (await client.post("/auth/signup", json={"email": "bob@example.com", "password": "password123"})).json()

    past_due = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    task = (
        await client.post(
            f"/projects/{project['id']}/tasks",
            json={"title": "Overdue task", "assignee_id": bob["id"], "due_date": past_due},
            headers=headers,
        )
    ).json()

    created = check_overdue_tasks.apply().get()
    assert created == 1

    bob_login = await client.post("/auth/login", json={"email": "bob@example.com", "password": "password123"})
    headers_bob = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}
    notifications = (await client.get("/notifications", headers=headers_bob)).json()
    assert len(notifications) == 1
    assert notifications[0]["type"] == "task_overdue"
    assert notifications[0]["task_id"] == task["id"]

    # running it again must not create a duplicate
    created_again = check_overdue_tasks.apply().get()
    assert created_again == 0
