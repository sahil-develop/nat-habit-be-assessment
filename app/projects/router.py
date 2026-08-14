from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db.database import get_db
from app.db.models import User
from app.projects.schemas import ProjectCreate, ProjectRead, ProjectUpdate
from app.projects.service import (
    create_project,
    delete_project,
    get_owned_project,
    list_projects,
    update_project,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    return await create_project(db, current_user.id, payload.name, payload.description)


@router.get("", response_model=list[ProjectRead])
async def list_all(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectRead]:
    return await list_projects(db, current_user.id)


@router.get("/{project_id}", response_model=ProjectRead)
async def get_one(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    return await get_owned_project(db, project_id, current_user.id)


@router.patch("/{project_id}", response_model=ProjectRead)
async def update(
    project_id: int,
    payload: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    project = await get_owned_project(db, project_id, current_user.id)
    return await update_project(db, project, payload.name, payload.description)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    project = await get_owned_project(db, project_id, current_user.id)
    await delete_project(db, project)
