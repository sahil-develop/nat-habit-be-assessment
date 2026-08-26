from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import get_redis
from app.db.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)) -> dict:
    checks = {"database": "ok", "redis": "ok"}

    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        checks["database"] = "error"

    try:
        await get_redis().ping()
    except Exception:
        checks["redis"] = "error"

    status_ = "ok" if all(v == "ok" for v in checks.values()) else "error"
    return {"status": status_, "checks": checks}
