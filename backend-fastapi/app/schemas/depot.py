from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class DepotBase(BaseModel):
    code: str
    name: str
    address: str

    latitude: float
    longitude: float

    working_start: int = 480
    working_end: int = 1080

    is_active: int = 1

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
            raise ValueError("Tên kho phải có ít nhất 2 ký tự")
        if len(v) > 100:
            raise ValueError("Tên kho không được vượt quá 100 ký tự")
        return v

    @field_validator("address")
    @classmethod
    def validate_address(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 5:
            raise ValueError("Địa chỉ phải có ít nhất 5 ký tự")
        if len(v) > 255:
            raise ValueError("Địa chỉ không được vượt quá 255 ký tự")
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

    @field_validator("working_start")
    @classmethod
    def validate_working_start(cls, v: int) -> int:
        if not 0 <= v <= 1440:
            raise ValueError("working_start phải trong khoảng 0–1440 phút")
        return v

    @field_validator("working_end")
    @classmethod
    def validate_working_end(cls, v: int) -> int:
        if not 0 <= v <= 1440:
            raise ValueError("working_end phải trong khoảng 0–1440 phút")
        return v

    @field_validator("is_active")
    @classmethod
    def validate_is_active(cls, v: int) -> int:
        if v not in (0, 1):
            raise ValueError("is_active phải là 0 hoặc 1")
        return v

    # ── Cross-field Validator ─────────────────────────────────

    @model_validator(mode="after")
    def validate_working_hours(self) -> "DepotBase":
        if self.working_end <= self.working_start:
            raise ValueError("working_end phải lớn hơn working_start")
        return self


class DepotCreate(DepotBase):
    pass


class DepotUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    working_start: Optional[int] = None
    working_end: Optional[int] = None
    is_active: Optional[int] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("Tên kho phải có ít nhất 2 ký tự")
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

    @field_validator("is_active")
    @classmethod
    def validate_is_active(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v not in (0, 1):
            raise ValueError("is_active phải là 0 hoặc 1")
        return v

    @model_validator(mode="after")
    def validate_working_hours(self) -> "DepotUpdate":
        ws = self.working_start
        we = self.working_end
        if ws is not None and we is not None and we <= ws:
            raise ValueError("working_end phải lớn hơn working_start")
        return self


class DepotResponse(DepotBase):
    id: int

    model_config = ConfigDict(from_attributes=True)