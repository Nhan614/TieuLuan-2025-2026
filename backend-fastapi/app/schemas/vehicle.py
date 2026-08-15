from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.enums import VehicleType


class VehicleBase(BaseModel):
    code: str
    name: str
    vehicle_type: VehicleType

    capacity: int
    gross_weight: int
    max_volume: Optional[float] = None

    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None

    average_speed: int = 40
    max_distance: int = 200

    working_start: int = 480
    working_end: int = 1080

    depot_id: int

    is_active: int = 1


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    name: Optional[str] = None
    vehicle_type: Optional[VehicleType] = None
    capacity: Optional[int] = None
    gross_weight: Optional[int] = None
    max_volume: Optional[float] = None
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    average_speed: Optional[int] = None
    max_distance: Optional[int] = None
    working_start: Optional[int] = None
    working_end: Optional[int] = None
    depot_id: Optional[int] = None
    is_active: Optional[int] = None


class VehicleResponse(VehicleBase):
    id: int

    model_config = ConfigDict(from_attributes=True)