package com.lastmile.dto;

import com.lastmile.enums.OrderStatus;
import jakarta.validation.constraints.*;

/**
 * DTO dùng để tạo Order mới – không cho phép set id từ client.
 */
public class OrderCreateDTO {

    @NotBlank(message = "code không được để trống")
    @Size(min = 3, max = 20, message = "code phải có từ 3 đến 20 ký tự")
    public String code;

    @NotBlank(message = "customer_name không được để trống")
    @Size(min = 2, max = 100, message = "Tên khách hàng phải có từ 2 đến 100 ký tự")
    public String customerName;

    @Pattern(regexp = "^(\\+84|0)[0-9]{8,10}$",
             message = "Số điện thoại không hợp lệ (VD: 0901234567 hoặc +84901234567)")
    public String customerPhone;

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

    @Size(max = 50, message = "osm_node_id không được vượt quá 50 ký tự")
    public String osmNodeId;

    @NotNull(message = "demand không được để trống")
    @Min(value = 1, message = "demand phải >= 1")
    public Integer demand;

    @DecimalMin(value = "0.0", inclusive = false, message = "volume phải > 0")
    public Double volume;

    @Min(value = 1,   message = "service_time phải >= 1 phút")
    @Max(value = 480, message = "service_time phải <= 480 phút")
    public Integer serviceTime = 5;

    @NotNull(message = "time_window_start không được để trống")
    @Min(value = 0,    message = "time_window_start phải >= 0")
    @Max(value = 1440, message = "time_window_start phải <= 1440")
    public Integer timeWindowStart;

    @NotNull(message = "time_window_end không được để trống")
    @Min(value = 0,    message = "time_window_end phải >= 0")
    @Max(value = 1440, message = "time_window_end phải <= 1440")
    public Integer timeWindowEnd;

    @Min(value = 1,  message = "priority phải >= 1")
    @Max(value = 10, message = "priority phải <= 10")
    public Integer priority = 1;

    public OrderStatus status = OrderStatus.PENDING;

    @Size(max = 255, message = "note không được vượt quá 255 ký tự")
    public String note;
}
