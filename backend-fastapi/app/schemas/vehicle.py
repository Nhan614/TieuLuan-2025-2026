from pydantic import BaseModel, ConfigDict


class VehicleBase(BaseModel):
    code: str
    name: str
    type: str

    capacity: int
    gross_weight: int

    max_distance: int = 200
    speed: int = 40

    working_start: int = 480
    working_end: int = 1080

    depot_id: int

    is_active: int = 1


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    name: str | None = None
    capacity: int | None = None
    gross_weight: int | None = None
    max_distance: int | None = None
    speed: int | None = None
    working_start: int | None = None
    working_end: int | None = None
    depot_id: int | None = None
    is_active: int | None = None


class VehicleResponse(VehicleBase):
    id: int

    model_config = ConfigDict(from_attributes=True)