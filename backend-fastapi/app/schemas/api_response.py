from typing import Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """
    Cấu trúc response chuẩn dùng chung cho toàn bộ API.

    Attributes:
        status:  Trạng thái xử lý, mặc định là "success".
        message: Thông báo mô tả kết quả, mặc định "Thao tác thành công".
        data:    Dữ liệu trả về thực tế, kiểu Generic[T].
    """

    status: str = "success"
    message: Optional[str] = "Thao tác thành công"
    data: Optional[T] = None

    model_config = {"from_attributes": True}
