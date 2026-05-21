"""
Spot trade endpoints for MEXC API.

All methods are async and require authentication (signed).
Uses the HttpClient from the core module for request handling.
"""

import logging
from typing import Any, Dict, List, Optional, Union

from mexc.core.client import HttpClient
from mexc.core.exceptions import OrderError
from mexc.core.utils import cleanse_none_values
from mexc.trade.enums import Side, OrderType, TimeInForce

logger = logging.getLogger(__name__)


class SpotTrade:
    """Async spot trade operations for MEXC.

    Provides methods to create, test, cancel, and query spot orders.
    All methods are signed (require API key and secret).

    Usage:
        from mexc.core.client import MEXCClient

        async with MEXCClient(api_key="...", secret_key="...") as client:
            trade = SpotTrade(client.spot_http)
            result = await trade.create_order(
                symbol="BTCUSDT",
                side="BUY",
                type="LIMIT",
                quantity=0.001,
                price=30000,
                time_in_force="GTC",
            )
    """

    def __init__(self, http: HttpClient) -> None:
        self._http = http

    async def create_order(
        self,
        symbol: str,
        side: Union[str, Side],
        type: Union[str, OrderType],
        quantity: Optional[float] = None,
        price: Optional[float] = None,
        quote_order_qty: Optional[float] = None,
        time_in_force: Optional[Union[str, TimeInForce]] = None,
        new_client_order_id: Optional[str] = None,
        recv_window: int = 5000,
    ) -> Dict[str, Any]:
        """Place a new spot order.

        Args:
            symbol: Trading pair, e.g. 'BTCUSDT'.
            side: BUY or SELL.
            type: LIMIT, MARKET, or LIMIT_MAKER.
            quantity: Order quantity.
            price: Order price (required for LIMIT orders).
            quote_order_qty: Quote order quantity (for MARKET buy orders).
            time_in_force: GTC, IOC, or FOK.
            new_client_order_id: Custom order ID.
            recv_window: Request validity window in milliseconds.

        Returns:
            Order response from the API.

        Raises:
            OrderError: If the order creation fails.
        """
        data: Dict[str, Any] = {
            "symbol": symbol,
            "side": Side(side).value,
            "type": OrderType(type).value,
            "recvWindow": recv_window,
        }

        if quantity is not None:
            data["quantity"] = quantity
        if price is not None:
            data["price"] = price
        if quote_order_qty is not None:
            data["quoteOrderQty"] = quote_order_qty
        if time_in_force is not None:
            data["timeInForce"] = TimeInForce(time_in_force).value
        if new_client_order_id is not None:
            data["newClientOrderId"] = new_client_order_id

        return await self._http.post(
            "/api/v3/order", data=data, signed=True
        )

    async def test_order(
        self,
        symbol: str,
        side: Union[str, Side],
        type: Union[str, OrderType],
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Test order creation (validation only, no order is placed).

        Accepts the same parameters as create_order. Returns empty dict
        on success.

        Args:
            symbol: Trading pair.
            side: BUY or SELL.
            type: LIMIT, MARKET, or LIMIT_MAKER.
            **kwargs: Additional order parameters (quantity, price, etc.).

        Returns:
            Empty dict on success.

        Raises:
            OrderError: If validation fails.
        """
        data: Dict[str, Any] = {
            "symbol": symbol,
            "side": Side(side).value,
            "type": OrderType(type).value,
        }

        for key, value in kwargs.items():
            if value is not None:
                param_name = {
                    "time_in_force": "timeInForce",
                    "new_client_order_id": "newClientOrderId",
                    "quote_order_qty": "quoteOrderQty",
                    "recv_window": "recvWindow",
                }.get(key, key)
                data[param_name] = value

        return await self._http.post(
            "/api/v3/order/test", data=data, signed=True
        )

    async def batch_orders(
        self, orders_list: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Place multiple orders in a single request.

        Args:
            orders_list: List of order dicts. Each must contain at least
                symbol, side, and type. Example:
                [
                    {
                        "symbol": "BTCUSDT",
                        "side": "BUY",
                        "type": "LIMIT",
                        "quantity": "0.01",
                        "price": "30000",
                        "timeInForce": "GTC"
                    }
                ]

        Returns:
            List of order responses.

        Raises:
            OrderError: If batch order creation fails.
        """
        validated: List[Dict[str, Any]] = []
        for order in orders_list:
            o = dict(order)
            if "side" in o:
                o["side"] = Side(o["side"]).value
            if "type" in o:
                o["type"] = OrderType(o["type"]).value
            if "timeInForce" in o:
                o["timeInForce"] = TimeInForce(o["timeInForce"]).value
            validated.append(o)

        data: Dict[str, Any] = {
            "batchOrders": validated,
        }

        return await self._http.post(
            "/api/v3/batchOrders", data=data, signed=True
        )

    async def cancel_order(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        orig_client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Cancel an active order.

        Must provide either order_id or orig_client_order_id.

        Args:
            symbol: Trading pair.
            order_id: The order ID to cancel.
            orig_client_order_id: The client order ID to cancel.

        Returns:
            Cancellation response.

        Raises:
            OrderError: If neither ID is provided or cancellation fails.
        """
        if order_id is None and orig_client_order_id is None:
            raise OrderError(message="Must provide either order_id or orig_client_order_id")

        params: Dict[str, Any] = {"symbol": symbol}

        if order_id is not None:
            params["orderId"] = order_id
        if orig_client_order_id is not None:
            params["origClientOrderId"] = orig_client_order_id

        return await self._http.delete(
            "/api/v3/order", params=params, signed=True
        )

    async def cancel_open_orders(self, symbol: str) -> Dict[str, Any]:
        """Cancel all open orders for a symbol.

        Args:
            symbol: Trading pair.

        Returns:
            Cancellation response.
        """
        params: Dict[str, Any] = {"symbol": symbol}

        return await self._http.delete(
            "/api/v3/openOrders", params=params, signed=True
        )

    async def get_order(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        orig_client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Query an order's status.

        Must provide either order_id or orig_client_order_id.

        Args:
            symbol: Trading pair.
            order_id: The order ID.
            orig_client_order_id: The client order ID.

        Returns:
            Order details.

        Raises:
            OrderError: If neither ID is provided or query fails.
        """
        if order_id is None and orig_client_order_id is None:
            raise OrderError(message="Must provide either order_id or orig_client_order_id")

        params: Dict[str, Any] = {"symbol": symbol}

        if order_id is not None:
            params["orderId"] = order_id
        if orig_client_order_id is not None:
            params["origClientOrderId"] = orig_client_order_id

        return await self._http.get(
            "/api/v3/order", params=params, signed=True
        )

    async def open_orders(
        self, symbol: Optional[str] = None
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """Query open (active) orders.

        Args:
            symbol: Optional trading pair. If provided, returns open orders
                for that pair only. Otherwise returns all open orders.

        Returns:
            List of open orders.
        """
        params = cleanse_none_values({"symbol": symbol})

        return await self._http.get(
            "/api/v3/openOrders", params=params, signed=True
        )

    async def all_orders(
        self,
        symbol: str,
        order_id: Optional[int] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """Query all historical orders for a symbol.

        Args:
            symbol: Trading pair.
            order_id: Only returns orders >= this order ID.
            start_time: Start timestamp in milliseconds.
            end_time: End timestamp in milliseconds.
            limit: Maximum number of results (default 500, max 1000).

        Returns:
            List of orders.
        """
        params: Dict[str, Any] = {"symbol": symbol}

        if order_id is not None:
            params["orderId"] = order_id
        if start_time is not None:
            params["startTime"] = start_time
        if end_time is not None:
            params["endTime"] = end_time
        if limit is not None:
            params["limit"] = limit

        return await self._http.get(
            "/api/v3/allOrders", params=params, signed=True
        )
