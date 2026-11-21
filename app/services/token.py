from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe

from app.config.settings import Settings


@dataclass(frozen=True)
class TokenPair:
    access: str
    refresh: str
    refresh_expires_at: datetime


class TokenService:
    def __init__(self, settings: Settings) -> None:
        secret = settings.AUTH_JWT_SECRET
        if secret is None or len(secret.get_secret_value()) < 32:
            raise ValueError("AUTH_JWT_SECRET must contain at least 32 bytes")
        self.key = secret.get_secret_value()
        self.issuer = settings.AUTH_JWT_ISSUER
        self.audience = settings.AUTH_JWT_AUDIENCE
        self.access_ttl = timedelta(seconds=settings.AUTH_ACCESS_TTL_SECONDS)

    def issue(self, user_id: int, session_id: int, expires_at: datetime) -> TokenPair:
        import jwt

        now = datetime.now(UTC)
        access = jwt.encode(
            {
                "sub": str(user_id),
                "sid": str(session_id),
                "iat": now,
                "exp": now + self.access_ttl,
                "iss": self.issuer,
                "aud": self.audience,
            },
            self.key,
            algorithm="HS256",
        )
        return TokenPair(access, token_urlsafe(32), expires_at)

    def user_id(self, token: str) -> int | None:
        import jwt

        try:
            claims = jwt.decode(
                token,
                self.key,
                algorithms=["HS256"],
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["sub", "sid", "iat", "exp", "iss", "aud"]},
            )
            subject = claims["sub"]
            session_id = claims["sid"]
            if not isinstance(subject, str) or not isinstance(session_id, str):
                return None
            if not all(
                value.isascii() and value.isdecimal() for value in (subject, session_id)
            ):
                return None
            user_id = int(subject)
            if 0 < user_id <= 2_147_483_647 and int(session_id) > 0:
                return user_id
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
            return None
        return None

    @staticmethod
    def hash_refresh(token: str) -> str:
        return sha256(token.encode()).hexdigest()
