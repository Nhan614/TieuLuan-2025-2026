package com.lastmile.dto;

import org.eclipse.microprofile.openapi.annotations.media.Schema;

/**
 * Cấu trúc response chuẩn dùng chung cho toàn bộ API.
 * Mirror của class ApiResponse trong FastAPI.
 */
public class ApiResponse<T> {

    @Schema(description = "Trạng thái xử lý", example = "success")
    public String status = "success";

    @Schema(description = "Thông báo mô tả kết quả", example = "Thao tác thành công")
    public String message = "Thao tác thành công";

    @Schema(description = "Dữ liệu trả về thực tế")
    public T data;

    // Constructors
    public ApiResponse() {}

    public ApiResponse(String status, String message, T data) {
        this.status = status;
        this.message = message;
        this.data = data;
    }

    public static <T> ApiResponse<T> success(T data, String message) {
        return new ApiResponse<>("success", message, data);
    }
    
    public static <T> ApiResponse<T> error(String message) {
        return new ApiResponse<>("error", message, null);
    }
}
