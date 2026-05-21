"""
Account module for mexc-python SDK.

Provides access to MEXC Spot and Futures account / user-data APIs.
"""

from mexc.account.spot import SpotAccount
from mexc.account.futures import FuturesAccount


class AccountAPI:
    """Unified account API aggregating spot and futures endpoints.

    Parameters
    ----------
    client : object
        An HTTP client instance that provides async ``get`` and ``post``
        methods and handles authentication (signing) automatically.
    """

    def __init__(self, client):
        self._client = client
        self.spot = SpotAccount(client)
        self.futures = FuturesAccount(client)

    # Convenience pass-throughs for spot account endpoints

    async def account_info(self):
        """Get current account information (balances, permissions, …)."""
        return await self.spot.account_info()

    async def uid(self):
        """Get the UID of the authenticated user."""
        return await self.spot.uid()

    async def kyc_status(self):
        """Get KYC verification status for the authenticated user."""
        return await self.spot.kyc_status()

    async def my_trades(self, symbol, start_time=None, end_time=None, limit=None):
        """Get trades for the authenticated user on a specific symbol."""
        return await self.spot.my_trades(
            symbol, start_time=start_time, end_time=end_time, limit=limit,
        )

    async def commission_rate(self, symbol):
        """Get the commission rate for a symbol."""
        return await self.spot.commission_rate(symbol)

    async def mx_deduct_status(self):
        """Get MX deduction status."""
        return await self.spot.mx_deduct_status()

    async def enable_mx_deduct(self, enable=True):
        """Enable or disable MX deduction for trading fees."""
        return await self.spot.enable_mx_deduct(enable=enable)


__all__ = ["AccountAPI", "SpotAccount", "FuturesAccount"]
