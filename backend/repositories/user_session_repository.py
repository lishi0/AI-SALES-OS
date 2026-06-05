from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import UserSession


class UserSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_token_hash(self, token_hash: str) -> UserSession | None:
        result = await self._session.execute(select(UserSession).where(UserSession.token_hash == token_hash))
        return result.scalar_one_or_none()

    async def create(self, *, user_id: uuid.UUID, token_hash: str, expires_at: datetime) -> UserSession:
        user_session = UserSession(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self._session.add(user_session)
        await self._session.commit()
        await self._session.refresh(user_session)
        return user_session

    async def delete(self, user_session: UserSession) -> None:
        await self._session.delete(user_session)
        await self._session.commit()

    async def delete_expired(self) -> None:
        await self._session.execute(delete(UserSession).where(UserSession.expires_at < datetime.now(UTC)))
        await self._session.commit()
