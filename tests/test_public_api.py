"""Tests for mexc-python SDK — public endpoints (no auth required)."""

import asyncio
import pytest

from mexc import MEXCClient, MEXCConfig
from mexc.core.exceptions import MEXCError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    """Create an unauthenticated client for public API tests."""
    return MEXCClient(api_key="", secret_key="")


# ---------------------------------------------------------------------------
# Spot Market Data
# ---------------------------------------------------------------------------

class TestSpotMarket:
    """Test Spot market data endpoints against live API."""

    @pytest.mark.asyncio
    async def test_ping(self, client):
        result = await client.spot_request("GET", "/api/v3/ping")
        assert result == {}

    @pytest.mark.asyncio
    async def test_server_time(self, client):
        result = await client.spot_request("GET", "/api/v3/time")
        assert "serverTime" in result
        assert isinstance(result["serverTime"], int)

    @pytest.mark.asyncio
    async def test_exchange_info(self, client):
        result = await client.spot_request("GET", "/api/v3/exchangeInfo")
        assert "symbols" in result
        assert len(result["symbols"]) > 0

    @pytest.mark.asyncio
    async def test_ticker_price(self, client):
        result = await client.spot_request(
            "GET", "/api/v3/ticker/price", params={"symbol": "BTCUSDT"}, signed=False
        )
        assert result["symbol"] == "BTCUSDT"
        assert float(result["price"]) > 0

    @pytest.mark.asyncio
    async def test_depth(self, client):
        result = await client.spot_request(
            "GET", "/api/v3/depth",
            params={"symbol": "BTCUSDT", "limit": 5},
            signed=False,
        )
        assert "bids" in result
        assert "asks" in result
        assert len(result["bids"]) > 0

    @pytest.mark.asyncio
    async def test_klines(self, client):
        result = await client.spot_request(
            "GET", "/api/v3/klines",
            params={"symbol": "BTCUSDT", "interval": "1d", "limit": 3},
            signed=False,
        )
        assert isinstance(result, list)
        assert len(result) <= 3
        # Each kline is a list of 12 elements
        assert len(result[0]) >= 7  # MEXC returns 7-12 elements per kline


# ---------------------------------------------------------------------------
# Futures Market Data
# ---------------------------------------------------------------------------

class TestFuturesMarket:
    """Test Futures market data endpoints against live API."""

    @pytest.mark.asyncio
    async def test_ping(self, client):
        result = await client.futures_request("GET", "/api/v1/contract/ping")
        assert result["success"] is True or result.get("code") == 0

    @pytest.mark.asyncio
    async def test_contract_detail(self, client):
        result = await client.futures_request(
            "GET", "/api/v1/contract/detail", params={"symbol": "BTC_USDT"}
        )
        assert result["success"] is True or result.get("code") == 0

    @pytest.mark.asyncio
    async def test_ticker(self, client):
        result = await client.futures_request(
            "GET", "/api/v1/contract/ticker", params={"symbol": "BTC_USDT"}
        )
        assert result["success"] is True or result.get("code") == 0


# ---------------------------------------------------------------------------
# Module-level API Tests
# ---------------------------------------------------------------------------

class TestMarketModule:
    """Test the MarketDataAPI convenience layer."""

    @pytest.mark.asyncio
    async def test_spot_ticker_price(self, client):
        price = await client.market.spot.ticker_price(symbol="BTCUSDT")
        assert price["symbol"] == "BTCUSDT"
        assert float(price["price"]) > 0

    @pytest.mark.asyncio
    async def test_futures_ticker(self, client):
        ticker = await client.market.futures.ticker(symbol="BTC_USDT")
        # Should be unwrapped data
        assert isinstance(ticker, (dict, list))


# ---------------------------------------------------------------------------
# Client lifecycle
# ---------------------------------------------------------------------------

class TestClientLifecycle:
    """Test client creation and cleanup."""

    def test_create_with_config(self):
        config = MEXCConfig(api_key="test", secret_key="test", demo=True)
        c = MEXCClient(config=config)
        assert c._config.demo is True
        assert "sandbox" in c._config.effective_spot_base_url

    def test_lazy_properties(self):
        c = MEXCClient(api_key="test", secret_key="test")
        assert c.market is not None
        assert c.trade is not None
        assert c.account is not None
        # Same object on second access
        assert c.market is c.market

    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with MEXCClient(api_key="test", secret_key="test") as c:
            assert c is not None
