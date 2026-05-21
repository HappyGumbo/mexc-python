"""
Trade module for MEXC SDK.

Provides TradeAPI as a unified interface for spot and futures trading.
Also exports SpotTrade and FuturesTrade for standalone use.
"""

from mexc.core.client import HttpClient
from mexc.trade.spot import SpotTrade
from mexc.trade.futures import (
    FuturesTrade,
    FuturesSide,
    FuturesOrderType,
    FuturesOpenType,
    FuturesMarginType,
)
from mexc.trade.enums import Side, OrderType, TimeInForce

__all__ = [
    "TradeAPI",
    "SpotTrade",
    "FuturesTrade",
    "Side",
    "OrderType",
    "TimeInForce",
    "FuturesSide",
    "FuturesOrderType",
    "FuturesOpenType",
    "FuturesMarginType",
]


class TradeAPI:
    """Unified trade API providing access to spot and futures trading.

    Usage:
        from mexc.core.client import MEXCClient

        async with MEXCClient(api_key="...", secret_key="...") as client:
            trade = TradeAPI(client.spot_http, client.futures_http)

            # Spot trading
            result = await trade.spot.create_order(
                symbol="BTCUSDT",
                side="BUY",
                type="LIMIT",
                quantity=0.001,
                price=30000,
                time_in_force="GTC",
            )

            # Futures trading
            result = await trade.futures.create_order(
                symbol="BTC_USDT",
                price=30000,
                vol=1,
                leverage=10,
                side=1,
                type=1,
                open_type=1,
            )
    """

    def __init__(self, spot_http: HttpClient, futures_http: HttpClient) -> None:
        self.spot = SpotTrade(spot_http)
        self.futures = FuturesTrade(futures_http)
