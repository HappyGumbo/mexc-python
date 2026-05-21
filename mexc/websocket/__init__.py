"""
WebSocket module for MEXC SDK.

Provides WebSocket clients for spot and futures real-time data streams,
with automatic reconnection, heartbeat, and subscription management.
"""

from mexc.core.client import HttpClient, MEXCClient
from mexc.core.config import MEXCConfig
from mexc.websocket.spot import SpotWebSocket
from mexc.websocket.futures import FuturesWebSocket
from mexc.websocket.manager import WebSocketManager

__all__ = [
    "MEXCWebSocket",
    "SpotWebSocket",
    "FuturesWebSocket",
    "WebSocketManager",
]


class MEXCWebSocket:
    """Unified WebSocket API providing access to spot and futures streams.

    Usage:
        from mexc.core.client import MEXCClient

        async with MEXCClient(api_key="...", secret_key="...") as client:
            ws = MEXCWebSocket(client)

            async def on_kline(data):
                print(data)

            # Connect
            await ws.spot.connect()
            await ws.futures.connect()

            # Subscribe to spot kline
            await ws.spot.subscribe(
                ["spot@public.kline.v3.api.pb@BTCUSDT@Min1"],
                on_kline,
            )

            # Subscribe to futures depth
            await ws.futures.subscribe_depth("BTC_USDT", on_depth)

            # Cleanup
            await ws.disconnect_all()
    """

    def __init__(self, client: MEXCClient) -> None:
        config = client._config
        self.spot = SpotWebSocket(client.spot_http, config)
        self.futures = FuturesWebSocket(client.futures_http, config)

    async def disconnect_all(self) -> None:
        """Disconnect all WebSocket connections."""
        await self.spot.disconnect()
        await self.futures.disconnect()
