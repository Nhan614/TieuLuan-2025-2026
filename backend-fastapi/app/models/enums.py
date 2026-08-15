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


class RestrictionType(str, Enum):
    REGION = "REGION"
    ROAD = "ROAD"