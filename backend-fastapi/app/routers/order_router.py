from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database.dependencies import get_db
from ..schemas.api_response import ApiResponse
from ..schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderResponse,
)
from ..services.order_service import OrderService

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)

service = OrderService()


@router.get("/", response_model=ApiResponse[list[OrderResponse]])
def get_all(db: Session = Depends(get_db)):
    result = service.get_all(db)
    return ApiResponse(
        status="success",
        message="Lấy danh sách đơn hàng thành công",
        data=result,
    )


@router.get("/pending", response_model=ApiResponse[list[OrderResponse]])
def get_pending(db: Session = Depends(get_db)):
    result = service.get_pending_orders(db)
    return ApiResponse(
        status="success",
        message="Lấy danh sách đơn hàng chờ xử lý thành công",
        data=result,
    )


@router.get("/{order_id}", response_model=ApiResponse[OrderResponse])
def get_by_id(order_id: int, db: Session = Depends(get_db)):
    order = service.get_by_id(db, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return ApiResponse(
        status="success",
        message="Lấy thông tin đơn hàng thành công",
        data=order,
    )


@router.post("/", response_model=ApiResponse[OrderResponse], status_code=201)
def create(order: OrderCreate, db: Session = Depends(get_db)):
    result = service.create(db, order)
    return ApiResponse(
        status="success",
        message="Tạo đơn hàng thành công",
        data=result,
    )


@router.put("/{order_id}", response_model=ApiResponse[OrderResponse])
def update(
    order_id: int,
    order: OrderUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, order_id, order)

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")

    return ApiResponse(
        status="success",
        message="Cập nhật đơn hàng thành công",
        data=result,
    )


@router.delete("/{order_id}", status_code=200)
def delete(order_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, order_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Order not found")

    return ApiResponse(
        status="success",
        message="Xóa đơn hàng thành công",
        data=None,
    )
