from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Project


async def get_owned_project(db: AsyncSession, project_id: int, owner_id: int) -> Project:
    # 404 instead of 403 here - don't confirm a project exists to a non-owner
    result = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == owner_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


async def list_projects(db: AsyncSession, owner_id: int) -> list[Project]:
    result = await db.execute(select(Project).where(Project.owner_id == owner_id).order_by(Project.id))
    return list(result.scalars().all())


async def create_project(db: AsyncSession, owner_id: int, name: str, description: str | None) -> Project:
    project = Project(name=name, description=description, owner_id=owner_id)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def update_project(
    db: AsyncSession, project: Project, name: str | None, description: str | None
) -> Project:
    if name is not None:
        project.name = name
    if description is not None:
        project.description = description
    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project: Project) -> None:
    await db.delete(project)
    await db.commit()
