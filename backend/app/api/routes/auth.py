"""Registration, login and current account."""

from datetime import datetime, timedelta, timezone
from hmac import compare_digest
from typing import Annotated
from unicodedata import normalize

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError

from ...config import settings
from ...db import DbSession
from ...models.persistence import User

router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)
password_hasher = PasswordHasher()
ALGORITHM = "HS256"
ISSUER = "helloagents-trip-planner"


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        if isinstance(value, str):
            return normalize("NFKC", value).strip().lower()
        return value


class Account(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str


class LoginResult(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


def auth_config() -> tuple[str, int]:
    key = settings.auth_secret_key
    minutes = settings.auth_token_minutes
    if len(key.encode()) < 32 or not 1 <= minutes <= 1440:
        raise HTTPException(503, "认证配置不可用，请检查签名密钥和会话有效期")
    return key, minutes * 60


def unauthorized(detail: str = "请重新登录") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def database_unavailable(error: OperationalError) -> HTTPException:
    """Convert a database connection failure into an actionable API response."""
    return HTTPException(503, "账号服务暂不可用，请稍后重试")


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
    db: DbSession,
) -> User:
    if credentials is None:
        raise unauthorized()
    key, _ = auth_config()
    try:
        claims = jwt.decode(
            credentials.credentials, key, algorithms=[ALGORITHM], issuer=ISSUER,
            options={"require": ["exp", "iat", "iss", "sub"]},
        )
        user_id = int(claims["sub"])
        if not 1 <= user_id <= 2147483647:
            raise ValueError
    except (jwt.InvalidTokenError, ValueError) as error:
        raise unauthorized() from error
    try:
        user = db.get(User, user_id)
    except OperationalError as error:
        raise database_unavailable(error)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


@router.post("/register", response_model=Account, status_code=201)
def register(credentials: Credentials, db: DbSession):
    auth_config()
    user = User(username=credentials.username, password=credentials.password)
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.args[0] == 1062:  # MySQL duplicate key
            raise HTTPException(409, "用户名已注册") from error
        raise
    except OperationalError as error:
        db.rollback()
        raise database_unavailable(error)
    return user


@router.post("/login", response_model=LoginResult)
def login(credentials: Credentials, db: DbSession):
    key, expires_in = auth_config()
    try:
        user = db.scalar(select(User).where(User.username == credentials.username))
    except OperationalError as error:
        raise database_unavailable(error)
    if user is None:
        raise unauthorized("用户名或密码错误")
    if not compare_digest(user.password.encode("utf-8"), credentials.password.encode("utf-8")):
        # Existing hashes cannot be reversed; convert only after a successful login.
        try:
            password_hasher.verify(user.password, credentials.password)
        except (VerificationError, ValueError) as error:
            raise unauthorized("用户名或密码错误") from error
        user.password = credentials.password
        try:
            db.commit()
        except OperationalError as error:
            db.rollback()
            raise database_unavailable(error)
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": str(user.id), "iss": ISSUER, "iat": now, "exp": now + timedelta(seconds=expires_in)},
        key, algorithm=ALGORITHM,
    )
    return LoginResult(access_token=token, expires_in=expires_in)


@router.get("/me", response_model=Account)
def me(user: CurrentUser):
    return user
