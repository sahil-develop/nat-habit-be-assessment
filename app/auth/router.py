from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.schemas import Token, UserCreate, UserLogin, UserRead
from app.auth.service import authenticate_user, create_user
from app.db.database import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def signup(payload: UserCreate, db: AsyncSession = Depends(get_db)) -> UserRead:
    user = await create_user(db, payload.email, payload.password)
    return user


@router.post("/login", response_model=Token)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)) -> Token:
    access_token = await authenticate_user(db, payload.email, payload.password)
    return Token(access_token=access_token)
