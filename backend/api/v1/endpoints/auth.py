from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_auth_service, get_current_user
from models import User
from schemas.auth import LoginRequest, LoginResponse
from schemas.common import ResponseModel
from schemas.user import UserRead
from services import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=ResponseModel[LoginResponse])
async def login(
    payload: LoginRequest,
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> ResponseModel[LoginResponse]:
    result = await service.login(username=payload.username, password=payload.password)
    return ResponseModel.ok(result)


@router.get("/me", response_model=ResponseModel[UserRead])
async def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> ResponseModel[UserRead]:
    return ResponseModel.ok(UserRead.model_validate(current_user))
