"""
mexc-python - Python SDK for MEXC Exchange

Provides async access to MEXC Spot and Futures APIs.
"""

from mexc.core.client import MEXCClient
from mexc.core.config import MEXCConfig
from mexc.core.exceptions import (
    MEXCError,
    AuthenticationError,
    RateLimitError,
    InvalidSymbolError,
    OrderError,
    NetworkError,
)
from mexc.trade import TradeAPI
from mexc.trade.enums import Side, OrderType, TimeInForce
from mexc.websocket import MEXCWebSocket

__version__ = "0.1.0"
__all__ = [
    "MEXCClient",
    "MEXCConfig",
    "MEXCError",
    "AuthenticationError",
    "RateLimitError",
    "InvalidSymbolError",
    "OrderError",
    "NetworkError",
    "TradeAPI",
    "Side",
    "OrderType",
    "TimeInForce",
    "MEXCWebSocket",
]
