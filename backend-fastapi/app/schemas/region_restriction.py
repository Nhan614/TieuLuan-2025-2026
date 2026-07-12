from pydantic import BaseModel, ConfigDict


class RegionRestrictionBase(BaseModel):
    code: str

    name: str

    vehicle_type: str

    max_gross_weight: int

    start_time: int

    end_time: int

    latitude: float

    longitude: float

    radius: int

    description: str | None = None


class RegionRestrictionCreate(RegionRestrictionBase):
    pass


class RegionRestrictionResponse(RegionRestrictionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)