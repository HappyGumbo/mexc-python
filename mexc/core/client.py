"""
HTTP client for MEXC Exchange with async support, auto-retry, and rate limiting.
"""

import asyncio
import json
import logging
import time
from typing import Any, Dict, Optional, Union

import aiohttp

from mexc.core.auth import SpotAuth, FuturesAuth
from mexc.core.config import MEXCConfig
from mexc.core.exceptions import (
    AuthenticationError,
    MEXCError,
    NetworkError,
    OrderError,
    RateLimitError,
)
from mexc.core.utils import parse_response

logger = logging.getLogger("mexc")


class _RateLimiter:
    """Token-bucket rate limiter for client-side request throttling."""

    def __init__(self, rate: float = 20.0) -> None:
        self._rate = rate  # requests per second
        self._tokens = rate
        self._last = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until a request token is available."""
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last
            self._tokens = min(self._rate, self._tokens + elapsed * self._rate)
            self._last = now

            if self._tokens < 1.0:
                wait = (1.0 - self._tokens) / self._rate
                await asyncio.sleep(wait)
                self._tokens = 0.0
            else:
                self._tokens -= 1.0


class HttpClient:
    """Low-level async HTTP client for MEXC REST APIs.

    Handles request signing, rate limiting, retries, and error parsing.
    """

    def __init__(
        self,
        config: MEXCConfig,
        auth: Union[SpotAuth, FuturesAuth],
        base_url: Optional[str] = None,
    ) -> None:
        self._config = config
        self._auth = auth
        self._base_url = base_url or config.effective_spot_base_url
        self._rate_limiter = _RateLimiter(rate=config.rate_limit)
        self._session: Optional[aiohttp.ClientSession] = None

    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Lazily create and return the aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self._config.timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def close(self) -> None:
        """Close the underlying aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    async def request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Any:
        """Send an HTTP request with auto-retry and rate limiting.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE).
            path: API endpoint path (e.g. /api/v3/order).
            params: Query parameters.
            data: Request body (for POST/PUT).
            signed: Whether to sign the request.

        Returns:
            Parsed JSON response data.

        Raises:
            AuthenticationError: On auth failures.
            RateLimitError: When rate limited by the server.
            NetworkError: On connection/timeout errors.
            MEXCError: On other API errors.
        """
        method = method.upper()

        for attempt in range(self._config.max_retries + 1):
            await self._rate_limiter.acquire()

            try:
                return await self._do_request(method, path, params, data, signed)
            except RateLimitError as exc:
                if attempt < self._config.max_retries:
                    wait = exc.retry_after or (self._config.retry_delay * (2 ** attempt))
                    logger.warning("Rate limited, retrying in %.1fs (attempt %d)", wait, attempt + 1)
                    await asyncio.sleep(wait)
                    continue
                raise
            except NetworkError as exc:
                if attempt < self._config.max_retries:
                    wait = self._config.retry_delay * (2 ** attempt)
                    logger.warning("Network error: %s, retrying in %.1fs (attempt %d)", exc.message, wait, attempt + 1)
                    await asyncio.sleep(wait)
                    continue
                raise

        raise MEXCError(message="Max retries exceeded")

    async def _do_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]],
        data: Optional[Dict[str, Any]],
        signed: bool,
    ) -> Any:
        """Execute a single HTTP request attempt."""
        if signed:
            signed_req = self._auth.sign_request(method, path, params=params, data=data)
            headers = signed_req["headers"]
            params = signed_req["params"]
            data = signed_req["data"]
        else:
            headers = {}
            params = dict(params) if params else {}
            data = dict(data) if data else None

        url = self._base_url + path

        session = await self._ensure_session()

        try:
            async with session.request(
                method=method,
                url=url,
                headers=headers,
                params=params if method in ("GET", "DELETE") else None,
                json=data if method not in ("GET", "DELETE") else None,
            ) as resp:
                return await self._handle_response(resp)
        except aiohttp.ClientConnectionError as exc:
            raise NetworkError(message=f"Connection error: {exc}", original_error=exc)
        except aiohttp.ClientTimeout as exc:
            raise NetworkError(message=f"Request timeout: {exc}", original_error=exc)
        except aiohttp.ClientError as exc:
            raise NetworkError(message=f"HTTP client error: {exc}", original_error=exc)

    async def _handle_response(self, resp: aiohttp.ClientResponse) -> Any:
        """Parse the response and raise appropriate errors."""
        try:
            body = await resp.json(content_type=None)
        except (json.JSONDecodeError, aiohttp.ContentTypeError):
            text = await resp.text()
            body = {"code": resp.status, "msg": text}

        if resp.status == 429:
            retry_after = None
            ra_header = resp.headers.get("Retry-After")
            if ra_header:
                try:
                    retry_after = float(ra_header)
                except ValueError:
                    pass
            raise RateLimitError(
                message=str(body.get("msg", "Rate limit exceeded")),
                code=body.get("code", 429),
                retry_after=retry_after,
            )

        if resp.status == 401 or resp.status == 403:
            raise AuthenticationError(
                message=str(body.get("msg", "Authentication failed")),
                code=body.get("code", resp.status),
            )

        if resp.status >= 500:
            raise NetworkError(
                message=f"Server error ({resp.status}): {body}",
                code=resp.status,
            )

        # Business-level errors
        if isinstance(body, dict):
            code = body.get("code")
            if code is not None and code != 0 and code != 200:
                msg = body.get("msg", "Unknown error")
                if any(kw in str(msg).lower() for kw in ("order", "balance", "insufficient", "quantity")):
                    raise OrderError(message=str(msg), code=code)
                raise MEXCError(message=str(msg), code=code)

        return parse_response(body)

    # Convenience methods

    async def get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Any:
        """Send a GET request."""
        return await self.request("GET", path, params=params, signed=signed)

    async def post(
        self,
        path: str,
        data: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Any:
        """Send a POST request."""
        return await self.request("POST", path, data=data, signed=signed)

    async def put(
        self,
        path: str,
        data: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Any:
        """Send a PUT request."""
        return await self.request("PUT", path, data=data, signed=signed)

    async def delete(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Any:
        """Send a DELETE request."""
        return await self.request("DELETE", path, params=params, signed=signed)


class MEXCClient:
    """Main MEXC SDK client (python-okx pattern).

    Usage:
        async with MEXCClient(api_key="...", secret_key="...") as client:
            ticker = await client.market.spot.ticker_price(symbol="BTCUSDT")
            orders = await client.trade.spot.open_orders()

    The client exposes namespaced sub-APIs:
        - client.market   — MarketDataAPI (spot + futures market data)
        - client.trade    — TradeAPI (spot + futures trading)
        - client.account  — AccountAPI (spot + futures account)
        - client.ws       — MEXCWebSocket (spot + futures WebSocket)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        passphrase: Optional[str] = None,
        demo: bool = False,
        config: Optional[MEXCConfig] = None,
    ) -> None:
        if config is not None:
            self._config = config
        else:
            self._config = MEXCConfig(
                api_key=api_key or "",
                secret_key=secret_key or "",
                passphrase=passphrase,
                demo=demo,
            )

        # Auth instances
        self._spot_auth = SpotAuth(self._config.api_key, self._config.secret_key)
        self._futures_auth = FuturesAuth(self._config.api_key, self._config.secret_key)

        # HTTP clients
        self.spot_http = HttpClient(
            config=self._config,
            auth=self._spot_auth,
            base_url=self._config.effective_spot_base_url,
        )
        self.futures_http = HttpClient(
            config=self._config,
            auth=self._futures_auth,
            base_url=self._config.effective_futures_base_url,
        )

        # Sub-API placeholders (lazy init)
        self._market: Optional[Any] = None
        self._trade: Optional[Any] = None
        self._account: Optional[Any] = None
        self._ws: Optional[Any] = None

    # --- Properties for python-okx pattern ---

    @property
    def market(self):
        """Access market data endpoints (spot + futures)."""
        if self._market is None:
            from mexc.market import MarketDataAPI
            self._market = MarketDataAPI(self)
        return self._market

    @property
    def trade(self):
        """Access trading endpoints (spot + futures)."""
        if self._trade is None:
            from mexc.trade import TradeAPI
            self._trade = TradeAPI(self.spot_http, self.futures_http)
        return self._trade

    @property
    def account(self):
        """Access account endpoints (spot + futures)."""
        if self._account is None:
            from mexc.account import AccountAPI
            # AccountAPI takes a single client but needs spot + futures
            # We pass self so it can access both HTTP clients
            self._account = AccountAPI(self)
        return self._account

    @property
    def ws(self):
        """Access WebSocket connections."""
        if self._ws is None:
            from mexc.websocket import MEXCWebSocket
            self._ws = MEXCWebSocket(self)
        return self._ws

    # --- Convenience methods for sub-APIs that expect spot_request / futures_request ---

    async def spot_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Any:
        """Send a request through the Spot HTTP client."""
        return await self.spot_http.request(method, path, params=params, data=data, signed=signed)

    async def futures_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Any:
        """Send a request through the Futures HTTP client."""
        return await self.futures_http.request(method, path, params=params, data=data, signed=signed)

    # --- Context manager support ---

    async def __aenter__(self) -> "MEXCClient":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def close(self) -> None:
        """Close all HTTP sessions and WebSocket connections."""
        await self.spot_http.close()
        await self.futures_http.close()
        if self._ws is not None:
            await self._ws.disconnect_all()
