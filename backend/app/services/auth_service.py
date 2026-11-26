"""
Authentication and security service.
Handles PBKDF2-HMAC-SHA256 password hashing, JWT issuance/verification,
Google OAuth2 ID token verification, and single-use password reset tokens.
"""

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import text

from app.config import settings
from app.database.connection import async_session_factory
from app.schemas.auth import UserPublic

logger = logging.getLogger("copilot.auth")

PBKDF2_ITERATIONS = 600_000


class AuthException(Exception):
    def __init__(self, message: str, error_code: str = "AUTH_ERROR", status_code: int = 401):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    """Hashes a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${derived}"


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    """Verifies a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    if not stored_hash:
        return False
    try:
        algo, iter_str, salt, expected = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iter_str),
        ).hex()
        return hmac.compare_digest(derived, expected)
    except (ValueError, TypeError):
        return False


def create_access_token(user: UserPublic) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.user_id),
        "email": user.email,
        "name": user.full_name,
        "provider": user.auth_provider,
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> UserPublic:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return UserPublic(
            user_id=int(payload["sub"]),
            email=payload["email"],
            full_name=payload["name"],
            auth_provider=payload.get("provider", "local"),
        )
    except jwt.ExpiredSignatureError:
        raise AuthException("Session expired. Please sign in again.", "TOKEN_EXPIRED", 401)
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise AuthException("Invalid authentication token.", "INVALID_TOKEN", 401)


class AuthService:
    async def signup(self, full_name: str, email: str, password: str) -> tuple[str, UserPublic]:
        norm_email = _normalize_email(email)
        if "@" not in norm_email or "." not in norm_email.split("@")[-1]:
            raise AuthException("Please provide a valid email address.", "INVALID_EMAIL", 400)

        pw_hash = hash_password(password)
        async with async_session_factory() as session:
            existing = await session.execute(
                text("SELECT user_id FROM users WHERE email = :email"),
                {"email": norm_email},
            )
            if existing.scalar_one_or_none() is not None:
                raise AuthException("An account with this email already exists.", "EMAIL_EXISTS", 409)

            res = await session.execute(
                text("""
                    INSERT INTO users (email, full_name, password_hash, auth_provider)
                    VALUES (:email, :full_name, :password_hash, 'local')
                    RETURNING user_id, email, full_name, auth_provider
                """),
                {"email": norm_email, "full_name": full_name.strip(), "password_hash": pw_hash},
            )
            row = res.fetchone()
            await session.commit()

        user = UserPublic(
            user_id=row[0], email=row[1], full_name=row[2], auth_provider=row[3]
        )
        return create_access_token(user), user

    async def login(self, email: str, password: str) -> tuple[str, UserPublic]:
        norm_email = _normalize_email(email)
        async with async_session_factory() as session:
            res = await session.execute(
                text("""
                    SELECT user_id, email, full_name, password_hash, auth_provider, is_active
                    FROM users WHERE email = :email
                """),
                {"email": norm_email},
            )
            row = res.fetchone()

        if not row or not verify_password(password, row[3]):
            raise AuthException("Invalid email or password.", "INVALID_CREDENTIALS", 401)
        if not row[5]:
            raise AuthException("This account is disabled.", "ACCOUNT_DISABLED", 403)

        user = UserPublic(
            user_id=row[0], email=row[1], full_name=row[2], auth_provider=row[4]
        )
        return create_access_token(user), user

    async def google_login(self, raw_id_token: str) -> tuple[str, UserPublic]:
        if not settings.GOOGLE_CLIENT_ID:
            raise AuthException(
                "Google authentication is not configured on the server (GOOGLE_CLIENT_ID missing).",
                "GOOGLE_AUTH_UNCONFIGURED",
                503,
            )
        try:
            idinfo = google_id_token.verify_oauth2_token(
                raw_id_token,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID,
            )
        except Exception:
            raise AuthException("Invalid or expired Google ID token.", "INVALID_GOOGLE_TOKEN", 401)

        if not idinfo.get("email_verified"):
            raise AuthException("Google account email is not verified.", "EMAIL_NOT_VERIFIED", 401)

        norm_email = _normalize_email(idinfo["email"])
        full_name = idinfo.get("name") or norm_email.split("@")[0]
        google_sub = idinfo["sub"]

        async with async_session_factory() as session:
            res = await session.execute(
                text("""
                    SELECT user_id, email, full_name, auth_provider, is_active
                    FROM users WHERE email = :email OR google_sub = :sub
                """),
                {"email": norm_email, "sub": google_sub},
            )
            row = res.fetchone()
            if row:
                if not row[4]:
                    raise AuthException("This account is disabled.", "ACCOUNT_DISABLED", 403)
                user = UserPublic(
                    user_id=row[0], email=row[1], full_name=row[2], auth_provider=row[3]
                )
            else:
                ins = await session.execute(
                    text("""
                        INSERT INTO users (email, full_name, auth_provider, google_sub)
                        VALUES (:email, :full_name, 'google', :sub)
                        RETURNING user_id, email, full_name, auth_provider
                    """),
                    {"email": norm_email, "full_name": full_name, "sub": google_sub},
                )
                new_row = ins.fetchone()
                await session.commit()
                user = UserPublic(
                    user_id=new_row[0],
                    email=new_row[1],
                    full_name=new_row[2],
                    auth_provider=new_row[3],
                )

        return create_access_token(user), user

    async def request_password_reset(self, email: str) -> Optional[str]:
        """
        Generates a single-use, 15-minute reset token stored as a SHA-256 hash.
        Returns the raw token only in development mode; never leaks whether the email exists.
        """
        norm_email = _normalize_email(email)
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        async with async_session_factory() as session:
            res = await session.execute(
                text("SELECT user_id FROM users WHERE email = :email AND is_active = TRUE"),
                {"email": norm_email},
            )
            user_id = res.scalar_one_or_none()
            if user_id is None:
                return None

            await session.execute(
                text("""
                    INSERT INTO password_reset_tokens (user_id, token_hash, expires_at)
                    VALUES (:user_id, :token_hash, :expires_at)
                """),
                {"user_id": user_id, "token_hash": token_hash, "expires_at": expires_at},
            )
            await session.commit()

        logger.info("Password reset token generated for user_id=%s", user_id)
        return raw_token if settings.ENVIRONMENT == "development" else None

    async def reset_password(self, raw_token: str, new_password: str) -> None:
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc)
        new_pw_hash = hash_password(new_password)

        async with async_session_factory() as session:
            res = await session.execute(
                text("""
                    SELECT token_id, user_id, expires_at, used_at
                    FROM password_reset_tokens
                    WHERE token_hash = :token_hash
                """),
                {"token_hash": token_hash},
            )
            row = res.fetchone()
            if not row or row[3] is not None or row[2] < now:
                raise AuthException(
                    "Invalid or expired password reset token.",
                    "INVALID_RESET_TOKEN",
                    400,
                )

            await session.execute(
                text("""
                    UPDATE users
                    SET password_hash = :pw_hash
                    WHERE user_id = :user_id
                """),
                {"pw_hash": new_pw_hash, "user_id": row[1]},
            )
            await session.execute(
                text("""
                    UPDATE password_reset_tokens
                    SET used_at = :now
                    WHERE token_id = :token_id
                """),
                {"now": now, "token_id": row[0]},
            )
            await session.commit()


auth_service = AuthService()
