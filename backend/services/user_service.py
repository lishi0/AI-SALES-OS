from __future__ import annotations

import uuid

from core.exceptions import BadRequestError, NotFoundError
from core.security import hash_password
from repositories import UserRepository
from schemas.common import BatchItemResult, BatchOperationResponse
from schemas.user import UserCreate, UserUpdate


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self._repo = repo

    async def list_users(self):
        return await self._repo.list_all()

    async def get_user(self, user_id: uuid.UUID):
        user = await self._repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("user not found")
        return user

    async def create_user(self, payload: UserCreate):
        await self._ensure_unique_username(payload.username)
        await self._ensure_unique_email(str(payload.email))
        return await self._repo.create(
            username=payload.username,
            email=str(payload.email),
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role=payload.role,
            is_active=payload.is_active,
        )

    async def update_user(self, user_id: uuid.UUID, payload: UserUpdate):
        user = await self.get_user(user_id)
        update_data = payload.model_dump(exclude_unset=True)
        if not update_data:
            raise BadRequestError("no fields to update")

        if "email" in update_data and update_data["email"] is not None:
            email = str(update_data["email"])
            await self._ensure_unique_email(email, exclude_user_id=user.id)
            user.email = email
        if "full_name" in update_data and update_data["full_name"] is not None:
            user.full_name = str(update_data["full_name"])
        if "password" in update_data and update_data["password"]:
            user.password_hash = hash_password(str(update_data["password"]))
        if "role" in update_data and update_data["role"] is not None:
            user.role = str(update_data["role"])
        if "is_active" in update_data and update_data["is_active"] is not None:
            user.is_active = bool(update_data["is_active"])

        return await self._repo.save(user)

    async def delete_user(self, user_id: uuid.UUID, *, current_user_id: uuid.UUID) -> None:
        user = await self.get_user(user_id)

        if user.id == current_user_id:
            raise BadRequestError("cannot delete current logged-in admin")

        if user.role == "admin":
            admin_count = await self._repo.count_admins()
            if admin_count <= 1:
                raise BadRequestError("cannot delete the last admin")

        await self._repo.delete(user)

    async def batch_delete_users(
        self,
        user_ids: list[uuid.UUID],
        *,
        current_user_id: uuid.UUID,
    ) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for user_id in user_ids:
            try:
                await self.delete_user(user_id, current_user_id=current_user_id)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(user_id), success=False, message=str(exc)))
            else:
                items.append(BatchItemResult(item_id=str(user_id), success=True, message="user deleted"))
        return BatchOperationResponse.from_results(items)

    async def batch_set_active(self, user_ids: list[uuid.UUID], *, is_active: bool) -> BatchOperationResponse:
        items: list[BatchItemResult] = []
        for user_id in user_ids:
            try:
                user = await self.get_user(user_id)
                user.is_active = is_active
                await self._repo.save(user)
            except Exception as exc:  # noqa: BLE001
                items.append(BatchItemResult(item_id=str(user_id), success=False, message=str(exc)))
            else:
                items.append(
                    BatchItemResult(
                        item_id=str(user_id),
                        success=True,
                        message="user activated" if is_active else "user deactivated",
                    )
                )
        return BatchOperationResponse.from_results(items)

    async def _ensure_unique_email(self, email: str, exclude_user_id: uuid.UUID | None = None) -> None:
        existing = await self._repo.get_by_email(email)
        if existing and existing.id != exclude_user_id:
            raise BadRequestError("email already exists")

    async def _ensure_unique_username(self, username: str, exclude_user_id: uuid.UUID | None = None) -> None:
        existing = await self._repo.get_by_username(username)
        if existing and existing.id != exclude_user_id:
            raise BadRequestError("username already exists")
