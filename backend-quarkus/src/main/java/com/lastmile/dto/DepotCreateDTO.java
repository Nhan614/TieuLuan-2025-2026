package com.lastmile.dto;

import jakarta.validation.constraints.*;

/**
 * DTO dùng để tạo Depot mới.
 */
public class DepotCreateDTO {

    @NotBlank(message = "code không được để trống")
    @Size(min = 2, max = 20, message = "code phải có từ 2 đến 20 ký tự")
    public String code;

    @NotBlank(message = "name không được để trống")
    @Size(min = 2, max = 100, message = "Tên kho phải có từ 2 đến 100 ký tự")
    public String name;

    @NotBlank(message = "address không được để trống")
    @Size(min = 5, max = 255, message = "Địa chỉ phải có từ 5 đến 255 ký tự")
    public String address;

    @NotNull(message = "latitude không được để trống")
    @DecimalMin(value = "-90.0", message = "latitude phải >= -90")
    @DecimalMax(value = "90.0",  message = "latitude phải <= 90")
    public Double latitude;

    @NotNull(message = "longitude không được để trống")
    @DecimalMin(value = "-180.0", message = "longitude phải >= -180")
    @DecimalMax(value = "180.0",  message = "longitude phải <= 180")
    public Double longitude;

    @Min(value = 0,    message = "working_start phải >= 0")
    @Max(value = 1440, message = "working_start phải <= 1440")
    public Integer workingStart = 480;

    @Min(value = 0,    message = "working_end phải >= 0")
    @Max(value = 1440, message = "working_end phải <= 1440")
    public Integer workingEnd = 1080;

    @Min(value = 0, message = "is_active phải là 0 hoặc 1")
    @Max(value = 1, message = "is_active phải là 0 hoặc 1")
    public Integer isActive = 1;
}
