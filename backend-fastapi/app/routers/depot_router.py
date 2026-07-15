from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database.dependencies import get_db
from ..schemas.api_response import ApiResponse
from ..schemas.depot import (
    DepotCreate,
    DepotUpdate,
    DepotResponse,
)
from ..services.depot_service import DepotService

router = APIRouter(
    prefix="/depots",
    tags=["Depots"],
)

service = DepotService()


@router.get("/", response_model=ApiResponse[list[DepotResponse]])
def get_all(db: Session = Depends(get_db)):
    result = service.get_all(db)
    return ApiResponse(
        status="success",
        message="Lấy danh sách depot thành công",
        data=result,
    )


@router.get("/{depot_id}", response_model=ApiResponse[DepotResponse])
def get_by_id(depot_id: int, db: Session = Depends(get_db)):
    depot = service.get_by_id(db, depot_id)

    if not depot:
        raise HTTPException(status_code=404, detail="Depot not found")

    return ApiResponse(
        status="success",
        message="Lấy thông tin depot thành công",
        data=depot,
    )


@router.post("/", response_model=ApiResponse[DepotResponse], status_code=201)
def create(depot: DepotCreate, db: Session = Depends(get_db)):
    result = service.create(db, depot)
    return ApiResponse(
        status="success",
        message="Tạo depot thành công",
        data=result,
    )


@router.put("/{depot_id}", response_model=ApiResponse[DepotResponse])
def update(
    depot_id: int,
    depot: DepotUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, depot_id, depot)

    if not result:
        raise HTTPException(status_code=404, detail="Depot not found")

    return ApiResponse(
        status="success",
        message="Cập nhật depot thành công",
        data=result,
    )


@router.delete("/{depot_id}", status_code=200)
def delete(depot_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, depot_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Depot not found")

    return ApiResponse(
        status="success",
        message="Xóa depot thành công",
        data=None,
    )
