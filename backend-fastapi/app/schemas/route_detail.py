from pydantic import BaseModel, ConfigDict


class RouteDetailBase(BaseModel):
    route_id: int

    order_id: int

    sequence: int

    arrival_time: int | None = None

    departure_time: int | None = None

    travel_distance: float = 0

    travel_time: int = 0


class RouteDetailCreate(RouteDetailBase):
    pass


class RouteDetailResponse(RouteDetailBase):
    id: int

    model_config = ConfigDict(from_attributes=True)