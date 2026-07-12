from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderResponse,
)
from app.services.order_service import OrderService

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)

service = OrderService()


@router.get("/", response_model=list[OrderResponse])
def get_all(db: Session = Depends(get_db)):
    return service.get_all(db)


@router.get("/pending", response_model=list[OrderResponse])
def get_pending(db: Session = Depends(get_db)):
    return service.get_pending_orders(db)


@router.get("/{order_id}", response_model=OrderResponse)
def get_by_id(order_id: int, db: Session = Depends(get_db)):
    order = service.get_by_id(db, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return order


@router.post("/", response_model=OrderResponse, status_code=201)
def create(order: OrderCreate, db: Session = Depends(get_db)):
    return service.create(db, order)


@router.put("/{order_id}", response_model=OrderResponse)
def update(
    order_id: int,
    order: OrderUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, order_id, order)

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")

    return result


@router.delete("/{order_id}", status_code=200)
def delete(order_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, order_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Order not found")

    return {"message": "Deleted successfully"}
