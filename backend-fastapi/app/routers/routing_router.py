from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.services.routing_service import RoutingService

router = APIRouter(
    prefix="/routing",
    tags=["Routing"],
)


@router.post("/optimize")
def optimize(
    db: Session = Depends(get_db),
):
    """
    Tối ưu tuyến giao hàng bằng Google OR-Tools.
    """

    try:
        service = RoutingService()

        return service.optimize(db)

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