from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.schemas.region_restriction import (
    RegionRestrictionCreate,
    RegionRestrictionUpdate,
    RegionRestrictionResponse,
)
from app.services.restriction_service import RestrictionService

router = APIRouter(
    prefix="/region-restrictions",
    tags=["Region Restrictions"],
)

service = RestrictionService()


@router.get("/", response_model=list[RegionRestrictionResponse])
def get_all(db: Session = Depends(get_db)):
    return service.get_all(db)


@router.get("/{restriction_id}", response_model=RegionRestrictionResponse)
def get_by_id(restriction_id: int, db: Session = Depends(get_db)):
    restriction = service.get_by_id(db, restriction_id)

    if not restriction:
        raise HTTPException(
            status_code=404, detail="Region restriction not found"
        )

    return restriction


@router.post(
    "/", response_model=RegionRestrictionResponse, status_code=201
)
def create(
    restriction: RegionRestrictionCreate,
    db: Session = Depends(get_db),
):
    return service.create(db, restriction)


@router.put(
    "/{restriction_id}", response_model=RegionRestrictionResponse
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

    return result


@router.delete("/{restriction_id}", status_code=200)
def delete(restriction_id: int, db: Session = Depends(get_db)):
    deleted = service.delete(db, restriction_id)

    if not deleted:
        raise HTTPException(
            status_code=404, detail="Region restriction not found"
        )

    return {"message": "Deleted successfully"}
