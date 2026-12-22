"""Registration, login, refresh, logout and current-user endpoints."""
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db_session
from app.models import AuthSession, User, UserProfile
from app.schemas.auth import AuthResponse, LoginRequest, LogoutRequest, RefreshRequest, RegisterRequest, TokenPair, UserRead

router = APIRouter()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def _token_pair(user_id, refresh_token: str) -> TokenPair:
    return TokenPair(
        access_token=create_access_token(user_id),
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def _create_session(session: AsyncSession, user_id) -> TokenPair:
    raw_token = _new_refresh_token()
    session.add(
        AuthSession(
            user_id=user_id,
            refresh_token_hash=_token_hash(raw_token),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    return _token_pair(user_id, raw_token)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthResponse:
    existing = await session.scalar(select(User.id).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    if payload.username:
        username_exists = await session.scalar(
            select(UserProfile.user_id).where(UserProfile.username == payload.username.lower())
        )
        if username_exists is not None:
            raise HTTPException(status_code=409, detail="This username is already taken")

    user = User(email=payload.email, password_hash=hash_password(payload.password), role="customer")
    if payload.username or payload.display_name:
        user.profile = UserProfile(
            username=payload.username.lower() if payload.username else None,
            display_name=payload.display_name,
        )
    session.add(user)
    try:
        await session.flush()
        tokens = await _create_session(session, user.id)
        await session.commit()
        await session.refresh(user)
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Email or username is already in use") from None
    return AuthResponse(user=UserRead.model_validate(user), tokens=tokens)


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthResponse:
    user = await session.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account is inactive")
    tokens = await _create_session(session, user.id)
    await session.commit()
    return AuthResponse(user=UserRead.model_validate(user), tokens=tokens)


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(
    payload: RefreshRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenPair:
    stored = await session.scalar(
        select(AuthSession)
        .where(AuthSession.refresh_token_hash == _token_hash(payload.refresh_token))
        .with_for_update()
    )
    now = datetime.now(UTC)
    if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user = await session.get(User, stored.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    stored.revoked_at = now
    tokens = await _create_session(session, user.id)
    await session.commit()
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: LogoutRequest,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    stored = await session.scalar(
        select(AuthSession).where(
            AuthSession.user_id == current_user.id,
            AuthSession.refresh_token_hash == _token_hash(payload.refresh_token),
            AuthSession.revoked_at.is_(None),
        )
    )
    if stored is not None:
        stored.revoked_at = datetime.now(UTC)
        await session.commit()


@router.get("/me", response_model=UserRead)
async def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
