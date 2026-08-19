from sqlalchemy import select

from app.core.cache import get_redis
from app.db.models import Task
from tests.conftest import signup_and_login


async def _setup_task(client):
    token = await signup_and_login(client, "alice@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    project = (await client.post("/projects", json={"name": "Project"}, headers=headers)).json()
    task = (await client.post(f"/projects/{project['id']}/tasks", json={"title": "Task"}, headers=headers)).json()
    return headers, task


async def test_cache_is_populated_after_a_miss(client):
    headers, _task = await _setup_task(client)
    await client.get("/tasks", headers=headers)

    redis = get_redis()
    keys = await redis.keys("tasks:*")
    assert any(k.startswith("tasks:") and ":keys" not in k for k in keys)


async def test_get_tasks_serves_from_cache_on_second_call(client, db_session):
    headers, task = await _setup_task(client)

    first = await client.get("/tasks", headers=headers)
    assert first.json()["items"][0]["status"] == "todo"

    # mutate the DB directly, bypassing the API/cache-invalidation path
    row = (await db_session.execute(select(Task).where(Task.id == task["id"]))).scalar_one()
    row.status = "done"
    await db_session.commit()

    second = await client.get("/tasks", headers=headers)
    assert second.json()["items"][0]["status"] == "todo"  # still cached, proves it read from Redis


async def test_status_change_through_api_does_not_return_stale_data(client):
    headers, task = await _setup_task(client)

    await client.get("/tasks?status=todo", headers=headers)  # warm the cache

    await client.patch(f"/tasks/{task['id']}", json={"status": "done"}, headers=headers)

    stale_check = await client.get("/tasks?status=todo", headers=headers)
    assert stale_check.json()["total"] == 0

    fresh_check = await client.get("/tasks?status=done", headers=headers)
    assert fresh_check.json()["total"] == 1
