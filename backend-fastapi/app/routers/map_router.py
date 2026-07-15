from fastapi import APIRouter, HTTPException, Query

from ..schemas.api_response import ApiResponse
from ..services.osrm_service import OSRMService
from ..schemas.map import MatrixRequest

router = APIRouter(
    prefix="/map",
    tags=["Map"],
)


@router.get("/health", response_model=ApiResponse[dict])
def health():
    """
    Kiểm tra OSRM có đang hoạt động không.
    """
    result = {
        "success": True,
        "osrm": OSRMService.health(),
    }
    return ApiResponse(
        status="success",
        message="Kiểm tra kết nối OSRM thành công",
        data=result,
    )


@router.get("/route", response_model=ApiResponse[dict])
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
        result = OSRMService.get_route(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
        )
        return ApiResponse(
            status="success",
            message="Lấy tuyến đường thành công",
            data=result,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.get("/distance", response_model=ApiResponse[dict])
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
        result = OSRMService.get_distance_duration(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
        )
        return ApiResponse(
            status="success",
            message="Lấy khoảng cách và thời gian thành công",
            data=result,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.get("/geometry", response_model=ApiResponse[dict])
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
        result = {
            "coordinates": OSRMService.get_geometry(
                start_lat,
                start_lon,
                end_lat,
                end_lon,
            )
        }
        return ApiResponse(
            status="success",
            message="Lấy geometry thành công",
            data=result,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.get("/nearest", response_model=ApiResponse[dict])
def nearest(
    latitude: float,
    longitude: float,
):
    """
    Snap GPS vào node OSM gần nhất.
    """

    try:
        result = OSRMService.get_nearest(
            latitude,
            longitude,
        )
        return ApiResponse(
            status="success",
            message="Tìm node gần nhất thành công",
            data=result,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )


@router.post("/table", response_model=ApiResponse[dict])
def get_distance_matrix(request: MatrixRequest):
    """
    Trả về Distance Matrix từ OSRM.
    """

    try:
        coordinates = [
            (c.latitude, c.longitude)
            for c in request.coordinates
        ]

        result = OSRMService.get_distance_matrix(
            coordinates
        )
        return ApiResponse(
            status="success",
            message="Lấy ma trận khoảng cách thành công",
            data=result,
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )