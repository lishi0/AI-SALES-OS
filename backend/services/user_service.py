from __future__ import annotations

import uuid

from repositories import UserRepository

from core.exceptions import BadRequestError, NotFoundError


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self._repo = repo

    async def get_user(self, user_id: uuid.UUID):
        user = await self._repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("user not found")
        return user

    async def create_user(self, *, email: str, full_name: str):
        existing = await self._repo.get_by_email(email)
        if existing:
            raise BadRequestError("email already exists")
        return await self._repo.create(email=email, full_name=full_name)

