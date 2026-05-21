"""
WebSocket connection manager for MEXC SDK.

Provides reconnection, heartbeat (ping/pong), and subscription tracking.
Uses the `websockets` library for WebSocket connections.
"""

import asyncio
import json
import logging
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional, Set

import websockets
from websockets.asyncio.client import ClientConnection

from mexc.core.exceptions import WebSocketError

logger = logging.getLogger(__name__)

# Type alias for message callbacks
MessageCallback = Callable[[Dict[str, Any]], Coroutine[Any, Any, None]]


class WebSocketManager:
    """Manages a WebSocket connection with auto-reconnect and heartbeat.

    Features:
    - Automatic reconnection with exponential backoff
    - Periodic ping for keep-alive
    - Subscription tracking and automatic resubscription after reconnect
    - Clean shutdown

    Usage:
        manager = WebSocketManager("wss://wbs-api.mexc.com/ws")
        manager.on_message(my_callback)
        await manager.connect()
        # ... later
        await manager.disconnect()
    """

    def __init__(
        self,
        url: str,
        ping_interval: float = 20.0,
        ping_timeout: float = 30.0,
        reconnect_delay: float = 1.0,
        max_reconnect_delay: float = 60.0,
    ) -> None:
        self._url = url
        self._ping_interval = ping_interval
        self._ping_timeout = ping_timeout
        self._reconnect_delay = reconnect_delay
        self._max_reconnect_delay = max_reconnect_delay

        self._ws: Optional[ClientConnection] = None
        self._connected = False
        self._running = False
        # Subscriptions: group -> list of raw JSON subscribe messages to replay
        self._subscription_messages: Dict[str, List[str]] = {}
        # Channel tracking: group -> set of channel names
        self._tracked_channels: Dict[str, Set[str]] = {}

        # Tasks
        self._connect_task: Optional[asyncio.Task] = None
        self._recv_task: Optional[asyncio.Task] = None
        self._ping_task: Optional[asyncio.Task] = None

        # Callbacks
        self._message_callback: Optional[MessageCallback] = None
        self._on_connect_callback: Optional[Callable[[], Coroutine[Any, Any, None]]] = None
        self._on_disconnect_callback: Optional[Callable[[], Coroutine[Any, Any, None]]] = None

        # Reconnect state
        self._current_reconnect_delay = reconnect_delay

    @property
    def connected(self) -> bool:
        """Whether the WebSocket is currently connected."""
        return self._connected

    def on_message(self, callback: MessageCallback) -> None:
        """Set the message callback for incoming data."""
        self._message_callback = callback

    def on_connect(self, callback: Callable[[], Coroutine[Any, Any, None]]) -> None:
        """Set a callback to invoke on (re)connection."""
        self._on_connect_callback = callback

    def on_disconnect(self, callback: Callable[[], Coroutine[Any, Any, None]]) -> None:
        """Set a callback to invoke on disconnection."""
        self._on_disconnect_callback = callback

    async def connect(self) -> None:
        """Connect to the WebSocket and start the receive and ping loops.

        This starts a background connection loop with automatic reconnection.
        Returns immediately after starting the loop.
        """
        if self._running:
            return
        self._running = True
        self._current_reconnect_delay = self._reconnect_delay
        self._connect_task = asyncio.create_task(self._connect_loop())

    async def _connect_loop(self) -> None:
        """Main connection loop with reconnection logic."""
        while self._running:
            try:
                logger.info("Connecting to %s", self._url)
                async with websockets.connect(
                    self._url,
                    ping_interval=self._ping_interval,
                    ping_timeout=self._ping_timeout,
                ) as ws:
                    self._ws = ws
                    self._connected = True
                    self._current_reconnect_delay = self._reconnect_delay
                    logger.info("Connected to %s", self._url)

                    if self._on_connect_callback:
                        await self._on_connect_callback()

                    # Resubscribe to all tracked channels
                    await self._resubscribe()

                    # Start recv and ping tasks
                    self._recv_task = asyncio.create_task(self._recv_loop())
                    self._ping_task = asyncio.create_task(self._ping_loop())

                    # Wait for recv to finish (means disconnect)
                    await self._recv_task

            except (
                websockets.exceptions.ConnectionClosed,
                websockets.exceptions.InvalidHandshake,
                websockets.exceptions.WebSocketException,
                OSError,
            ) as exc:
                logger.warning("WebSocket disconnected: %s", exc)
            except Exception as exc:
                logger.error("Unexpected error in WebSocket: %s", exc)

            # Clean up after disconnect
            self._connected = False
            self._ws = None
            await self._cancel_tasks()

            if self._on_disconnect_callback:
                try:
                    await self._on_disconnect_callback()
                except Exception as exc:
                    logger.error("Error in disconnect callback: %s", exc)

            if not self._running:
                break

            # Exponential backoff
            delay = self._current_reconnect_delay
            self._current_reconnect_delay = min(
                self._current_reconnect_delay * 2,
                self._max_reconnect_delay,
            )
            logger.info("Reconnecting in %.1fs", delay)
            await asyncio.sleep(delay)

    async def _recv_loop(self) -> None:
        """Continuously receive messages from the WebSocket."""
        if self._ws is None:
            return

        try:
            async for raw_message in self._ws:
                try:
                    data = json.loads(raw_message)
                except (json.JSONDecodeError, TypeError):
                    data = {"raw": raw_message}

                if self._message_callback:
                    try:
                        await self._message_callback(data)
                    except Exception as exc:
                        logger.error("Error in message callback: %s", exc)
        except websockets.exceptions.ConnectionClosed:
            pass

    async def _ping_loop(self) -> None:
        """Send periodic application-level pings to keep the connection alive.

        This supplements the websockets library's built-in ping.
        """
        while self._connected and self._ws is not None:
            try:
                await asyncio.sleep(self._ping_interval)
                if self._ws is not None and self._connected:
                    await self._ws.ping()
            except (
                websockets.exceptions.ConnectionClosed,
                asyncio.CancelledError,
            ):
                break
            except Exception as exc:
                logger.error("Ping error: %s", exc)
                break

    async def _cancel_tasks(self) -> None:
        """Cancel running recv and ping tasks."""
        for task in (self._recv_task, self._ping_task):
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        self._recv_task = None
        self._ping_task = None

    async def _resubscribe(self) -> None:
        """Re-send all tracked subscription messages after reconnect."""
        all_messages: List[str] = []
        for messages in self._subscription_messages.values():
            all_messages.extend(messages)

        if all_messages and self._ws is not None:
            for msg in all_messages:
                await self._ws.send(msg)
            logger.info("Resubscribed with %d messages", len(all_messages))

    def track_subscription(self, group: str, channels: List[str], subscribe_msg: str) -> None:
        """Track a subscription for automatic resubscription after reconnect.

        Args:
            group: Subscription group identifier.
            channels: List of channel names being subscribed to.
            subscribe_msg: The raw JSON message to replay on reconnect.
        """
        if group not in self._tracked_channels:
            self._tracked_channels[group] = set()
            self._subscription_messages[group] = []
        self._tracked_channels[group].update(channels)
        self._subscription_messages[group].append(subscribe_msg)

    def untrack_subscription(self, group: str) -> None:
        """Remove tracked channels for a subscription group.

        Args:
            group: Subscription group identifier.
        """
        self._tracked_channels.pop(group, None)
        self._subscription_messages.pop(group, None)

    async def send(self, message: Dict[str, Any]) -> None:
        """Send a JSON message through the WebSocket.

        Args:
            message: Dict to be JSON-serialized and sent.

        Raises:
            WebSocketError: If not connected.
        """
        if self._ws is None or not self._connected:
            raise WebSocketError(message="WebSocket is not connected")

        await self._ws.send(json.dumps(message))

    async def disconnect(self) -> None:
        """Disconnect and stop the WebSocket."""
        self._running = False
        await self._cancel_tasks()

        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None

        if self._connect_task and not self._connect_task.done():
            self._connect_task.cancel()
            try:
                await self._connect_task
            except asyncio.CancelledError:
                pass
        self._connect_task = None

        self._connected = False
        logger.info("WebSocket disconnected")
