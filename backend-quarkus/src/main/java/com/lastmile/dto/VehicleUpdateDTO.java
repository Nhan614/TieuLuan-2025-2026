package com.lastmile.dto;

import com.lastmile.enums.VehicleType;
import jakarta.validation.constraints.*;

/**
 * DTO dùng để cập nhật Vehicle – tất cả field đều optional.
 */
public class VehicleUpdateDTO {

    @Size(min = 2, max = 100, message = "Tên xe phải có từ 2 đến 100 ký tự")
    public String name;

    public VehicleType vehicleType;

    @Min(value = 1,     message = "capacity phải >= 1 kg")
    @Max(value = 50000, message = "capacity phải <= 50.000 kg")
    public Integer capacity;

    @Min(value = 1,      message = "gross_weight phải >= 1 kg")
    @Max(value = 100000, message = "gross_weight phải <= 100.000 kg")
    public Integer grossWeight;

    @DecimalMin(value = "0.0", inclusive = false, message = "max_volume phải > 0")
    public Double maxVolume;

    @DecimalMin(value = "0.0", inclusive = false, message = "length phải > 0")
    public Double length;

    @DecimalMin(value = "0.0", inclusive = false, message = "width phải > 0")
    public Double width;

    @DecimalMin(value = "0.0", inclusive = false, message = "height phải > 0")
    public Double height;

    @Min(value = 1,   message = "average_speed phải >= 1 km/h")
    @Max(value = 200, message = "average_speed phải <= 200 km/h")
    public Integer averageSpeed;

    @Min(value = 0,    message = "working_start phải >= 0")
    @Max(value = 1440, message = "working_start phải <= 1440")
    public Integer workingStart;

    @Min(value = 0,    message = "working_end phải >= 0")
    @Max(value = 1440, message = "working_end phải <= 1440")
    public Integer workingEnd;

    @Min(value = 1, message = "depot_id phải là số dương")
    public Integer depotId;

    @Min(value = 0, message = "is_active phải là 0 hoặc 1")
    @Max(value = 1, message = "is_active phải là 0 hoặc 1")
    public Integer isActive;
}
