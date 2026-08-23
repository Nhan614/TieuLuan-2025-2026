package com.lastmile.dto;

import com.lastmile.enums.VehicleType;
import jakarta.validation.constraints.*;

/**
 * DTO dùng để tạo RegionRestriction mới.
 */
public class RegionRestrictionCreateDTO {

    @NotBlank(message = "code không được để trống")
    @Size(min = 2, max = 20, message = "code phải có từ 2 đến 20 ký tự")
    public String code;

    @NotBlank(message = "name không được để trống")
    @Size(min = 2, max = 100, message = "Tên hạn chế phải có từ 2 đến 100 ký tự")
    public String name;

    @NotNull(message = "vehicle_type không được để trống")
    public VehicleType vehicleType;

    @NotNull(message = "max_gross_weight không được để trống")
    @Min(value = 1,      message = "max_gross_weight phải >= 1 kg")
    @Max(value = 100000, message = "max_gross_weight phải <= 100.000 kg")
    public Integer maxGrossWeight;

    @NotNull(message = "start_time không được để trống")
    @Min(value = 0,    message = "start_time phải >= 0")
    @Max(value = 1440, message = "start_time phải <= 1440")
    public Integer startTime;

    @NotNull(message = "end_time không được để trống")
    @Min(value = 0,    message = "end_time phải >= 0")
    @Max(value = 1440, message = "end_time phải <= 1440")
    public Integer endTime;

    @NotBlank(message = "geometry không được để trống")
    public String geometry;

    @Size(max = 255, message = "description không được vượt quá 255 ký tự")
    public String description;
}
