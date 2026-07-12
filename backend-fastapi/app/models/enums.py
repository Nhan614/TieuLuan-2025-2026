from enum import Enum


class VehicleType(str, Enum):
    MOTORBIKE = "MOTORBIKE"
    VAN = "VAN"
    TRUCK = "TRUCK"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    DELIVERING = "DELIVERING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class RouteStatus(str, Enum):
    PLANNED = "PLANNED"
    OPTIMIZING = "OPTIMIZING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class SolverName(str, Enum):
    ORTOOLS = "ORTOOLS"


class RestrictionType(str, Enum):
    REGION = "REGION"
    ROAD = "ROAD"