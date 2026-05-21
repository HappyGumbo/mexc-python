"""
Utility helpers for the MEXC SDK.
"""

import hashlib
import hmac
import re
import time
from typing import Any, Dict, Optional, Union

from mexc.core.exceptions import InvalidSymbolError


# Valid symbol pattern: uppercase letters and digits, separated by underscore
# e.g. BTC_USDT, ETH_USDT, 1000SHIB_USDT
_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]+_[A-Z0-9]+$")


def timestamp_ms() -> int:
    """Return the current Unix timestamp in milliseconds."""
    return int(time.time() * 1000)


def generate_signature(secret: str, message: str) -> str:
    """Compute an HMAC-SHA256 signature.

    Args:
        secret: The secret key.
        message: The message to sign.

    Returns:
        Hex-encoded HMAC-SHA256 digest.
    """
    return hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def parse_response(data: Union[Dict[str, Any], list, Any]) -> Union[Dict[str, Any], list, Any]:
    """Parse and validate an API response.

    MEXC API responses typically follow:
        { "code": 0, "data": ..., "msg": "success" }

    For error responses, code != 0. This function returns the raw data
    so callers can inspect code/msg as needed.

    Args:
        data: Raw parsed JSON response.

    Returns:
        The parsed response data (dict or list).

    Raises:
        ValueError: If the response structure is unexpected.
    """
    if isinstance(data, (dict, list)):
        return data
    raise ValueError(f"Unexpected response type: {type(data).__name__}")


def validate_symbol(symbol: str) -> str:
    """Validate that a symbol string is well-formed.

    MEXC uses the format BASE_QUOTE (e.g. BTC_USDT).

    Args:
        symbol: The trading pair symbol to validate.

    Returns:
        The validated symbol string (uppercased).

    Raises:
        InvalidSymbolError: If the symbol format is invalid.
    """
    if not isinstance(symbol, str):
        raise InvalidSymbolError(symbol=str(symbol), message=f"Symbol must be a string, got {type(symbol).__name__}")

    cleaned = symbol.strip().upper()

    if not cleaned:
        raise InvalidSymbolError(symbol=symbol, message="Symbol cannot be empty")

    if not _SYMBOL_PATTERN.match(cleaned):
        raise InvalidSymbolError(
            symbol=symbol,
            message=f"Invalid symbol format: '{symbol}'. Expected format: BASE_QUOTE (e.g. BTC_USDT)",
        )

    return cleaned


def cleanse_none_values(d: Dict[str, Any]) -> Dict[str, Any]:
    """Remove keys with None values from a dictionary.

    Useful for building API request parameters where None means "omit".

    Args:
        d: Input dictionary.

    Returns:
        A new dictionary without None values.
    """
    return {k: v for k, v in d.items() if v is not None}


def safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    """Safely convert a value to float.

    Args:
        value: The value to convert.
        default: Default value if conversion fails.

    Returns:
        Float value or default.
    """
    try:
        return float(value)
    except (TypeError, ValueError):
        return default
