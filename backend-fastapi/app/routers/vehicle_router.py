from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database.dependencies import get_db
from ..schemas.api_response import ApiResponse
from ..schemas.vehicle import (
    VehicleCreate,
    VehicleUpdate,
    VehicleResponse,
)
from ..services.vehicle_service import VehicleService

router = APIRouter(
    prefix="/vehicles",
    tags=["Vehicles"],
)

service = VehicleService()


@router.get("/", response_model=ApiResponse[list[VehicleResponse]])
def get_all(db: Session = Depends(get_db)):
    result = service.get_all(db)
    return ApiResponse(
        status="success",
        message="Lấy danh sách phương tiện thành công",
        data=result,
    )


@router.get("/{vehicle_id}", response_model=ApiResponse[VehicleResponse])
def get_by_id(vehicle_id: int, db: Session = Depends(get_db)):
    vehicle = service.get_by_id(db, vehicle_id)

    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return ApiResponse(
        status="success",
        message="Lấy thông tin phương tiện thành công",
        data=vehicle,
    )


@router.post("/", response_model=ApiResponse[VehicleResponse], status_code=201)
def create(vehicle: VehicleCreate, db: Session = Depends(get_db)):
    result = service.create(db, vehicle)
    return ApiResponse(
        status="success",
        message="Tạo phương tiện thành công",
        data=result,
    )


@router.put("/{vehicle_id}", response_model=ApiResponse[VehicleResponse])
def update(
    vehicle_id: int,
    vehicle: VehicleUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, vehicle_id, vehicle)

    if not result:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return ApiResponse(
        status="success",
        message="Cập nhật phương tiện thành công",
        data=result,
    )


@router.delete("/{vehicle_id}", status_code=200)
def delete(vehicle_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, vehicle_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return ApiResponse(
        status="success",
        message="Xóa phương tiện thành công",
        data=None,
    )