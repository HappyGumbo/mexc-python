"""
Configuration module for MEXC SDK.

Supports environment variables, programmatic config, and demo/live switching.
"""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MEXCConfig:
    """Configuration for MEXC SDK clients.

    Environment variables (used as defaults):
        MEXC_API_KEY      — API key
        MEXC_SECRET_KEY   — API secret
        MEXC_PASSPHRASE   — API passphrase (optional, for some endpoints)

    Attributes:
        api_key: MEXC API key.
        secret_key: MEXC API secret.
        passphrase: Optional passphrase.
        demo: If True, use demo/testnet endpoints.
        spot_base_url: Base URL for Spot REST API.
        futures_base_url: Base URL for Futures REST API.
        spot_ws_url: WebSocket URL for Spot.
        futures_ws_url: WebSocket URL for Futures.
        timeout: HTTP request timeout in seconds.
        max_retries: Maximum number of retries for failed requests.
        retry_delay: Base delay in seconds between retries (exponential backoff).
        rate_limit: Maximum requests per second to enforce client-side.
    """

    # API credentials
    api_key: str = field(default_factory=lambda: os.getenv("MEXC_API_KEY", ""))
    secret_key: str = field(default_factory=lambda: os.getenv("MEXC_SECRET_KEY", ""))
    passphrase: Optional[str] = field(default_factory=lambda: os.getenv("MEXC_PASSPHRASE"))

    # Mode
    demo: bool = False

    # Endpoints — live defaults
    spot_base_url: str = "https://api.mexc.com"
    futures_base_url: str = "https://contract.mexc.com"
    spot_ws_url: str = "wss://wbs-api.mexc.com/ws"
    futures_ws_url: str = "wss://contract.mexc.com/edge"

    # Demo / testnet endpoints
    demo_spot_base_url: str = "https://sandbox-api.mexc.com"
    demo_futures_base_url: str = "https://sandbox-contract.mexc.com"
    demo_spot_ws_url: str = "wss://sandbox-wbs-api.mexc.com/ws"
    demo_futures_ws_url: str = "wss://sandbox-contract.mexc.com/edge"

    # Network
    timeout: float = 10.0
    max_retries: int = 3
    retry_delay: float = 0.5
    rate_limit: float = 20.0  # requests per second

    @property
    def effective_spot_base_url(self) -> str:
        """Return the active Spot REST base URL based on demo flag."""
        if self.demo:
            return self.demo_spot_base_url
        return self.spot_base_url

    @property
    def effective_futures_base_url(self) -> str:
        """Return the active Futures REST base URL based on demo flag."""
        if self.demo:
            return self.demo_futures_base_url
        return self.futures_base_url

    @property
    def effective_spot_ws_url(self) -> str:
        """Return the active Spot WebSocket URL based on demo flag."""
        if self.demo:
            return self.demo_spot_ws_url
        return self.spot_ws_url

    @property
    def effective_futures_ws_url(self) -> str:
        """Return the active Futures WebSocket URL based on demo flag."""
        if self.demo:
            return self.demo_futures_ws_url
        return self.futures_ws_url

    def validate(self) -> None:
        """Validate that required credentials are present.

        Raises:
            ValueError: If api_key or secret_key is empty.
        """
        if not self.api_key:
            raise ValueError(
                "MEXC API key is required. Set MEXC_API_KEY env var or pass api_key to MEXCConfig."
            )
        if not self.secret_key:
            raise ValueError(
                "MEXC secret key is required. Set MEXC_SECRET_KEY env var or pass secret_key to MEXCConfig."
            )
