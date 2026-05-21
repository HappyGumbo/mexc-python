"""
Core module for mexc-python SDK.

Provides HTTP client, authentication, configuration, and utilities.
"""

from mexc.core.client import MEXCClient
from mexc.core.config import MEXCConfig
from mexc.core.auth import SpotAuth, FuturesAuth
from mexc.core.exceptions import (
    MEXCError,
    AuthenticationError,
    RateLimitError,
    InvalidSymbolError,
    OrderError,
    NetworkError,
)

__all__ = [
    "MEXCClient",
    "MEXCConfig",
    "SpotAuth",
    "FuturesAuth",
    "MEXCError",
    "AuthenticationError",
    "RateLimitError",
    "InvalidSymbolError",
    "OrderError",
    "NetworkError",
]
