from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.enums import RouteStatus, SolverName


class RouteBase(BaseModel):
    vehicle_id: int

    route_date: date

    solver_name: SolverName = SolverName.ORTOOLS

    objective_value: float = 0

    total_distance: float = 0

    total_duration: int = 0

    total_orders: int = 0

    solver_time: float = 0

    status: RouteStatus = RouteStatus.PLANNED


class RouteCreate(RouteBase):
    pass


class RouteUpdate(BaseModel):
    vehicle_id: Optional[int] = None
    route_date: Optional[date] = None
    solver_name: Optional[SolverName] = None
    objective_value: Optional[float] = None
    total_distance: Optional[float] = None
    total_duration: Optional[int] = None
    total_orders: Optional[int] = None
    solver_time: Optional[float] = None
    status: Optional[RouteStatus] = None


class RouteResponse(RouteBase):
    id: int

    model_config = ConfigDict(from_attributes=True)