"""
Enumerations for MEXC Spot trade operations.
"""

from enum import Enum


class Side(str, Enum):
    """Order side."""

    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    """Order type."""

    LIMIT = "LIMIT"
    MARKET = "MARKET"
    LIMIT_MAKER = "LIMIT_MAKER"


class TimeInForce(str, Enum):
    """Time in force for orders."""

    GTC = "GTC"
    IOC = "IOC"
    FOK = "FOK"
