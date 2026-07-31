from typing import List, Dict, Any

import requests


class OSRMService:
    """
    Service giao tiếp với OSRM.
    """

    BASE_URL = "http://localhost:5000"

    @classmethod
    def health(cls) -> bool:
        """
        Kiểm tra OSRM đang hoạt động hay không.
        """
        try:
            response = requests.get(
                f"{cls.BASE_URL}/nearest/v1/driving/106.70098,10.77689",
                timeout=3,
            )
            return response.status_code == 200
        except Exception:
            return False

    @classmethod
    def get_route(
        cls,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
    ) -> Dict[str, Any]:
        """
        Lấy tuyến đường giữa 2 điểm.
        """

        url = (
            f"{cls.BASE_URL}/route/v1/driving/"
            f"{start_lon},{start_lat};{end_lon},{end_lat}"
            "?overview=full"
            "&geometries=geojson"
            "&steps=true"
        )

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        return response.json()

    @classmethod
    def get_distance_duration(
        cls,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
    ) -> Dict[str, float]:
        """
        Trả về khoảng cách và thời gian.
        """

        data = cls.get_route(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
        )

        route = data["routes"][0]

        return {
            "distance": route["distance"],      # mét
            "duration": route["duration"],      # giây
        }

    @classmethod
    def get_geometry(
        cls,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
    ) -> List[List[float]]:
        """
        Trả về geometry của tuyến đường.
        """

        data = cls.get_route(
            start_lat,
            start_lon,
            end_lat,
            end_lon,
        )

        return data["routes"][0]["geometry"]["coordinates"]

    @classmethod
    def get_distance_matrix(
        cls,
        coordinates: List[tuple[float, float]],
    ) -> Dict[str, Any]:

        location_string = ";".join(
            f"{lon},{lat}"
            for lat, lon in coordinates
        )

        url = (
            f"{cls.BASE_URL}/table/v1/driving/"
            f"{location_string}"
            "?annotations=distance,duration"
        )

        response = requests.get(url, timeout=10)

        print("================================")
        print("OSRM URL:")
        print(url)
        print("Status:", response.status_code)
        print("Response:")
        print(response.text)
        print("================================")

        response.raise_for_status()

        return response.json()

    @classmethod
    def get_nearest(
        cls,
        latitude: float,
        longitude: float,
    ) -> Dict[str, Any]:
        """
        Snap GPS vào node gần nhất.
        """

        url = (
            f"{cls.BASE_URL}/nearest/v1/driving/"
            f"{longitude},{latitude}"
        )

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        return response.json()

    @classmethod
    def get_route_geometry(
        cls,
        coordinates: List[tuple[float, float]],
    ) -> Dict[str, Any]:
        """
        Get route geometry, distance, and duration for a list of coordinates.
        """
        if len(coordinates) < 2:
            return {}

        location_string = ";".join(
            f"{lon},{lat}"
            for lat, lon in coordinates
        )

        url = (
            f"{cls.BASE_URL}/route/v1/driving/"
            f"{location_string}"
            "?overview=full"
            "&geometries=geojson"
            "&steps=true"
        )

        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        if "routes" not in data or not data["routes"]:
            return {}
            
        route = data["routes"][0]
        return {
            "distance": route.get("distance", 0),
            "duration": route.get("duration", 0),
            "geometry": route.get("geometry", {}),
            "legs": route.get("legs", [])
        }