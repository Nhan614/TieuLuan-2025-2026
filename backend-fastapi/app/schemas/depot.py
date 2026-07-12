from pydantic import BaseModel, ConfigDict


class DepotBase(BaseModel):
    code: str
    name: str
    address: str

    latitude: float
    longitude: float

    working_start: int = 480
    working_end: int = 1080

    is_active: int = 1


class DepotCreate(DepotBase):
    pass


class DepotUpdate(BaseModel):
    name: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    working_start: int | None = None
    working_end: int | None = None
    is_active: int | None = None


class DepotResponse(DepotBase):
    id: int

    model_config = ConfigDict(from_attributes=True)