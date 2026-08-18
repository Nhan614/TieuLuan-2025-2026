from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database.dependencies import get_db
from ..schemas.api_response import ApiResponse
from ..services.routing_service import RoutingService

router = APIRouter(
    prefix="/routing",
    tags=["Routing"],
)


@router.post("/optimize", response_model=ApiResponse[dict])
def optimize(
    include_geometry: bool = True,
    db: Session = Depends(get_db),
):
    """
    Tối ưu tuyến giao hàng bằng Google OR-Tools.
    """

    try:
        service = RoutingService()
        result = service.optimize(db, include_geometry=include_geometry)

        return ApiResponse(
            status="success",
            message="Tối ưu tuyến giao hàng thành công",
            data=result,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e),
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )