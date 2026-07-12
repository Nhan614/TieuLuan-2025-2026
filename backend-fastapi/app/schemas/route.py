from datetime import date
from pydantic import BaseModel, ConfigDict


class RouteBase(BaseModel):
    vehicle_id: int

    route_date: date

    total_distance: float = 0

    total_duration: int = 0

    total_orders: int = 0

    solver_time: float = 0

    status: str = "PLANNED"


class RouteCreate(RouteBase):
    pass


class RouteResponse(RouteBase):
    id: int

    model_config = ConfigDict(from_attributes=True)