from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.depot import (
    DepotCreate,
    DepotUpdate,
    DepotResponse,
)
from app.services.depot_service import DepotService

router = APIRouter(
    prefix="/depots",
    tags=["Depots"],
)

service = DepotService()


@router.get("/", response_model=list[DepotResponse])
def get_all(db: Session = Depends(get_db)):
    return service.get_all(db)


@router.get("/{depot_id}", response_model=DepotResponse)
def get_by_id(depot_id: int, db: Session = Depends(get_db)):
    depot = service.get_by_id(db, depot_id)

    if not depot:
        raise HTTPException(status_code=404, detail="Depot not found")

    return depot


@router.post("/", response_model=DepotResponse, status_code=201)
def create(depot: DepotCreate, db: Session = Depends(get_db)):
    return service.create(db, depot)


@router.put("/{depot_id}", response_model=DepotResponse)
def update(
    depot_id: int,
    depot: DepotUpdate,
    db: Session = Depends(get_db),
):
    result = service.update(db, depot_id, depot)

    if not result:
        raise HTTPException(status_code=404, detail="Depot not found")

    return result


@router.delete("/{depot_id}", status_code=200)
def delete(depot_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, depot_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Depot not found")

    return {"message": "Deleted successfully"}
