from fastapi import APIRouter, HTTPException, Query

from app.services.osrm_service import OSRMService
from app.schemas.map import MatrixRequest

router = APIRouter(
    prefix="/map",
    tags=["Map"],
)


@router.get("/health")
def health():
    """
    Kiểm tra OSRM có đang hoạt động không.
    """
    return {
        "success": True,
        "osrm": OSRMService.health(),
    }


@router.get("/route")
def get_route(
    start_lat: float = Query(...),
    start_lon: float = Query(...),
    end_lat: float = Query(...),
    end_lon: float = Query(...),
):
    """
    Lấy tuyến đường giữa 2 điểm.
    """

    try:
        return OSRMService.get_route(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.get("/distance")
def get_distance(
    start_lat: float = Query(...),
    start_lon: float = Query(...),
    end_lat: float = Query(...),
    end_lon: float = Query(...),
):
    """
    Lấy khoảng cách và thời gian.
    """

    try:
        return OSRMService.get_distance_duration(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.get("/geometry")
def get_geometry(
    start_lat: float = Query(...),
    start_lon: float = Query(...),
    end_lat: float = Query(...),
    end_lon: float = Query(...),
):
    """
    Lấy GeoJSON Geometry.
    """

    try:
        return {
            "coordinates": OSRMService.get_geometry(
                start_lat,
                start_lon,
                end_lat,
                end_lon,
            )
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.get("/nearest")
def nearest(
    latitude: float,
    longitude: float,
):
    """
    Snap GPS vào node OSM gần nhất.
    """

    try:
        return OSRMService.get_nearest(
            latitude,
            longitude,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )
    
@router.post("/table")
def get_distance_matrix(request: MatrixRequest):
    """
    Trả về Distance Matrix từ OSRM.
    """

    try:
        coordinates = [
            (c.latitude, c.longitude)
            for c in request.coordinates
        ]

        return OSRMService.get_distance_matrix(
            coordinates
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )