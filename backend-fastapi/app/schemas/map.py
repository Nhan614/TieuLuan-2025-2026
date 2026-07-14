from pydantic import BaseModel


class Coordinate(BaseModel):
    latitude: float
    longitude: float


class MatrixRequest(BaseModel):
    coordinates: list[Coordinate]