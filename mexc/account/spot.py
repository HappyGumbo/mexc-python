"""
Spot Account endpoints for mexc-python SDK.

All methods are **signed** (require a valid API key) and async.
They return the raw JSON response dict from the MEXC Spot API.
"""

from typing import Any, Dict, List, Optional, Union


class SpotAccount:
    """Async wrapper around MEXC Spot account REST endpoints.

    Parameters
    ----------
    client : object
        HTTP client exposing async ``spot_request(method, path, params,
        signed)`` method.  The client must handle request signing and
        error mapping transparently.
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
    # Signed endpoints
    # ------------------------------------------------------------------

    async def account_info(self) -> Dict[str, Any]:
        """Get current account information.

        Returns balances, permissions, and other account-level details.
        Requires a signed request.
        """
        return await self._client.spot_request(
            "GET", self._url("account"), signed=True,
        )

    async def uid(self) -> Dict[str, Any]:
        """Get the UID of the authenticated API-key owner.

        Returns something like ``{"uid": 12345678}``.
        """
        return await self._client.spot_request(
            "GET", self._url("uid"), signed=True,
        )

    async def kyc_status(self) -> Dict[str, Any]:
        """Get KYC verification status.

        Returns something like ``{"kycStatus": True}``.
        """
        return await self._client.spot_request(
            "GET", self._url("kycStatus"), signed=True,
        )

    async def my_trades(
        self,
        symbol: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> Union[List[Dict[str, Any]], Dict[str, Any]]:
        """Get trades for the authenticated user on *symbol*.

        Parameters
        ----------
        symbol : str
            Trading pair, e.g. ``"BTCUSDT"``.
        start_time : int, optional
            Millisecond timestamp – only trades **at or after** this time
            are returned.
        end_time : int, optional
            Millisecond timestamp – only trades **at or before** this time
            are returned.
        limit : int, optional
            Max number of trades (default 500, max 1000).
        """
        params = self._clean({
            "symbol": symbol,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit,
        })
        return await self._client.spot_request(
            "GET", self._url("myTrades"), params=params, signed=True,
        )

    async def commission_rate(self, symbol: str) -> Dict[str, Any]:
        """Get the commission (fee) rate for *symbol*.

        Parameters
        ----------
        symbol : str
            Trading pair, e.g. ``"BTCUSDT"``.
        """
        params = {"symbol": symbol}
        return await self._client.spot_request(
            "GET", self._url("commission"), params=params, signed=True,
        )

    async def mx_deduct_status(self) -> Dict[str, Any]:
        """Get the current MX token deduction status for trading fees."""
        return await self._client.spot_request(
            "GET", self._url("mx-deduct/status"), signed=True,
        )

    async def enable_mx_deduct(self, enable: bool = True) -> Dict[str, Any]:
        """Enable or disable MX token deduction for trading fees.

        Parameters
        ----------
        enable : bool
            ``True`` to enable, ``False`` to disable.
        """
        params = {"enable": str(enable).lower()}
        return await self._client.spot_request(
            "POST", self._url("mx-deduct/enable"), params=params, signed=True,
        )
