from pydantic import BaseModel, ConfigDict


class OrderBase(BaseModel):
    code: str

    customer_name: str
    customer_phone: str

    address: str

    latitude: float
    longitude: float

    demand: int

    service_time: int = 5

    time_window_start: int
    time_window_end: int

    priority: int = 1

    status: str = "PENDING"

    note: str | None = None


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    customer_name: str | None = None
    customer_phone: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    demand: int | None = None
    service_time: int | None = None
    time_window_start: int | None = None
    time_window_end: int | None = None
    priority: int | None = None
    status: str | None = None
    note: str | None = None


class OrderResponse(OrderBase):
    id: int

    model_config = ConfigDict(from_attributes=True)