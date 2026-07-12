from app.models.depot import Depot
from app.repositories.base_repository import BaseRepository


class DepotRepository(BaseRepository[Depot]):

    def __init__(self):
        super().__init__(Depot)