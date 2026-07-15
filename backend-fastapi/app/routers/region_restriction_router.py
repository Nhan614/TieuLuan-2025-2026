from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database.dependencies import get_db
from ..schemas.api_response import ApiResponse
from ..schemas.region_restriction import (
    RegionRestrictionCreate,
    RegionRestrictionUpdate,
    RegionRestrictionResponse,
)
from ..services.restriction_service import RestrictionService

router = APIRouter(
    prefix="/region-restrictions",
    tags=["Region Restrictions"],
)

service = RestrictionService()


@router.get("/", response_model=ApiResponse[list[RegionRestrictionResponse]])
def get_all(db: Session = Depends(get_db)):
    result = service.get_all(db)
    return ApiResponse(
        status="success",
        message="Lấy danh sách vùng hạn chế thành công",
        data=result,
    )


@router.get(
    "/{restriction_id}",
    response_model=ApiResponse[RegionRestrictionResponse],
)
def get_by_id(restriction_id: int, db: Session = Depends(get_db)):
    restriction = service.get_by_id(db, restriction_id)

    if not restriction:
        raise HTTPException(
            status_code=404, detail="Region restriction not found"
        )

    return ApiResponse(
        status="success",
        message="Lấy thông tin vùng hạn chế thành công",
        data=restriction,
    )


@router.post(
    "/",
    response_model=ApiResponse[RegionRestrictionResponse],
    status_code=201,
)
def create(
    restriction: RegionRestrictionCreate,
    db: Session = Depends(get_db),
):
    result = service.create(db, restriction)
    return ApiResponse(
        status="success",
        message="Tạo vùng hạn chế thành công",
        data=result,
    )


@router.put(
    "/{restriction_id}",
    response_model=ApiResponse[RegionRestrictionResponse],
)
def update(
    restriction_id: int,
    restriction: RegionRestrictionUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, restriction_id, restriction)

    if not result:
        raise HTTPException(
            status_code=404, detail="Region restriction not found"
        )

    return ApiResponse(
        status="success",
        message="Cập nhật vùng hạn chế thành công",
        data=result,
    )


@router.delete("/{restriction_id}", status_code=200)
def delete(restriction_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, restriction_id)

    if not deleted:
        raise HTTPException(
            status_code=404, detail="Region restriction not found"
        )

    return ApiResponse(
        status="success",
        message="Xóa vùng hạn chế thành công",
        data=None,
    )
