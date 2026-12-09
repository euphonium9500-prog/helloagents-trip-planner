"""Owner-scoped storage for completed plans."""

from datetime import date, datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, field_serializer, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ...db import DbSession
from ...models.persistence import Trip, utc_now
from ...models.schemas import TripPlan
from .auth import CurrentUser

router = APIRouter(prefix="/trips", tags=["saved trips"])
TripId = Annotated[int, Path(ge=1, le=2147483647)]


class TripInput(BaseModel):
    plan: TripPlan

    @field_validator("plan")
    @classmethod
    def validate_plan(cls, plan: TripPlan) -> TripPlan:
        if not plan.city.strip() or not plan.days:
            raise ValueError("行程必须包含城市和每日安排")
        start = date.fromisoformat(plan.start_date)
        end = date.fromisoformat(plan.end_date)
        if end < start:
            raise ValueError("结束日期不能早于开始日期")
        return plan


class TripCreate(TripInput):
    client_request_id: UUID


class TripTimestamps(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime

    @field_serializer("created_at", "updated_at")
    def serialize_utc(self, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)


class TripSummary(TripTimestamps):
    city: str
    start_date: str
    end_date: str


class TripRecord(TripTimestamps):
    plan: TripPlan


def find_trip(db: DbSession, owner_id: int, trip_id: int, *, for_update: bool = False) -> Trip:
    query = select(Trip).where(Trip.owner_id == owner_id, Trip.id == trip_id)
    trip = db.scalar(query.with_for_update() if for_update else query)
    if trip is None:
        raise HTTPException(404, "行程不存在")
    return trip


@router.get("", response_model=list[TripSummary])
def list_trips(owner: CurrentUser, db: DbSession):
    query = (
        select(
            Trip.id, Trip.created_at, Trip.updated_at,
            Trip.plan["city"].as_string().label("city"),
            Trip.plan["start_date"].as_string().label("start_date"),
            Trip.plan["end_date"].as_string().label("end_date"),
        )
        .where(Trip.owner_id == owner.id)
        .order_by(Trip.updated_at.desc(), Trip.id.desc())
    )
    return [TripSummary.model_validate(row) for row in db.execute(query).mappings()]


@router.post("", response_model=TripRecord, status_code=201, responses={200: {"model": TripRecord}})
def create_trip(payload: TripCreate, owner: CurrentUser, db: DbSession, response: Response):
    request_id = str(payload.client_request_id)
    trip = Trip(owner_id=owner.id, client_request_id=request_id, plan=payload.plan.model_dump(mode="json"))
    db.add(trip)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.args[0] != 1062:  # MySQL duplicate key
            raise
        existing = db.scalar(
            select(Trip).where(Trip.owner_id == owner.id, Trip.client_request_id == request_id)
        )
        if existing is None:
            raise HTTPException(409, "行程状态已变化，请重试保存") from error
        response.status_code = 200
        return existing
    return trip


@router.get("/{trip_id}", response_model=TripRecord)
def get_trip(trip_id: TripId, owner: CurrentUser, db: DbSession):
    return find_trip(db, owner.id, trip_id)


@router.put("/{trip_id}", response_model=TripRecord)
def replace_trip(trip_id: TripId, payload: TripInput, owner: CurrentUser, db: DbSession):
    trip = find_trip(db, owner.id, trip_id, for_update=True)
    trip.plan = payload.plan.model_dump(mode="json")
    trip.updated_at = utc_now()
    db.commit()
    return trip


@router.delete("/{trip_id}", status_code=204)
def delete_trip(trip_id: TripId, owner: CurrentUser, db: DbSession):
    trip = find_trip(db, owner.id, trip_id, for_update=True)
    db.delete(trip)
    db.commit()
    return Response(status_code=204)
