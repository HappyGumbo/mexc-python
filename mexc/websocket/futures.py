"""
Futures WebSocket client for MEXC API.

Connects to wss://contract.mexc.com/edge for futures market data
and private channels (asset, order, deal updates).
Uses the `websockets` library with automatic reconnection and heartbeat.
"""

import asyncio
import hashlib
import hmac
import json
import logging
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional

from mexc.core.client import HttpClient
from mexc.core.config import MEXCConfig
from mexc.core.exceptions import WebSocketError
from mexc.websocket.manager import WebSocketManager, MessageCallback

logger = logging.getLogger(__name__)


class FuturesWebSocket:
    """Async futures WebSocket client for MEXC.

    Provides real-time futures market data streams and private channels
    (asset updates, order updates, deal updates).

    Usage:
        from mexc.core.client import MEXCClient

        async with MEXCClient(api_key="...", secret_key="...") as client:
            ws = FuturesWebSocket(client.futures_http, client._config)

            async def on_kline(data):
                print(data)

            await ws.connect()
            await ws.subscribe_kline("BTC_USDT", "Min1", on_kline)

            # ... later
            await ws.disconnect()
    """

    def __init__(
        self,
        futures_http: HttpClient,
        config: MEXCConfig,
    ) -> None:
        self._http = futures_http
        self._config = config
        self._url = config.effective_futures_ws_url
        self._api_key = config.api_key
        self._api_secret = config.secret_key

        self._manager = WebSocketManager(
            url=self._url,
            ping_interval=20.0,
            ping_timeout=30.0,
            reconnect_delay=config.retry_delay,
            max_reconnect_delay=60.0,
        )

        self._msg_id_counter = 0
        self._callbacks: Dict[int, MessageCallback] = {}
        self._logged_in = False
        self._login_event = asyncio.Event()

        self._manager.on_message(self._on_message)
        self._manager.on_connect(self._on_connect)

    async def _on_connect(self) -> None:
        """Handle (re)connection: re-login if credentials are configured."""
        self._logged_in = False
        if self._api_key and self._api_secret:
            await self._login()

    async def _login(self) -> None:
        """Authenticate with the futures WebSocket.

        Sends login message with HMAC-SHA256 signature:
            signature = HMAC-SHA256(apiKey + timestamp, secret)

        Message format:
        {
            "method": "login",
            "param": {
                "apiKey": "...",
                "reqTime": "<timestamp_ms>",
                "signature": "<hmac_hex>"
            }
        }
        """
        timestamp = str(int(time.time() * 1000))
        sign_str = self._api_key + timestamp
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            sign_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        self._msg_id_counter += 1
        message = {
            "method": "login",
            "param": {
                "apiKey": self._api_key,
                "reqTime": timestamp,
                "signature": signature,
            },
            "id": self._msg_id_counter,
        }

        await self._manager.send(message)
        self._login_event.clear()

        # Wait for login confirmation
        try:
            await asyncio.wait_for(self._login_event.wait(), timeout=5.0)
            self._logged_in = True
            logger.info("Futures WebSocket logged in")
        except asyncio.TimeoutError:
            logger.warning("Login confirmation timed out")

    async def _on_message(self, data: Dict[str, Any]) -> None:
        """Dispatch incoming messages."""
        # Handle login response
        channel = data.get("channel", "")
        if channel == "rs.login":
            result_data = data.get("data", {})
            if isinstance(result_data, dict) and result_data.get("resultCode") == 0:
                self._logged_in = True
                logger.info("Login confirmed")
            else:
                logger.error("Login failed: %s", data)
            self._login_event.set()
            return

        # Handle subscription confirmations (have id but no channel data)
        if "id" in data and "channel" not in data:
            logger.debug("Response: %s", data)
            return

        # Route data messages to all registered callbacks
        for callback in list(self._callbacks.values()):
            try:
                await callback(data)
            except Exception as exc:
                logger.error("Error in callback for %s: %s", channel, exc)

    @property
    def connected(self) -> bool:
        """Whether the WebSocket is connected."""
        return self._manager.connected

    async def connect(self) -> None:
        """Connect to the futures WebSocket."""
        await self._manager.connect()

    async def disconnect(self) -> None:
        """Disconnect from the futures WebSocket."""
        await self._manager.disconnect()

    async def _subscribe_channel(
        self,
        method: str,
        param: Dict[str, Any],
        callback: MessageCallback,
        group: str,
    ) -> None:
        """Send a subscription message and register the callback.

        Args:
            method: Subscription method name.
            param: Subscription parameters.
            callback: Async callback for messages.
            group: Subscription group name for tracking.
        """
        self._msg_id_counter += 1
        msg_id = self._msg_id_counter

        self._callbacks[msg_id] = callback

        message = {
            "method": method,
            "param": param,
            "id": msg_id,
        }
        raw_msg = json.dumps(message)

        # Track for resubscription using param as channel identifier
        channels = [f"{method}:{json.dumps(param, sort_keys=True)}"]
        self._manager.track_subscription(
            group=group,
            channels=channels,
            subscribe_msg=raw_msg,
        )

        await self._manager.send(message)
        logger.info("Sent subscription: %s (%s)", method, param)

    async def subscribe_ticker(
        self,
        symbol: str,
        callback: MessageCallback,
    ) -> None:
        """Subscribe to ticker updates for a futures contract.

        Args:
            symbol: Contract symbol, e.g. 'BTC_USDT'.
            callback: Async callback with ticker data.
        """
        await self._subscribe_channel(
            method="sub.ticker",
            param={"symbol": symbol},
            callback=callback,
            group=f"ticker_{symbol}",
        )

    async def subscribe_depth(
        self,
        symbol: str,
        callback: MessageCallback,
    ) -> None:
        """Subscribe to order book (depth) updates.

        Args:
            symbol: Contract symbol.
            callback: Async callback with depth data.
        """
        await self._subscribe_channel(
            method="sub.depth",
            param={"symbol": symbol},
            callback=callback,
            group=f"depth_{symbol}",
        )

    async def subscribe_deals(
        self,
        symbol: str,
        callback: MessageCallback,
    ) -> None:
        """Subscribe to recent deal/trade updates.

        Args:
            symbol: Contract symbol.
            callback: Async callback with deal data.
        """
        await self._subscribe_channel(
            method="sub.deal",
            param={"symbol": symbol},
            callback=callback,
            group=f"deals_{symbol}",
        )

    async def subscribe_kline(
        self,
        symbol: str,
        interval: str,
        callback: MessageCallback,
    ) -> None:
        """Subscribe to kline (candlestick) updates.

        Args:
            symbol: Contract symbol.
            interval: Kline interval, e.g. 'Min1', 'Min5', 'Min15',
                'Min30', 'Min60', 'Hour4', 'Hour8', 'Day1', 'Week1', 'Month1'.
            callback: Async callback with kline data.
        """
        await self._subscribe_channel(
            method="sub.kline",
            param={"symbol": symbol, "interval": interval},
            callback=callback,
            group=f"kline_{symbol}_{interval}",
        )

    async def subscribe_funding_rate(
        self,
        symbol: str,
        callback: MessageCallback,
    ) -> None:
        """Subscribe to funding rate updates.

        Args:
            symbol: Contract symbol.
            callback: Async callback with funding rate data.
        """
        await self._subscribe_channel(
            method="sub.funding_rate",
            param={"symbol": symbol},
            callback=callback,
            group=f"funding_rate_{symbol}",
        )

    async def subscribe_account_asset(self, callback: MessageCallback) -> None:
        """Subscribe to private asset updates.

        Requires authentication. Channel: push.personal.asset

        Args:
            callback: Async callback with asset update data.
        """
        if not self._logged_in:
            await self._login()

        await self._subscribe_channel(
            method="sub.personal.asset",
            param={},
            callback=callback,
            group="personal_asset",
        )

    async def subscribe_account_order(self, callback: MessageCallback) -> None:
        """Subscribe to private order updates.

        Requires authentication. Channel: push.personal.order

        Args:
            callback: Async callback with order update data.
        """
        if not self._logged_in:
            await self._login()

        await self._subscribe_channel(
            method="sub.personal.order",
            param={},
            callback=callback,
            group="personal_order",
        )

    async def subscribe_account_deal(self, callback: MessageCallback) -> None:
        """Subscribe to private order deal (fill) updates.

        Requires authentication. Channel: push.personal.order.deal

        Args:
            callback: Async callback with deal update data.
        """
        if not self._logged_in:
            await self._login()

        await self._subscribe_channel(
            method="sub.personal.order.deal",
            param={},
            callback=callback,
            group="personal_order_deal",
        )
