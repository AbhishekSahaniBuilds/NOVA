import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, VerifyMismatchError
from bson import ObjectId
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from app.core.config import settings

ph = PasswordHasher()


async def hash_password(password: str) -> dict[str, Any]:
    try:
        hashed_password = await asyncio.to_thread(ph.hash, password)

        return {
            "success": True,
            "hashed_password": hashed_password,
        }

    except Argon2Error:
        return {
            "success": False,
            "error": "Password hashing failed",
        }


async def verify_password(
    password: str,
    password_hash: str,
) -> dict[str, Any]:
    try:
        is_valid = await asyncio.to_thread(
            ph.verify,
            password_hash,
            password,
        )

        return {
            "success": True,
            "is_valid": is_valid,
            "needs_rehash": ph.check_needs_rehash(password_hash),
        }

    except VerifyMismatchError:
        return {
            "success": True,
            "is_valid": False,
            "needs_rehash": False,
        }

    except Argon2Error:
        return {
            "success": False,
            "error": "Password verification failed",
        }


def create_access_token(
    user_id: str,
    token_version: int = 0,
) -> dict[str, Any]:
    try:
        now = datetime.now(timezone.utc)

        payload = {
            "sub": str(user_id),
            "type": "access",
            "token_version": token_version,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        }

        access_token = jwt.encode(
            payload,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )

        return {
            "success": True,
            "access_token": access_token,
        }

    except jwt.PyJWTError:
        return {
            "success": False,
            "error": "Access token creation failed",
        }


def create_refresh_token(
    user_id: str,
    token_version: int = 0,
) -> dict[str, Any]:
    try:
        now = datetime.now(timezone.utc)

        payload = {
            "sub": str(user_id),
            "type": "refresh",
            "token_version": token_version,
            "iat": now,
            "exp": now + timedelta(days=settings.refresh_token_expire_days),
        }

        refresh_token = jwt.encode(
            payload,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )

        return {
            "success": True,
            "refresh_token": refresh_token,
        }

    except jwt.PyJWTError:
        return {
            "success": False,
            "error": "Refresh token creation failed",
        }


def decode_token(
    token: str,
    expected_type: str,
) -> dict[str, Any]:
    try:
        if expected_type not in {"access", "refresh"}:
            raise ValueError("Invalid expected token type")

        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )

        if payload.get("type") != expected_type:
            raise ValueError("Invalid token type")

        user_id = payload.get("sub")

        if not isinstance(user_id, str) or not ObjectId.is_valid(user_id):
            raise ValueError("Invalid user ID")

        token_version = payload.get("token_version", 0)

        if type(token_version) is not int or token_version < 0:
            raise ValueError("Invalid token version")

        return {
            "success": True,
            "payload": payload,
        }

    except ExpiredSignatureError:
        return {
            "success": False,
            "error": "Token has expired",
        }

    except InvalidTokenError:
        return {
            "success": False,
            "error": "Invalid token",
        }

    except ValueError as error:
        return {
            "success": False,
            "error": str(error),
        }
