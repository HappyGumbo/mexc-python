# mexc-python

Async Python SDK for [MEXC Exchange](https://www.mexc.com/) — Spot & Futures REST APIs + WebSocket.

## Features

- **Spot API**: 30+ endpoints (market data, trading, account, user data stream)
- **Futures API**: 80+ endpoints (876 USDT-M perpetual contracts)
- **WebSocket**: Real-time spot & futures streams with auto-reconnect
- **Dual Auth**: Spot (Binance V3 compatible) + Futures auth systems
- **Async**: Built on aiohttp + websockets
- **Type-hinted**: Full type annotations throughout
- **Demo/Live**: Switch between demo and live trading

## Installation

```bash
pip install mexc-python
```

## Quick Start

```python
import asyncio
from mexc import MEXCClient

async def main():
    async with MEXCClient(api_key="...", secret_key="...") as client:
        # Market data (no auth required)
        price = await client.market.spot.ticker_price(symbol="BTCUSDT")
        print(f"BTC/USDT: {price['price']}")

        # Place a spot order
        order = await client.trade.spot.create_order(
            symbol="BTCUSDT",
            side="BUY",
            type="LIMIT",
            quantity=0.001,
            price=30000,
            time_in_force="GTC",
        )

        # Check account
        balances = await client.account.spot.account_info()

        # Futures market data
        ticker = await client.market.futures.ticker(symbol="BTC_USDT")

        # Place a futures order
        futures_order = await client.trade.futures.create_order(
            symbol="BTC_USDT",
            price=77000,
            vol=1,
            leverage=10,
            side=1,  # OPEN_LONG
            type=1,  # LIMIT
            open_type=1,  # CROSS
        )

asyncio.run(main())
```

## WebSocket

```python
import asyncio
from mexc import MEXCClient

async def main():
    async with MEXCClient(api_key="...", secret_key="...") as client:
        ws = client.ws

        # Connect
        await ws.spot.connect()
        await ws.futures.connect()

        # Subscribe to spot kline
        async def on_kline(data):
            print(f"Kline: {data}")

        await ws.spot.subscribe(
            ["spot@public.kline.v3.api.pb@BTCUSDT@Min1"],
            on_kline,
        )

        # Subscribe to futures depth
        async def on_depth(data):
            print(f"Depth: {data}")

        await ws.futures.subscribe_depth("BTC_USDT", on_depth)

        # Keep running
        await asyncio.sleep(60)

        # Cleanup
        await ws.disconnect_all()

asyncio.run(main())
```

## Configuration

### Environment Variables

```bash
export MEXC_API_KEY="your_api_key"
export MEXC_SECRET_KEY="your_secret_key"
```

### Demo Mode

```python
client = MEXCClient(api_key="...", secret_key="...", demo=True)
```

### Custom Config

```python
from mexc import MEXCConfig, MEXCClient

config = MEXCConfig(
    api_key="...",
    secret_key="...",
    demo=False,
    timeout=30,
    max_retries=3,
    rate_limit=20,
)
client = MEXCClient(config=config)
```

## API Reference

### Client Properties

| Property | Description |
|----------|-------------|
| `client.market` | Market data API (spot + futures) |
| `client.trade` | Trading API (spot + futures) |
| `client.account` | Account API (spot + futures) |
| `client.ws` | WebSocket API (spot + futures) |

### Market Data

#### Spot
- `client.market.spot.ping()` — Test connectivity
- `client.market.spot.server_time()` — Server timestamp
- `client.market.spot.exchange_info(symbol?)` — Exchange rules
- `client.market.spot.depth(symbol, limit?)` — Order book
- `client.market.spot.trades(symbol, limit?)` — Recent trades
- `client.market.spot.klines(symbol, interval, ...)` — Kline data
- `client.market.spot.ticker_price(symbol?)` — Price ticker
- `client.market.spot.ticker_24h(symbol?)` — 24h stats
- `client.market.spot.book_ticker(symbol?)` — Best bid/ask

#### Futures
- `client.market.futures.ping()` — Test connectivity
- `client.market.futures.contract_detail(symbol?)` — Contract specs
- `client.market.futures.depth(symbol, limit?)` — Order book
- `client.market.futures.index_price(symbol)` — Index price
- `client.market.futures.fair_price(symbol)` — Mark price
- `client.market.futures.funding_rate(symbol)` — Funding rate
- `client.market.futures.ticker(symbol?)` — Ticker data

### Trading

#### Spot
- `client.trade.spot.create_order(...)` — Place order
- `client.trade.spot.test_order(...)` — Validate order
- `client.trade.spot.batch_orders(...)` — Batch orders
- `client.trade.spot.cancel_order(...)` — Cancel order
- `client.trade.spot.cancel_open_orders(symbol)` — Cancel all
- `client.trade.spot.get_order(...)` — Query order
- `client.trade.spot.open_orders(symbol?)` — Open orders
- `client.trade.spot.all_orders(symbol, ...)` — Order history

#### Futures
- `client.trade.futures.create_order(...)` — Place order
- `client.trade.futures.cancel_order(...)` — Cancel order
- `client.trade.futures.cancel_all_orders(symbol)` — Cancel all
- `client.trade.futures.open_orders(symbol)` — Open orders
- `client.trade.futures.history_orders(symbol, ...)` — History
- `client.trade.futures.change_leverage(...)` — Change leverage

### Account

#### Spot
- `client.account.spot.account_info()` — Balances
- `client.account.spot.uid()` — User ID
- `client.account.spot.kyc_status()` — KYC status
- `client.account.spot.my_trades(symbol, ...)` — Trade history

#### Futures
- `client.account.futures.assets(symbol?)` — Account assets
- `client.account.futures.risk_limit(symbol)` — Risk limits
- `client.account.futures.fee_rate(symbol)` — Fee rates

## Error Handling

```python
from mexc import MEXCError, AuthenticationError, RateLimitError, OrderError

try:
    order = await client.trade.spot.create_order(...)
except OrderError as e:
    print(f"Order failed: {e.message}")
except RateLimitError as e:
    print(f"Rate limited, retry after: {e.retry_after}s")
except AuthenticationError as e:
    print(f"Auth failed: {e.message}")
except MEXCError as e:
    print(f"API error: {e.message}")
```

## Symbol Formats

- **Spot**: No separator — `BTCUSDT`, `ETHUSDT`
- **Futures**: Underscore — `BTC_USDT`, `ETH_USDT`

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
