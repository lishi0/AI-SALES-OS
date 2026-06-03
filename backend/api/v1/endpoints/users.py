from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from repositories import UserRepository
from schemas.common import ResponseModel
from schemas.user import UserCreate, UserRead
from services import UserService


router = APIRouter(prefix="/users", tags=["users"])


@router.get("/{user_id}", response_model=ResponseModel[UserRead])
async def get_user(user_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> ResponseModel[UserRead]:
    service = UserService(UserRepository(db))
    user = await service.get_user(user_id)
    return ResponseModel.ok(UserRead.model_validate(user))


@router.post("", response_model=ResponseModel[UserRead])
async def create_user(payload: UserCreate, db: AsyncSession = Depends(get_db)) -> ResponseModel[UserRead]:
    service = UserService(UserRepository(db))
    user = await service.create_user(email=str(payload.email), full_name=payload.full_name)
    return ResponseModel.ok(UserRead.model_validate(user))

