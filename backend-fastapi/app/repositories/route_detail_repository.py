from app.models.route_detail import RouteDetail
from app.repositories.base_repository import BaseRepository


class RouteDetailRepository(BaseRepository[RouteDetail]):

    def __init__(self):
        super().__init__(RouteDetail)