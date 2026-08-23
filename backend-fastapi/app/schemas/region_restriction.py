import json
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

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
            raise ValueError("Tên hạn chế phải có ít nhất 2 ký tự")
        if len(v) > 100:
            raise ValueError("Tên hạn chế không được vượt quá 100 ký tự")
        return v

    @field_validator("max_gross_weight")
    @classmethod
    def validate_max_gross_weight(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("max_gross_weight phải lớn hơn 0")
        if v > 100000:
            raise ValueError("max_gross_weight không được vượt quá 100.000 kg")
        return v

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, v: int) -> int:
        if not 0 <= v <= 1440:
            raise ValueError("start_time phải trong khoảng 0–1440 phút")
        return v

    @field_validator("end_time")
    @classmethod
    def validate_end_time(cls, v: int) -> int:
        if not 0 <= v <= 1440:
            raise ValueError("end_time phải trong khoảng 0–1440 phút")
        return v

    @field_validator("geometry")
    @classmethod
    def validate_geometry(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("geometry không được để trống")
        # Try parse as GeoJSON
        try:
            data = json.loads(v)
            geo_type = data.get("type", "")
            valid_types = {"Polygon", "MultiPolygon", "Point", "LineString",
                           "MultiPoint", "MultiLineString", "Feature", "FeatureCollection"}
            if geo_type not in valid_types:
                raise ValueError(f"GeoJSON type '{geo_type}' không hợp lệ")
        except (json.JSONDecodeError, AttributeError):
            # Accept WKT strings: must start with known geometry keyword
            wkt_keywords = ("POLYGON", "MULTIPOLYGON", "POINT", "LINESTRING",
                            "GEOMETRYCOLLECTION")
            if not v.upper().startswith(wkt_keywords):
                raise ValueError(
                    "geometry phải là GeoJSON hợp lệ hoặc WKT (POLYGON, MULTIPOLYGON…)"
                )
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 255:
            raise ValueError("description không được vượt quá 255 ký tự")
        return v

    # ── Cross-field Validator ─────────────────────────────────

    @model_validator(mode="after")
    def validate_time_window(self) -> "RegionRestrictionBase":
        if self.end_time <= self.start_time:
            raise ValueError("end_time phải lớn hơn start_time")
        return self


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

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) < 2:
                raise ValueError("Tên hạn chế phải có ít nhất 2 ký tự")
        return v

    @field_validator("max_gross_weight")
    @classmethod
    def validate_max_gross_weight(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v <= 0:
            raise ValueError("max_gross_weight phải lớn hơn 0")
        return v

    @field_validator("start_time")
    @classmethod
    def validate_start_time(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not 0 <= v <= 1440:
            raise ValueError("start_time phải trong khoảng 0–1440 phút")
        return v

    @field_validator("end_time")
    @classmethod
    def validate_end_time(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not 0 <= v <= 1440:
            raise ValueError("end_time phải trong khoảng 0–1440 phút")
        return v

    @field_validator("geometry")
    @classmethod
    def validate_geometry(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("geometry không được để trống")
        try:
            data = json.loads(v)
            geo_type = data.get("type", "")
            valid_types = {"Polygon", "MultiPolygon", "Point", "LineString",
                           "MultiPoint", "MultiLineString", "Feature", "FeatureCollection"}
            if geo_type not in valid_types:
                raise ValueError(f"GeoJSON type '{geo_type}' không hợp lệ")
        except (json.JSONDecodeError, AttributeError):
            wkt_keywords = ("POLYGON", "MULTIPOLYGON", "POINT", "LINESTRING",
                            "GEOMETRYCOLLECTION")
            if not v.upper().startswith(wkt_keywords):
                raise ValueError(
                    "geometry phải là GeoJSON hợp lệ hoặc WKT (POLYGON, MULTIPOLYGON…)"
                )
        return v

    @model_validator(mode="after")
    def validate_time_window(self) -> "RegionRestrictionUpdate":
        st = self.start_time
        et = self.end_time
        if st is not None and et is not None and et <= st:
            raise ValueError("end_time phải lớn hơn start_time")
        return self


class RegionRestrictionResponse(RegionRestrictionBase):
    id: int

    model_config = ConfigDict(from_attributes=True)