from typing import Optional

from pydantic import BaseModel, ConfigDict


class RouteDetailBase(BaseModel):
    route_id: int

    order_id: int

    sequence: int

    arrival_time: Optional[int] = None

    departure_time: Optional[int] = None

    travel_distance: float = 0

    travel_time: int = 0

    latitude: float

    longitude: float


class RouteDetailCreate(RouteDetailBase):
    pass


class RouteDetailUpdate(BaseModel):
    sequence: Optional[int] = None
    arrival_time: Optional[int] = None
    departure_time: Optional[int] = None
    travel_distance: Optional[float] = None
    travel_time: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class RouteDetailResponse(RouteDetailBase):
    id: int

    model_config = ConfigDict(from_attributes=True)