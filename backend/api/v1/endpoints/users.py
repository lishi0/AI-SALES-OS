from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import require_admin
from core.database import get_db
from models import User
from repositories import UserRepository
from schemas.common import BatchOperationResponse, ResponseModel
from schemas.user import UserBatchActiveRequest, UserBatchDeleteRequest, UserCreate, UserRead, UserUpdate
from services import UserService


router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=ResponseModel[list[UserRead]])
async def list_users(
    _: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[list[UserRead]]:
    service = UserService(UserRepository(db))
    users = await service.list_users()
    return ResponseModel.ok([UserRead.model_validate(user) for user in users])


@router.get("/{user_id}", response_model=ResponseModel[UserRead])
async def get_user(
    user_id: uuid.UUID,
    _: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[UserRead]:
    service = UserService(UserRepository(db))
    user = await service.get_user(user_id)
    return ResponseModel.ok(UserRead.model_validate(user))


@router.post("", response_model=ResponseModel[UserRead])
async def create_user(
    payload: UserCreate,
    _: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[UserRead]:
    service = UserService(UserRepository(db))
    user = await service.create_user(payload)
    return ResponseModel.ok(UserRead.model_validate(user))


@router.put("/{user_id}", response_model=ResponseModel[UserRead])
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    _: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[UserRead]:
    service = UserService(UserRepository(db))
    user = await service.update_user(user_id, payload)
    return ResponseModel.ok(UserRead.model_validate(user))


@router.delete("/{user_id}", response_model=ResponseModel[dict[str, object]])
async def delete_user(
    user_id: uuid.UUID,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[dict[str, object]]:
    service = UserService(UserRepository(db))
    await service.delete_user(user_id, current_user_id=current_user.id)
    return ResponseModel.empty_ok("user deleted")


@router.post("/batch/delete", response_model=ResponseModel[BatchOperationResponse])
async def batch_delete_users(
    payload: UserBatchDeleteRequest,
    current_user: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[BatchOperationResponse]:
    service = UserService(UserRepository(db))
    result = await service.batch_delete_users(payload.user_ids, current_user_id=current_user.id)
    return ResponseModel.ok(result)


@router.post("/batch/set-active", response_model=ResponseModel[BatchOperationResponse])
async def batch_set_user_active(
    payload: UserBatchActiveRequest,
    _: Annotated[User, Depends(require_admin)],
    db: AsyncSession = Depends(get_db),
) -> ResponseModel[BatchOperationResponse]:
    service = UserService(UserRepository(db))
    result = await service.batch_set_active(payload.user_ids, is_active=payload.is_active)
    return ResponseModel.ok(result)
