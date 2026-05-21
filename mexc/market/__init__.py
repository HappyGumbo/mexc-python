"""
Market Data module for mexc-python SDK.

Provides access to MEXC Spot and Futures market data APIs.
"""

from mexc.market.spot import SpotMarketData
from mexc.market.futures import FuturesMarketData


class MarketDataAPI:
    """Unified market data API aggregating spot and futures endpoints.

    Parameters
    ----------
    client : object
        An HTTP client instance that provides async ``get`` and ``post``
        methods and handles authentication automatically.
    """

    def __init__(self, client):
        self._client = client
        self.spot = SpotMarketData(client)
        self.futures = FuturesMarketData(client)

    # Convenience pass-throughs for spot endpoints

    async def ping(self):
        """Test connectivity to the Spot API."""
        return await self.spot.ping()

    async def server_time(self):
        """Get the MEXC server time (milliseconds)."""
        return await self.spot.server_time()

    async def exchange_info(self, symbol=None):
        """Get current exchange trading rules and symbol information."""
        return await self.spot.exchange_info(symbol=symbol)

    async def depth(self, symbol, limit=None):
        """Get the order book depth for a symbol."""
        return await self.spot.depth(symbol, limit=limit)

    async def trades(self, symbol, limit=None):
        """Get recent trades for a symbol."""
        return await self.spot.trades(symbol, limit=limit)

    async def agg_trades(self, symbol, limit=None):
        """Get aggregated recent trades for a symbol."""
        return await self.spot.agg_trades(symbol, limit=limit)

    async def klines(self, symbol, interval, start_time=None, end_time=None, limit=None):
        """Get kline/candlestick data for a symbol."""
        return await self.spot.klines(
            symbol, interval,
            start_time=start_time, end_time=end_time, limit=limit,
        )

    async def avg_price(self, symbol):
        """Get current average price for a symbol."""
        return await self.spot.avg_price(symbol)

    async def ticker_24h(self, symbol=None):
        """Get 24-hour rolling window price change statistics."""
        return await self.spot.ticker_24h(symbol=symbol)

    async def ticker_price(self, symbol=None):
        """Get latest price for all symbols or a specific one."""
        return await self.spot.ticker_price(symbol=symbol)

    async def book_ticker(self, symbol=None):
        """Get best price/qty on the order book for all or one symbol."""
        return await self.spot.book_ticker(symbol=symbol)


__all__ = ["MarketDataAPI", "SpotMarketData", "FuturesMarketData"]
