from fastapi import APIRouter

from app.routers.vehicle_router import router as vehicle_router
from app.routers.order_router import router as order_router
from app.routers.depot_router import router as depot_router
from app.routers.route_router import router as route_router
from app.routers.map_router import router as map_router
from app.routers.routing_router import router as routing_router
from app.routers.region_restriction_router import (
    router as restriction_router,
)

api_router = APIRouter()

api_router.include_router(vehicle_router)
api_router.include_router(order_router)
api_router.include_router(depot_router)
api_router.include_router(route_router)
api_router.include_router(restriction_router)
api_router.include_router(map_router)
api_router.include_router(routing_router)