from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, WebSocket, WebSocketException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import settings
from app.database import SessionFactory
from app.repos.session import RefreshTokenRepo, SessionRepo
from app.repos.user import EmailVerificationCodeRepo, PasswordResetCodeRepo, UserRepo
from app.services.auth import AuthService
from app.services.email import EmailService, LoggingEmailService
from app.services.token import TokenService
from app.services.user import UserService

def check_origin(request: Request) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if not settings.AUTH_ORIGIN or request.headers.getlist("origin") != [
        settings.AUTH_ORIGIN
    ]:
        raise HTTPException(403, "Invalid origin")


async def get_auth_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session


Database = Annotated[AsyncSession, Depends(get_auth_session)]
AccessCookie = Annotated[str | None, Cookie(alias=settings.AUTH_ACCESS_COOKIE)]
RefreshCookie = Annotated[str | None, Cookie(alias=settings.AUTH_REFRESH_COOKIE)]


def get_token_service() -> TokenService:
    try:
        return TokenService(settings)
    except ValueError:
        raise HTTPException(503, "Authentication unavailable") from None


Tokens = Annotated[TokenService, Depends(get_token_service)]


def get_auth_service(session: Database, tokens: Tokens) -> AuthService:
    return AuthService(
        UserRepo(session), SessionRepo(session), RefreshTokenRepo(session), tokens
    )


def get_email_service() -> EmailService:
    return LoggingEmailService(settings)


def get_user_service(
    session: Database,
    email_service: Annotated[EmailService, Depends(get_email_service)],
) -> UserService:
    try:
        return UserService(
            UserRepo(session),
            EmailVerificationCodeRepo(session),
            PasswordResetCodeRepo(session),
            email_service,
            settings,
            SessionRepo(session),
            RefreshTokenRepo(session),
        )
    except ValueError:
        raise HTTPException(503, "Account service unavailable") from None


def get_current_user_id(tokens: Tokens, access_token: AccessCookie = None) -> int:
    user_id = tokens.user_id(access_token) if access_token else None
    if user_id is None:
        raise HTTPException(401, "Invalid access token")
    return user_id


@dataclass(frozen=True)
class WebSocketIdentity:
    tokens: TokenService
    access_token: str = field(repr=False)
    user_id: int

    def is_valid(self) -> bool:
        return self.tokens.user_id(self.access_token) == self.user_id


async def get_websocket_identity(
    websocket: WebSocket, access_token: AccessCookie = None
) -> WebSocketIdentity:
    origins = websocket.headers.getlist("origin")
    if origins and origins != [settings.AUTH_ORIGIN]:
        raise WebSocketException(code=1008, reason="Invalid origin")

    try:
        tokens = get_token_service()
    except HTTPException as exc:
        raise WebSocketException(code=1011, reason=exc.detail) from exc

    try:
        user_id = get_current_user_id(tokens, access_token)
    except HTTPException as exc:
        raise WebSocketException(code=1008, reason=exc.detail) from exc

    assert access_token is not None
    return WebSocketIdentity(tokens, access_token, user_id)


Auth = Annotated[AuthService, Depends(get_auth_service)]
Users = Annotated[UserService, Depends(get_user_service)]
CurrentUserId = Annotated[int, Depends(get_current_user_id)]
CurrentWebSocketIdentity = Annotated[WebSocketIdentity, Depends(get_websocket_identity)]
