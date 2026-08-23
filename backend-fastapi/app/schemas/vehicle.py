from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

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

    average_speed: Optional[int] = 40

    working_start: Optional[int] = 480
    working_end: Optional[int] = 1080

    depot_id: int

    is_active: Optional[int] = 1

    # ── Field Validators ──────────────────────────────────────

    @field_validator("code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        v = v.strip().upper()
        if len(v) < 2:
            raise ValueError("code phải có ít nhất 2 ký tự")
        if len(v) > 20:
            raise ValueError("code không được vượt quá 20 ký tự")
        return v

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Tên xe phải có ít nhất 2 ký tự")
        if len(v) > 100:
            raise ValueError("Tên xe không được vượt quá 100 ký tự")
        return v

    @field_validator("capacity")
    @classmethod
    def validate_capacity(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("capacity phải lớn hơn 0")
        if v > 50000:
            raise ValueError("capacity không được vượt quá 50.000 kg")
        return v

    @field_validator("gross_weight")
    @classmethod
    def validate_gross_weight(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("gross_weight phải lớn hơn 0")
        if v > 100000:
            raise ValueError("gross_weight không được vượt quá 100.000 kg")
        return v

    @field_validator("max_volume")
    @classmethod
    def validate_max_volume(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("max_volume phải lớn hơn 0")
        return v

    @field_validator("length", "width", "height")
    @classmethod
    def validate_dimensions(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Kích thước phải lớn hơn 0")
        return v

    @field_validator("average_speed")
    @classmethod
    def validate_speed(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and (v < 1 or v > 200):
            raise ValueError("average_speed phải trong khoảng 1–200 km/h")
        return v

    @field_validator("working_start")
    @classmethod
    def validate_working_start(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not 0 <= v <= 1440:
            raise ValueError("working_start phải trong khoảng 0–1440 phút")
        return v

    @field_validator("working_end")
    @classmethod
    def validate_working_end(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not 0 <= v <= 1440:
            raise ValueError("working_end phải trong khoảng 0–1440 phút")
        return v

    @field_validator("depot_id")
    @classmethod
    def validate_depot_id(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("depot_id phải là số nguyên dương")
        return v

    @field_validator("is_active")
    @classmethod
    def validate_is_active(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v not in (0, 1):
            raise ValueError("is_active phải là 0 hoặc 1")
        return v

    # ── Cross-field Validator ─────────────────────────────────

    @model_validator(mode="after")
    def validate_working_hours(self) -> "VehicleBase":
        ws = self.working_start
        we = self.working_end
        if ws is not None and we is not None:
            if we <= ws:
                raise ValueError("working_end phải lớn hơn working_start")
        return self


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
    working_start: Optional[int] = None
    working_end: Optional[int] = None
    depot_id: Optional[int] = None
    is_active: Optional[int] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("Tên xe phải có ít nhất 2 ký tự")
        return v

    @field_validator("capacity")
    @classmethod
    def validate_capacity(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("capacity phải lớn hơn 0")
        return v

    @field_validator("gross_weight")
    @classmethod
    def validate_gross_weight(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("gross_weight phải lớn hơn 0")
        return v

    @field_validator("average_speed")
    @classmethod
    def validate_speed(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and (v < 1 or v > 200):
            raise ValueError("average_speed phải trong khoảng 1–200 km/h")
        return v

    @field_validator("is_active")
    @classmethod
    def validate_is_active(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v not in (0, 1):
            raise ValueError("is_active phải là 0 hoặc 1")
        return v

    @model_validator(mode="after")
    def validate_working_hours(self) -> "VehicleUpdate":
        ws = self.working_start
        we = self.working_end
        if ws is not None and we is not None and we <= ws:
            raise ValueError("working_end phải lớn hơn working_start")
        return self


class VehicleResponse(VehicleBase):
    id: int

    model_config = ConfigDict(from_attributes=True)