from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.vehicle import (
    VehicleCreate,
    VehicleUpdate,
    VehicleResponse,
)
from app.services.vehicle_service import VehicleService

router = APIRouter(
    prefix="/vehicles",
    tags=["Vehicles"]
)

service = VehicleService()


@router.get("/", response_model=list[VehicleResponse])
def get_all(db: Session = Depends(get_db)):
    return service.get_all(db)


@router.get("/{vehicle_id}", response_model=VehicleResponse)
def get_by_id(vehicle_id: int, db: Session = Depends(get_db)):
    vehicle = service.get_by_id(db, vehicle_id)

    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return vehicle


@router.post("/", response_model=VehicleResponse, status_code=201)
def create(vehicle: VehicleCreate, db: Session = Depends(get_db)):
    return service.create(db, vehicle)


@router.put("/{vehicle_id}", response_model=VehicleResponse)
def update(
    vehicle_id: int,
    vehicle: VehicleUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, vehicle_id, vehicle)

    if not result:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return result


@router.delete("/{vehicle_id}")
def delete(vehicle_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, vehicle_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return {"message": "Deleted successfully"}