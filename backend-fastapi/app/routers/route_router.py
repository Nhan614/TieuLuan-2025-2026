from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database.dependencies import get_db
from ..schemas.api_response import ApiResponse
from ..schemas.route import (
    RouteCreate,
    RouteUpdate,
    RouteResponse,
)
from ..services.route_service import RouteService

router = APIRouter(
    prefix="/routes",
    tags=["Routes"],
)

service = RouteService()


@router.get("/", response_model=ApiResponse[list[RouteResponse]])
def get_all(db: Session = Depends(get_db)):
    result = service.get_all(db)
    return ApiResponse(
        status="success",
        message="Lấy danh sách tuyến đường thành công",
        data=result,
    )


@router.get("/{route_id}", response_model=ApiResponse[RouteResponse])
def get_by_id(route_id: int, db: Session = Depends(get_db)):
    route = service.get_by_id(db, route_id)

    if not route:
        raise HTTPException(status_code=404, detail="Route not found")

    return ApiResponse(
        status="success",
        message="Lấy thông tin tuyến đường thành công",
        data=route,
    )


@router.post("/", response_model=ApiResponse[RouteResponse], status_code=201)
def create(route: RouteCreate, db: Session = Depends(get_db)):
    result = service.create(db, route)
    return ApiResponse(
        status="success",
        message="Tạo tuyến đường thành công",
        data=result,
    )


@router.put("/{route_id}", response_model=ApiResponse[RouteResponse])
def update(
    route_id: int,
    route: RouteUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, route_id, route)

    if not result:
        raise HTTPException(status_code=404, detail="Route not found")

    return ApiResponse(
        status="success",
        message="Cập nhật tuyến đường thành công",
        data=result,
    )


@router.delete("/{route_id}", status_code=200)
def delete(route_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, route_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Route not found")

    return ApiResponse(
        status="success",
        message="Xóa tuyến đường thành công",
        data=None,
    )
