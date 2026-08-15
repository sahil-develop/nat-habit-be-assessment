from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Project, Task, TaskStatus, User


async def get_owned_task(db: AsyncSession, task_id: int, owner_id: int) -> Task:
    # join on Project so a task can't be reached by guessing /tasks/{id}
    result = await db.execute(select(Task).join(Project).where(Task.id == task_id, Project.owner_id == owner_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


async def validate_assignee(db: AsyncSession, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    user = await db.get(User, assignee_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assignee does not exist")


async def list_tasks_for_project(db: AsyncSession, project_id: int) -> list[Task]:
    result = await db.execute(select(Task).where(Task.project_id == project_id).order_by(Task.id))
    return list(result.scalars().all())


async def create_task(
    db: AsyncSession,
    project_id: int,
    title: str,
    description: str | None,
    status_: str,
    assignee_id: int | None,
    due_date,
) -> Task:
    await validate_assignee(db, assignee_id)
    task = Task(
        project_id=project_id,
        title=title,
        description=description,
        status=status_,
        assignee_id=assignee_id,
        due_date=due_date,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def update_task(db: AsyncSession, task: Task, updates: dict) -> tuple[Task, bool]:
    if "assignee_id" in updates:
        await validate_assignee(db, updates["assignee_id"])

    assignee_changed = "assignee_id" in updates and updates["assignee_id"] != task.assignee_id

    for field, value in updates.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task)
    return task, assignee_changed


async def delete_task(db: AsyncSession, task: Task) -> None:
    await db.delete(task)
    await db.commit()


async def list_tasks(
    db: AsyncSession,
    owner_id: int,
    status_: TaskStatus | None,
    assignee_id: int | None,
    due_from: datetime | None,
    due_to: datetime | None,
    page: int,
    limit: int,
) -> tuple[list[Task], int]:
    conditions = [Project.owner_id == owner_id]
    if status_ is not None:
        conditions.append(Task.status == status_)
    if assignee_id is not None:
        conditions.append(Task.assignee_id == assignee_id)
    if due_from is not None:
        conditions.append(Task.due_date >= due_from)
    if due_to is not None:
        conditions.append(Task.due_date <= due_to)

    base_query = select(Task).join(Project).where(*conditions)

    count_result = await db.execute(select(func.count()).select_from(base_query.subquery()))
    total = count_result.scalar_one()

    items_result = await db.execute(
        base_query.order_by(Task.id).offset((page - 1) * limit).limit(limit)
    )
    items = list(items_result.scalars().all())

    return items, total
