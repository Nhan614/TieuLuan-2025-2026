package com.lastmile.dto;

import com.lastmile.enums.VehicleType;
import jakarta.validation.constraints.*;

/**
 * DTO dùng để cập nhật RegionRestriction – tất cả field đều optional.
 */
public class RegionRestrictionUpdateDTO {

    @Size(min = 2, max = 100, message = "Tên hạn chế phải có từ 2 đến 100 ký tự")
    public String name;

    public VehicleType vehicleType;

    @Min(value = 1,      message = "max_gross_weight phải >= 1 kg")
    @Max(value = 100000, message = "max_gross_weight phải <= 100.000 kg")
    public Integer maxGrossWeight;

    @Min(value = 0,    message = "start_time phải >= 0")
    @Max(value = 1440, message = "start_time phải <= 1440")
    public Integer startTime;

    @Min(value = 0,    message = "end_time phải >= 0")
    @Max(value = 1440, message = "end_time phải <= 1440")
    public Integer endTime;

    public String geometry;

    @Size(max = 255, message = "description không được vượt quá 255 ký tự")
    public String description;
}
