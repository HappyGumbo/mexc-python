"""
Futures (Contract) trade endpoints for MEXC API.

All methods are async and require authentication (signed).
Uses the HttpClient from the core module with futures auth headers.
"""

import logging
from typing import Any, Dict, List, Optional, Union

from mexc.core.client import HttpClient
from mexc.core.exceptions import OrderError
from mexc.core.utils import cleanse_none_values

logger = logging.getLogger(__name__)


class FuturesSide:
    """Futures order side constants."""

    OPEN_LONG = 1
    CLOSE_LONG = 2
    OPEN_SHORT = 3
    CLOSE_SHORT = 4


class FuturesOrderType:
    """Futures order type constants."""

    LIMIT = 1
    MARKET = 5


class FuturesOpenType:
    """Futures position open type (margin mode)."""

    CROSS = 1
    ISOLATED = 2


class FuturesMarginType:
    """Futures margin change type."""

    ADD = 1
    SUB = 2


class FuturesTrade:
    """Async futures (contract) trade operations for MEXC.

    Provides methods to create, cancel, and query contract orders.
    All methods are signed (require API key and secret).

    Usage:
        from mexc.core.client import MEXCClient

        async with MEXCClient(api_key="...", secret_key="...") as client:
            futures = FuturesTrade(client.futures_http)
            result = await futures.create_order(
                symbol="BTC_USDT",
                price=30000,
                vol=1,
                leverage=10,
                side=1,
                type=1,
                open_type=1,
            )
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    async def create_order(
        self,
        symbol: str,
        price: float,
        vol: float,
        leverage: int,
        side: int,
        type: int,
        open_type: int,
    ) -> Dict[str, Any]:
        """Place a new futures (contract) order.

        Args:
            symbol: Contract symbol, e.g. 'BTC_USDT'.
            price: Order price.
            vol: Order volume (number of contracts).
            leverage: Leverage multiplier.
            side: Order side (1=OPEN_LONG, 2=CLOSE_LONG, 3=OPEN_SHORT,
                  4=CLOSE_SHORT).
            type: Order type (1=LIMIT, 5=MARKET).
            open_type: Margin mode (1=CROSS, 2=ISOLATED).

        Returns:
            Order response from the API.
        """
        data: Dict[str, Any] = {
            "symbol": symbol,
            "price": price,
            "vol": vol,
            "leverage": leverage,
            "side": side,
            "type": type,
            "openType": open_type,
        }

        return await self._http.post(
            "/api/v1/contract/order", data=data, signed=True
        )

    async def batch_orders(
        self, orders: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Place multiple futures orders in a single request.

        Args:
            orders: List of order dicts. Each must contain at least:
                symbol, price, vol, leverage, side, type, open_type.

        Returns:
            List of order responses.
        """
        data: Dict[str, Any] = {
            "orders": orders,
        }

        return await self._http.post(
            "/api/v1/contract/order/batch", data=data, signed=True
        )

    async def cancel_order(
        self, symbol: str, order_id: str
    ) -> Dict[str, Any]:
        """Cancel a single futures order.

        Args:
            symbol: Contract symbol.
            order_id: The order ID to cancel.

        Returns:
            Cancellation response.
        """
        return await self._http.delete(
            f"/api/v1/contract/order/{symbol}/{order_id}",
            signed=True,
        )

    async def cancel_all_orders(self, symbol: str) -> Dict[str, Any]:
        """Cancel all open futures orders for a symbol.

        Args:
            symbol: Contract symbol.

        Returns:
            Cancellation response.
        """
        return await self._http.delete(
            f"/api/v1/contract/order/all/{symbol}",
            signed=True,
        )

    async def get_order(
        self, symbol: str, order_id: str
    ) -> Dict[str, Any]:
        """Query a futures order's details.

        Args:
            symbol: Contract symbol.
            order_id: The order ID.

        Returns:
            Order details.
        """
        return await self._http.get(
            f"/api/v1/contract/order/{symbol}/{order_id}",
            signed=True,
        )

    async def open_orders(self, symbol: str) -> Dict[str, Any]:
        """Query open futures orders for a symbol.

        Args:
            symbol: Contract symbol.

        Returns:
            Open orders data.
        """
        return await self._http.get(
            f"/api/v1/contract/open_orders/{symbol}",
            signed=True,
        )

    async def history_orders(
        self,
        symbol: str,
        page_num: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        """Query historical futures orders.

        Args:
            symbol: Contract symbol.
            page_num: Page number (default 1).
            page_size: Page size (default 20).

        Returns:
            Paginated order history.
        """
        params: Dict[str, Any] = {
            "page_num": page_num,
            "page_size": page_size,
        }

        return await self._http.get(
            f"/api/v1/contract/listorders/{symbol}",
            params=params,
            signed=True,
        )

    async def deal_history(
        self,
        symbol: str,
        page_num: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        """Query futures deal (fill) history.

        Args:
            symbol: Contract symbol.
            page_num: Page number (default 1).
            page_size: Page size (default 20).

        Returns:
            Paginated deal history.
        """
        params: Dict[str, Any] = {
            "page_num": page_num,
            "page_size": page_size,
        }

        return await self._http.get(
            f"/api/v1/contract/listdeals/{symbol}",
            params=params,
            signed=True,
        )

    async def change_leverage(
        self,
        symbol: str,
        leverage: int,
        open_type: int,
    ) -> Dict[str, Any]:
        """Change leverage for a futures position.

        Args:
            symbol: Contract symbol.
            leverage: New leverage multiplier.
            open_type: Margin mode (1=CROSS, 2=ISOLATED).

        Returns:
            Response from the API.
        """
        data: Dict[str, Any] = {
            "symbol": symbol,
            "leverage": leverage,
            "openType": open_type,
        }

        return await self._http.post(
            "/api/v1/contract/change_leverage",
            data=data,
            signed=True,
        )

    async def change_margin(
        self,
        symbol: str,
        open_type: int,
        type: int,
        amount: float,
    ) -> Dict[str, Any]:
        """Change margin for a futures position.

        Args:
            symbol: Contract symbol.
            open_type: Margin mode (1=CROSS, 2=ISOLATED).
            type: Margin change type (1=ADD, 2=SUB).
            amount: Amount to add or subtract.

        Returns:
            Response from the API.
        """
        data: Dict[str, Any] = {
            "symbol": symbol,
            "openType": open_type,
            "type": type,
            "amount": amount,
        }

        return await self._http.post(
            "/api/v1/contract/change_margin",
            data=data,
            signed=True,
        )
