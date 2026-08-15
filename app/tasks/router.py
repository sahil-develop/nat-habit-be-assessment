from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.cache import get_cached_task_list, invalidate_task_list_cache, set_cached_task_list
from app.db.database import get_db
from app.db.models import TaskStatus, User
from app.projects.service import get_owned_project
from app.tasks.schemas import TaskCreate, TaskListResponse, TaskRead, TaskUpdate
from app.tasks.service import (
    create_task,
    delete_task,
    get_owned_task,
    list_tasks,
    list_tasks_for_project,
    update_task,
)
from app.workers.tasks import create_reassignment_notification

router = APIRouter(tags=["Tasks"])


@router.get("/tasks", response_model=TaskListResponse)
async def list_all(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    assignee: int | None = Query(default=None),
    due_from: datetime | None = Query(default=None),
    due_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskListResponse:
    filters = {
        "status": status_filter,
        "assignee": assignee,
        "due_from": due_from,
        "due_to": due_to,
        "page": page,
        "limit": limit,
    }

    cached = await get_cached_task_list(current_user.id, filters)
    if cached is not None:
        return TaskListResponse.model_validate_json(cached)

    items, total = await list_tasks(db, current_user.id, status_filter, assignee, due_from, due_to, page, limit)
    response = TaskListResponse(items=items, page=page, limit=limit, total=total)

    await set_cached_task_list(current_user.id, filters, response.model_dump_json())
    return response


@router.post("/projects/{project_id}/tasks", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create(
    project_id: int,
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskRead:
    await get_owned_project(db, project_id, current_user.id)
    task = await create_task(
        db, project_id, payload.title, payload.description, payload.status, payload.assignee_id, payload.due_date
    )
    await invalidate_task_list_cache(current_user.id)
    return task


@router.get("/projects/{project_id}/tasks", response_model=list[TaskRead])
async def list_for_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TaskRead]:
    await get_owned_project(db, project_id, current_user.id)
    return await list_tasks_for_project(db, project_id)


@router.get("/tasks/{task_id}", response_model=TaskRead)
async def get_one(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskRead:
    return await get_owned_task(db, task_id, current_user.id)


@router.patch("/tasks/{task_id}", response_model=TaskRead)
async def update(
    task_id: int,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskRead:
    task = await get_owned_task(db, task_id, current_user.id)
    updates = payload.model_dump(exclude_unset=True)
    updated_task, assignee_changed = await update_task(db, task, updates)
    await invalidate_task_list_cache(current_user.id)

    if assignee_changed and updated_task.assignee_id is not None:
        create_reassignment_notification.delay(updated_task.id, updated_task.assignee_id)

    return updated_task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    task = await get_owned_task(db, task_id, current_user.id)
    await delete_task(db, task)
    await invalidate_task_list_cache(current_user.id)
