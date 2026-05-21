"""
Futures Market Data endpoints for mexc-python SDK.

The MEXC Futures API wraps every response in an envelope::

    {"success": bool, "code": int, "data": ..., "message": str}

This module automatically unwraps the ``data`` field so callers
receive the useful payload directly.  If ``success`` is ``False`` a
:class:`mexc.core.exceptions.MEXCError` (or a subclass) should be raised
by the HTTP client.
"""

from typing import Any, Dict, List, Optional, Union


class FuturesMarketData:
    """Async wrapper around MEXC Futures (contract) market-data REST endpoints.

    Parameters
    ----------
    client : object
        HTTP client exposing an async ``futures_request(method, path, params,
        signed)`` method.  The client is expected to handle serialisation,
        rate-limiting, and error-mapping transparently.
    """

    BASE_PATH = "/api/v1/contract"

    def __init__(self, client):
        self._client = client

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _url(self, endpoint: str) -> str:
        return f"{self.BASE_PATH}/{endpoint}"

    @staticmethod
    def _clean(params: dict) -> dict:
        """Remove ``None`` values so they aren't sent as query params."""
        return {k: v for k, v in params.items() if v is not None}

    def _unwrap(self, resp: Any) -> Any:
        """Extract ``data`` from the standard futures response envelope.

        Falls through to the raw response if the envelope is absent (e.g.
        the client already unwrapped it).
        """
        if isinstance(resp, dict) and "data" in resp:
            return resp["data"]
        return resp

    # ------------------------------------------------------------------
    # Public endpoints (unsigned)
    # ------------------------------------------------------------------

    async def ping(self) -> Any:
        """Test connectivity to the Futures REST API.

        Returns the unwrapped ``data`` payload on success.
        """
        resp = await self._client.futures_request("GET", self._url("ping"))
        return self._unwrap(resp)

    async def contract_detail(
        self,
        symbol: Optional[str] = None,
    ) -> Any:
        """Get contract detail information.

        Parameters
        ----------
        symbol : str, optional
            Contract symbol, e.g. ``"BTC_USDT"``.  If omitted, details for
            **all** contracts are returned.
        """
        params = self._clean({"symbol": symbol})
        resp = await self._client.futures_request(
            "GET", self._url("detail"), params=params,
        )
        return self._unwrap(resp)

    async def support_currencies(self) -> Any:
        """Get the list of currencies supported by the futures engine."""
        resp = await self._client.futures_request(
            "GET", self._url("support_currencies"),
        )
        return self._unwrap(resp)

    async def depth(
        self,
        symbol: str,
        limit: Optional[int] = None,
    ) -> Any:
        """Get order-book depth for a futures contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        limit : int, optional
            Number of depth levels to return.
        """
        params = self._clean({"limit": limit})
        resp = await self._client.futures_request(
            "GET", self._url(f"depth/{symbol}"), params=params,
        )
        return self._unwrap(resp)

    async def index_price(self, symbol: str) -> Any:
        """Get the composite index price for a contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        """
        resp = await self._client.futures_request(
            "GET", self._url(f"index_price/{symbol}"),
        )
        return self._unwrap(resp)

    async def fair_price(self, symbol: str) -> Any:
        """Get the fair / mark price for a contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        """
        resp = await self._client.futures_request(
            "GET", self._url(f"fair_price/{symbol}"),
        )
        return self._unwrap(resp)

    async def funding_rate(self, symbol: str) -> Any:
        """Get the current funding rate for a contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        """
        resp = await self._client.futures_request(
            "GET", self._url(f"funding_rate/{symbol}"),
        )
        return self._unwrap(resp)

    async def funding_rate_history(
        self,
        symbol: str,
        page_num: int = 1,
        page_size: int = 20,
    ) -> Any:
        """Get historical funding-rate records for a contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        page_num : int
            Page number (1-indexed).
        page_size : int
            Records per page.
        """
        params = {
            "symbol": symbol,
            "page_num": page_num,
            "page_size": page_size,
        }
        resp = await self._client.futures_request(
            "GET", self._url("funding_rate/history"), params=params,
        )
        return self._unwrap(resp)

    async def kline(
        self,
        symbol: str,
        interval: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> Any:
        """Get kline / candlestick data for a futures contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        interval : str
            Kline interval (e.g. ``"1m"``, ``"5m"``, ``"1h"``, ``"1d"``).
        start_time : int, optional
            Millisecond timestamp for the start of the window.
        end_time : int, optional
            Millisecond timestamp for the end of the window.
        """
        params = self._clean({
            "interval": interval,
            "start_time": start_time,
            "end_time": end_time,
        })
        resp = await self._client.futures_request(
            "GET", self._url(f"kline/{symbol}"), params=params,
        )
        return self._unwrap(resp)

    async def deals(
        self,
        symbol: str,
        limit: Optional[int] = None,
    ) -> Any:
        """Get recent fills / deals for a futures contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        limit : int, optional
            Max number of deals to return.
        """
        params = self._clean({"limit": limit})
        resp = await self._client.futures_request(
            "GET", self._url(f"deals/{symbol}"), params=params,
        )
        return self._unwrap(resp)

    async def ticker(
        self,
        symbol: Optional[str] = None,
    ) -> Any:
        """Get ticker data for futures contracts.

        Parameters
        ----------
        symbol : str, optional
            Contract symbol, e.g. ``"BTC_USDT"``.  If omitted, tickers for
            **all** contracts are returned.
        """
        params = self._clean({"symbol": symbol})
        resp = await self._client.futures_request(
            "GET", self._url("ticker"), params=params,
        )
        return self._unwrap(resp)
