from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.enums import VehicleType


class RegionRestrictionBase(BaseModel):
    code: str
    name: str

    vehicle_type: VehicleType

    # Maximum gross weight allowed (kg)
    max_gross_weight: int

    # Restricted time window (minutes from 00:00)
    start_time: int
    end_time: int

    # Restricted zone as GeoJSON or WKT string
    geometry: str

    description: Optional[str] = None


class RegionRestrictionCreate(RegionRestrictionBase):
    pass


class RegionRestrictionUpdate(BaseModel):
    name: Optional[str] = None
    vehicle_type: Optional[VehicleType] = None
    max_gross_weight: Optional[int] = None
    start_time: Optional[int] = None
    end_time: Optional[int] = None
    geometry: Optional[str] = None
    description: Optional[str] = None


class RegionRestrictionResponse(RegionRestrictionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)