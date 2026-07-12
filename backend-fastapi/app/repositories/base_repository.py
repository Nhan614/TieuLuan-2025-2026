from typing import Generic, Type, TypeVar

from sqlalchemy.orm import Session

T = TypeVar("T")


class BaseRepository(Generic[T]):

    def __init__(self, model: Type[T]):
        self.model = model

    def get_all(self, db: Session):
        return db.query(self.model).all()

    def get_by_id(self, db: Session, obj_id: int):
        return db.query(self.model).filter(self.model.id == obj_id).first()

    def create(self, db: Session, obj):
        db_obj = self.model(**obj.model_dump())

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)

        return db_obj

    def update(self, db: Session, obj_id: int, obj):
        db_obj = self.get_by_id(db, obj_id)

        if not db_obj:
            return None

        update_data = obj.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(db_obj, key, value)

        db.commit()
        db.refresh(db_obj)

        return db_obj

    def delete(self, db: Session, obj_id: int):
        db_obj = self.get_by_id(db, obj_id)

        if not db_obj:
            return False

        db.delete(db_obj)
        db.commit()

        return True