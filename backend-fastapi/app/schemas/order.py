import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.models.enums import OrderStatus


class OrderBase(BaseModel):
    code: str

    customer_name: str
    customer_phone: Optional[str] = None

    address: str

    latitude: float
    longitude: float

    osm_node_id: Optional[str] = None

    demand: int
    volume: Optional[float] = None

    service_time: int = 5

    time_window_start: int
    time_window_end: int

    priority: int = 1

    status: OrderStatus = OrderStatus.PENDING

    note: Optional[str] = None

    # ── Field Validators ──────────────────────────────────────

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) < 3:
            raise ValueError("code phải có ít nhất 3 ký tự")
        if len(v) > 20:
            raise ValueError("code không được vượt quá 20 ký tự")
        return v

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Tên khách hàng phải có ít nhất 2 ký tự")
        if len(v) > 100:
            raise ValueError("Tên khách hàng không được vượt quá 100 ký tự")
        return v

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        # VN phone: 0xxxxxxxxx (10 digits) or +84xxxxxxxxx
        if not re.match(r"^(\+84|0)[0-9]{8,10}$", v):
            raise ValueError("Số điện thoại không hợp lệ (VD: 0901234567 hoặc +84901234567)")
        return v

    @field_validator("address")
    @classmethod
    def validate_address(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("Địa chỉ phải có ít nhất 5 ký tự")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: float) -> float:
        if not -90.0 <= v <= 90.0:
            raise ValueError("latitude phải trong khoảng -90 đến 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: float) -> float:
        if not -180.0 <= v <= 180.0:
            raise ValueError("longitude phải trong khoảng -180 đến 180")
        return v

    @field_validator("demand")
    @classmethod
    def validate_demand(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("demand phải lớn hơn 0")
        return v

    @field_validator("volume")
    @classmethod
    def validate_volume(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("volume phải lớn hơn 0")
        return v

    @field_validator("service_time")
    @classmethod
    def validate_service_time(cls, v: int) -> int:
        if v < 1:
            raise ValueError("service_time phải ít nhất 1 phút")
        if v > 480:
            raise ValueError("service_time không được vượt quá 480 phút")
        return v

    @field_validator("time_window_start")
    @classmethod
    def validate_tw_start(cls, v: int) -> int:
        if not 0 <= v <= 1440:
            raise ValueError("time_window_start phải trong khoảng 0–1440 phút")
        return v

    @field_validator("time_window_end")
    @classmethod
    def validate_tw_end(cls, v: int) -> int:
        if not 0 <= v <= 1440:
            raise ValueError("time_window_end phải trong khoảng 0–1440 phút")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: int) -> int:
        if not 1 <= v <= 10:
            raise ValueError("priority phải trong khoảng 1–10")
        return v

    # ── Cross-field Validator ─────────────────────────────────

    @model_validator(mode="after")
    def validate_time_window(self) -> "OrderBase":
        if self.time_window_start is not None and self.time_window_end is not None:
            if self.time_window_end <= self.time_window_start:
                raise ValueError("time_window_end phải lớn hơn time_window_start")
        return self


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    osm_node_id: Optional[str] = None
    demand: Optional[int] = None
    volume: Optional[float] = None
    service_time: Optional[int] = None
    time_window_start: Optional[int] = None
    time_window_end: Optional[int] = None
    priority: Optional[int] = None
    status: Optional[OrderStatus] = None
    note: Optional[str] = None

    @field_validator("customer_name")
    @classmethod
    def validate_customer_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("Tên khách hàng phải có ít nhất 2 ký tự")
        return v

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not re.match(r"^(\+84|0)[0-9]{8,10}$", v):
                raise ValueError("Số điện thoại không hợp lệ")
        return v

    @field_validator("latitude")
    @classmethod
    def validate_latitude(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and not -90.0 <= v <= 90.0:
            raise ValueError("latitude phải trong khoảng -90 đến 90")
        return v

    @field_validator("longitude")
    @classmethod
    def validate_longitude(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and not -180.0 <= v <= 180.0:
            raise ValueError("longitude phải trong khoảng -180 đến 180")
        return v

    @field_validator("demand")
    @classmethod
    def validate_demand(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("demand phải lớn hơn 0")
        return v

    @field_validator("service_time")
    @classmethod
    def validate_service_time(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and (v < 1 or v > 480):
            raise ValueError("service_time phải trong khoảng 1–480 phút")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not 1 <= v <= 10:
            raise ValueError("priority phải trong khoảng 1–10")
        return v

    @model_validator(mode="after")
    def validate_time_window(self) -> "OrderUpdate":
        if self.time_window_start is not None and self.time_window_end is not None:
            if self.time_window_end <= self.time_window_start:
                raise ValueError("time_window_end phải lớn hơn time_window_start")
        return self


class OrderResponse(OrderBase):
    id: int

    model_config = ConfigDict(from_attributes=True)