"""
Spot WebSocket client for MEXC API.

Connects to wss://wbs-api.mexc.com/ws for spot market data and user stream.
Uses the `websockets` library with automatic reconnection and heartbeat.
"""

import asyncio
import json
import logging
from typing import Any, Callable, Coroutine, Dict, List, Optional

from mexc.core.client import HttpClient, MEXCClient
from mexc.core.config import MEXCConfig
from mexc.core.exceptions import WebSocketError
from mexc.websocket.manager import WebSocketManager, MessageCallback

logger = logging.getLogger(__name__)


class SpotWebSocket:
    """Async spot WebSocket client for MEXC.

    Provides real-time spot market data streams and user data stream.

    Usage:
        from mexc.core.client import MEXCClient

        async with MEXCClient(api_key="...", secret_key="...") as client:
            ws = SpotWebSocket(client.spot_http, client._config)

            async def on_kline(data):
                print(data)

            await ws.connect()
            await ws.subscribe(
                ["spot@public.kline.v3.api.pb@BTCUSDT@Min1"],
                on_kline,
            )

            # ... later
            await ws.disconnect()
    """

    def __init__(
        self,
        spot_http: HttpClient,
        config: MEXCConfig,
    ) -> None:
        self._http = spot_http
        self._config = config
        self._url = config.effective_spot_ws_url

        self._manager = WebSocketManager(
            url=self._url,
            ping_interval=20.0,
            ping_timeout=30.0,
            reconnect_delay=config.retry_delay,
            max_reconnect_delay=60.0,
        )

        self._sub_id_counter = 0
        self._callbacks: Dict[int, MessageCallback] = {}
        self._listen_key: Optional[str] = None
        self._listen_key_task: Optional[asyncio.Task] = None

        self._manager.on_message(self._on_message)

    async def _on_message(self, data: Dict[str, Any]) -> None:
        """Dispatch incoming messages to registered callbacks."""
        # Handle subscription/unsubscription confirmations
        if "id" in data and ("result" in data or "code" in data):
            logger.debug("Subscription response: %s", data)
            return

        # Route data messages to all registered callbacks
        for callback in list(self._callbacks.values()):
            try:
                await callback(data)
            except Exception as exc:
                logger.error("Error in callback: %s", exc)

    @property
    def connected(self) -> bool:
        """Whether the WebSocket is connected."""
        return self._manager.connected

    async def connect(self) -> None:
        """Connect to the spot WebSocket."""
        await self._manager.connect()

    async def disconnect(self) -> None:
        """Disconnect from the spot WebSocket and stop listen key renewal."""
        if self._listen_key_task:
            self._listen_key_task.cancel()
            try:
                await self._listen_key_task
            except asyncio.CancelledError:
                pass
            self._listen_key_task = None
        await self._manager.disconnect()

    async def subscribe(
        self,
        channels: List[str],
        callback: MessageCallback,
    ) -> None:
        """Subscribe to one or more channels.

        Args:
            channels: List of channel names, e.g.
                ['spot@public.kline.v3.api.pb@BTCUSDT@Min1']
            callback: Async function called with each message dict.

        The subscription format sent is:
            {"method": "SUBSCRIPTION", "params": [...], "id": N}
        """
        self._sub_id_counter += 1
        sub_id = self._sub_id_counter

        self._callbacks[sub_id] = callback

        message = {
            "method": "SUBSCRIPTION",
            "params": channels,
            "id": sub_id,
        }
        raw_msg = json.dumps(message)

        self._manager.track_subscription(
            group=str(sub_id),
            channels=channels,
            subscribe_msg=raw_msg,
        )

        await self._manager.send(message)
        logger.info("Subscribed to channels: %s (id=%d)", channels, sub_id)

    async def unsubscribe(self, channels: List[str]) -> None:
        """Unsubscribe from one or more channels.

        Args:
            channels: List of channel names to unsubscribe from.
        """
        self._sub_id_counter += 1
        sub_id = self._sub_id_counter

        # Remove from tracking and callbacks for matching groups
        groups_to_remove: List[str] = []
        for group, tracked in self._manager._tracked_channels.items():
            if tracked & set(channels):
                tracked -= set(channels)
                if not tracked:
                    groups_to_remove.append(group)

        for group in groups_to_remove:
            self._manager.untrack_subscription(group)
            if int(group) in self._callbacks:
                del self._callbacks[int(group)]

        message = {
            "method": "UNSUBSCRIPTION",
            "params": channels,
            "id": sub_id,
        }
        await self._manager.send(message)
        logger.info("Unsubscribed from channels: %s (id=%d)", channels, sub_id)

    async def start_user_stream(self, callback: MessageCallback) -> None:
        """Start the user data stream.

        Creates a listen key via REST API, subscribes to the user stream,
        and automatically renews the listen key every 30 minutes.

        Args:
            callback: Async function called with each user data message.
        """
        # Create listen key via REST
        self._listen_key = await self._create_listen_key()

        # Subscribe to user stream
        user_channel = f"spot@private.account.v3.api.pb@{self._listen_key}"
        await self.subscribe([user_channel], callback)

        # Start keep-alive task (renew every 30 minutes)
        self._listen_key_task = asyncio.create_task(
            self._renew_listen_key_loop()
        )

    async def _create_listen_key(self) -> str:
        """Create a new listen key for user data stream.

        Returns:
            The listen key string.

        Raises:
            WebSocketError: If listen key creation fails.
        """
        result = await self._http.post(
            "/api/v3/userDataStream", data={}, signed=True
        )

        if isinstance(result, dict):
            listen_key = result.get("listenKey")
            if listen_key:
                logger.info("Created listen key")
                return listen_key

        raise WebSocketError(message=f"Failed to create listen key: {result}")

    async def _renew_listen_key(self) -> None:
        """Renew (keep-alive) the listen key."""
        if not self._listen_key:
            return
        try:
            params = {"listenKey": self._listen_key}
            await self._http.put(
                "/api/v3/userDataStream", data=params, signed=True
            )
            logger.debug("Renewed listen key")
        except Exception as exc:
            logger.error("Failed to renew listen key: %s", exc)
            # Try creating a new one
            try:
                self._listen_key = await self._create_listen_key()
            except Exception as create_exc:
                logger.error("Failed to create new listen key: %s", create_exc)

    async def _renew_listen_key_loop(self) -> None:
        """Periodically renew the listen key (every 30 minutes)."""
        while True:
            await asyncio.sleep(30 * 60)  # 30 minutes
            await self._renew_listen_key()
