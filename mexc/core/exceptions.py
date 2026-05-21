"""
Custom exceptions for the MEXC SDK.
"""

from typing import Optional


class MEXCError(Exception):
    """Base exception for all MEXC SDK errors."""

    def __init__(self, message: str = "", code: Optional[int] = None) -> None:
        self.message = message
        self.code = code
        super().__init__(message)

    def __str__(self) -> str:
        if self.code is not None:
            return f"[{self.code}] {self.message}"
        return self.message

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(message={self.message!r}, code={self.code!r})"


class AuthenticationError(MEXCError):
    """Raised when API authentication fails (invalid key, bad signature, etc.)."""
    pass


class RateLimitError(MEXCError):
    """Raised when the API rate limit is exceeded (HTTP 429)."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        code: Optional[int] = None,
        retry_after: Optional[float] = None,
    ) -> None:
        self.retry_after = retry_after
        super().__init__(message=message, code=code)


class InvalidSymbolError(MEXCError):
    """Raised when an invalid or unsupported trading symbol is used."""

    def __init__(
        self,
        symbol: str = "",
        message: str = "",
        code: Optional[int] = None,
    ) -> None:
        self.symbol = symbol
        if not message and symbol:
            message = f"Invalid symbol: {symbol}"
        super().__init__(message=message, code=code)


class OrderError(MEXCError):
    """Raised when an order request fails (insufficient balance, invalid params, etc.)."""

    def __init__(
        self,
        message: str = "",
        code: Optional[int] = None,
        order_id: Optional[str] = None,
    ) -> None:
        self.order_id = order_id
        super().__init__(message=message, code=code)


class NetworkError(MEXCError):
    """Raised when a network-level error occurs (connection, timeout, DNS, etc.)."""

    def __init__(
        self,
        message: str = "",
        code: Optional[int] = None,
        original_error: Optional[Exception] = None,
    ) -> None:
        self.original_error = original_error
        super().__init__(message=message, code=code)


class WebSocketError(MEXCError):
    """Raised when a WebSocket-related error occurs."""

    def __init__(
        self,
        message: str = "",
        code: Optional[int] = None,
        original_error: Optional[Exception] = None,
    ) -> None:
        self.original_error = original_error
        super().__init__(message=message, code=code)
