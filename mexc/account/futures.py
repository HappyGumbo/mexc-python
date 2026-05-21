"""
Futures Account endpoints for mexc-python SDK.

All methods are **signed** (require a valid API key) and async.

The MEXC Futures API wraps every response in an envelope::

    {"success": bool, "code": int, "data": ..., "message": str}

This module automatically unwraps the ``data`` field so callers
receive the useful payload directly.
"""

from typing import Any, Dict, Optional

from mexc.core.exceptions import MEXCError


class FuturesAccount:
    """Async wrapper around MEXC Futures (contract) account REST endpoints.

    Parameters
    ----------
    client : object
        HTTP client exposing async ``futures_request(method, path, params,
        signed)`` method.  The client must handle request signing and
        error mapping transparently.
    """

    BASE_PATH = "/api/v1/contract/account"

    def __init__(self, client):
        self._client = client

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _url(self, endpoint: str) -> str:
        if endpoint:
            return f"{self.BASE_PATH}/{endpoint}"
        return self.BASE_PATH

    @staticmethod
    def _clean(params: dict) -> dict:
        """Remove ``None`` values so they aren't sent as query params."""
        return {k: v for k, v in params.items() if v is not None}

    def _unwrap(self, resp: Any) -> Any:
        """Extract ``data`` from the standard futures response envelope.

        Raises ``MEXCError`` when ``success`` is falsy (unless the HTTP
        client already did so).
        """
        if not isinstance(resp, dict) or "data" not in resp:
            return resp
        if not resp.get("success", True):
            raise MEXCError(
                f"Futures API error {resp.get('code')}: {resp.get('message')}"
            )
        return resp["data"]

    # ------------------------------------------------------------------
    # Signed endpoints
    # ------------------------------------------------------------------

    async def assets(
        self,
        symbol: Optional[str] = None,
    ) -> Any:
        """Get all futures account assets.

        Parameters
        ----------
        symbol : str, optional
            Contract symbol to filter by.  If omitted, assets for **all**
            contracts are returned.
        """
        params = self._clean({"symbol": symbol})
        resp = await self._client.futures_request(
            "GET", self._url("assets"), params=params, signed=True,
        )
        return self._unwrap(resp)

    async def asset(self, currency: str) -> Any:
        """Get a single futures account asset by currency.

        Parameters
        ----------
        currency : str
            Currency code, e.g. ``"USDT"``.
        """
        resp = await self._client.futures_request(
            "GET", self._url(f"assets/{currency}"), signed=True,
        )
        return self._unwrap(resp)

    async def risk_limit(self, symbol: str) -> Any:
        """Get the risk-limit tiers for a contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        """
        params = {"symbol": symbol}
        resp = await self._client.futures_request(
            "GET", self._url("risk_limit"), params=params, signed=True,
        )
        return self._unwrap(resp)

    async def fee_rate(self, symbol: str) -> Any:
        """Get the current fee rate for a futures contract.

        Parameters
        ----------
        symbol : str
            Contract symbol, e.g. ``"BTC_USDT"``.
        """
        params = {"symbol": symbol}
        resp = await self._client.futures_request(
            "GET", self._url("fee_rate"), params=params, signed=True,
        )
        return self._unwrap(resp)
