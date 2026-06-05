from __future__ import annotations

from datetime import UTC, datetime, timedelta

from core.config import settings
from core.exceptions import UnauthorizedError
from core.security import generate_session_token, hash_password, hash_token, verify_password
from repositories import UserRepository, UserSessionRepository
from schemas.auth import LoginResponse
from schemas.user import UserRead


class AuthService:
    def __init__(self, user_repo: UserRepository, session_repo: UserSessionRepository) -> None:
        self._user_repo = user_repo
        self._session_repo = session_repo

    async def _ensure_admin_account(self, *, username: str, password: str, email: str, full_name: str) -> None:
        if not username or not password or not email:
            return

        password_hash = hash_password(password)
        user = await self._user_repo.get_by_username(username)

        if user is not None:
            user.email = email
            user.full_name = full_name
            user.password_hash = password_hash
            user.role = "admin"
            user.is_active = True
            await self._user_repo.save(user)
            return

        email_owner = await self._user_repo.get_by_email(email)
        if email_owner is not None:
            email_owner.username = username
            email_owner.full_name = full_name
            email_owner.password_hash = password_hash
            email_owner.role = "admin"
            email_owner.is_active = True
            await self._user_repo.save(email_owner)
            return

        await self._user_repo.create(
            username=username,
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            role="admin",
            is_active=True,
        )

    async def ensure_seed_admins(self) -> None:
        for account in settings.get_admin_accounts():
            await self._ensure_admin_account(
                username=account["username"],
                password=account["password"],
                email=account["email"],
                full_name=account["full_name"],
            )

    async def login(self, *, username: str, password: str) -> LoginResponse:
        await self._session_repo.delete_expired()

        user = await self._user_repo.get_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("invalid username or password")
        if not user.is_active:
            raise UnauthorizedError("user is inactive")

        token = generate_session_token()
        expires_at = datetime.now(UTC) + timedelta(hours=settings.auth_session_ttl_hours)
        await self._session_repo.create(user_id=user.id, token_hash=hash_token(token), expires_at=expires_at)

        user.last_login_at = datetime.now(UTC)
        user = await self._user_repo.save(user)

        return LoginResponse(
            access_token=token,
            expires_in=int((expires_at - datetime.now(UTC)).total_seconds()),
            user=UserRead.model_validate(user),
        )

    async def get_user_by_token(self, token: str):
        await self._session_repo.delete_expired()

        if not token.strip():
            raise UnauthorizedError("missing access token")

        user_session = await self._session_repo.get_by_token_hash(hash_token(token))
        if user_session is None:
            raise UnauthorizedError("invalid access token")
        if user_session.expires_at <= datetime.now(UTC):
            await self._session_repo.delete(user_session)
            raise UnauthorizedError("access token expired")

        user = await self._user_repo.get_by_id(user_session.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("user is unavailable")
        return user
