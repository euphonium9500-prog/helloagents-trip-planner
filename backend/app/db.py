"""Database connection shared by the API and Alembic."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from .config import settings


def database_url():
    if not settings.database_url:
        raise ValueError("请配置 DATABASE_URL")
    url = make_url(settings.database_url)
    if url.drivername != "mysql+pymysql":
        raise ValueError("DATABASE_URL 必须使用 mysql+pymysql")
    return url.update_query_dict({"charset": "utf8mb4"})


@lru_cache(maxsize=1)
def database_engine():
    return create_engine(database_url(), pool_pre_ping=True, pool_recycle=1800, hide_parameters=True)


def get_db() -> Iterator[Session]:
    try:
        engine = database_engine()
    except ValueError as error:
        raise HTTPException(503, "数据库配置不可用，请检查 DATABASE_URL") from error
    with Session(engine, expire_on_commit=False) as session:
        yield session


DbSession = Annotated[Session, Depends(get_db)]
