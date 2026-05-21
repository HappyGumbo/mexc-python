"""
Spot Market Data endpoints for mexc-python SDK.

All methods are async and return the raw JSON response dict from the
MEXC Spot API (``/api/v3/…`` routes).  Requests are unsigned (public).
"""

from typing import Any, Dict, List, Optional, Union


_VALID_KLINE_INTERVALS = {
    "1m", "5m", "15m", "30m", "1h", "4h", "8h", "1d", "1w", "1M",
}


class SpotMarketData:
    """Async wrapper around MEXC Spot market-data REST endpoints.

    Parameters
    ----------
    client : object
        HTTP client exposing an async ``spot_request(method, path, params,
        signed)`` method.  The client is expected to handle serialisation,
        rate-limiting, and error-mapping transparently.
    """

    BASE_PATH = "/api/v3"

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

    # ------------------------------------------------------------------
    # Public endpoints
    # ------------------------------------------------------------------

    async def ping(self) -> Dict[str, Any]:
        """Test connectivity to the REST API.

        Returns ``{}`` on success.
        """
        return await self._client.spot_request("GET", self._url("ping"))

    async def server_time(self) -> Dict[str, Any]:
        """Get the MEXC server timestamp.

        Returns something like ``{"serverTime": 1700000000000}``.
        """
        return await self._client.spot_request("GET", self._url("time"))

    async def exchange_info(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Get current exchange trading rules and symbol information.

        Parameters
        ----------
        symbol : str, optional
            If provided, the response is filtered to a single trading pair.
        """
        params = self._clean({"symbol": symbol})
        return await self._client.spot_request("GET", self._url("exchangeInfo"), params=params)

    async def depth(
        self,
        symbol: str,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Get the order book depth for *symbol*.

        Parameters
        ----------
        symbol : str
            Trading pair, e.g. ``"BTCUSDT"``.
        limit : int, optional
            Number of entries per side (valid: 5, 10, 20, 50, 100, 500, 1000).
        """
        params = self._clean({"symbol": symbol, "limit": limit})
        return await self._client.spot_request("GET", self._url("depth"), params=params)

    async def trades(
        self,
        symbol: str,
        limit: Optional[int] = None,
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """Get recent market trades for *symbol*.

        Parameters
        ----------
        symbol : str
            Trading pair.
        limit : int, optional
            Max number of trades to return (default 500, max 1000).
        """
        params = self._clean({"symbol": symbol, "limit": limit})
        return await self._client.spot_request("GET", self._url("trades"), params=params)

    async def agg_trades(
        self,
        symbol: str,
        limit: Optional[int] = None,
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """Get aggregated recent trades for *symbol*.

        Parameters
        ----------
        symbol : str
            Trading pair.
        limit : int, optional
            Max number of trades to return (default 20, max 1000).
        """
        params = self._clean({"symbol": symbol, "limit": limit})
        return await self._client.spot_request("GET", self._url("aggTrades"), params=params)

    async def klines(
        self,
        symbol: str,
        interval: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[List[Any]]:
        """Get kline / candlestick bars for *symbol*.

        Parameters
        ----------
        symbol : str
            Trading pair.
        interval : str
            Kline interval.  One of: ``1m``, ``5m``, ``15m``, ``30m``,
            ``1h``, ``4h``, ``8h``, ``1d``, ``1w``, ``1M``.
        start_time : int, optional
            Millisecond timestamp for the start of the window.
        end_time : int, optional
            Millisecond timestamp for the end of the window.
        limit : int, optional
            Max number of bars (default 500, max 1000).

        Returns
        -------
        list of list
            Each inner list represents a kline bar:
            ``[open_time, open, high, low, close, volume, close_time,
              quote_volume, trades, taker_buy_base, taker_buy_quote, ignore]``.
        """
        if interval not in _VALID_KLINE_INTERVALS:
            raise ValueError(
                f"Invalid interval '{interval}'. Must be one of: "
                f"{', '.join(sorted(_VALID_KLINE_INTERVALS))}"
            )
        params = self._clean({
            "symbol": symbol,
            "interval": interval,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit,
        })
        return await self._client.spot_request("GET", self._url("klines"), params=params)

    async def avg_price(self, symbol: str) -> Dict[str, Any]:
        """Get current average price for *symbol*.

        Returns something like ``{"mins": 5, "price": "42000.00"}``.
        """
        params = {"symbol": symbol}
        return await self._client.spot_request("GET", self._url("avgPrice"), params=params)

    async def ticker_24h(
        self,
        symbol: Optional[str] = None,
    ) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """Get 24-hour rolling window price-change statistics.

        Parameters
        ----------
        symbol : str, optional
            If omitted, statistics for **all** symbols are returned.
        """
        params = self._clean({"symbol": symbol})
        return await self._client.spot_request("GET", self._url("ticker/24hr"), params=params)

    async def ticker_price(
        self,
        symbol: Optional[str] = None,
    ) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """Get latest price for a symbol or all symbols.

        Parameters
        ----------
        symbol : str, optional
            If omitted, prices for **all** symbols are returned.
        """
        params = self._clean({"symbol": symbol})
        return await self._client.spot_request("GET", self._url("ticker/price"), params=params)

    async def book_ticker(
        self,
        symbol: Optional[str] = None,
    ) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """Get best price/quantity on the order book.

        Parameters
        ----------
        symbol : str, optional
            If omitted, book tickers for **all** symbols are returned.
        """
        params = self._clean({"symbol": symbol})
        return await self._client.spot_request("GET", self._url("ticker/bookTicker"), params=params)
