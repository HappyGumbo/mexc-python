"""
Authentication module for MEXC Exchange.

Implements dual authentication:
- Spot: Binance V3 style — X-MEXC-APIKEY header + HMAC-SHA256 signature in query params.
  Signature = HMAC-SHA256(secret, queryString + requestBody concatenated without separator).
- Futures: ApiKey + Request-Time + Signature headers.
  GET:  HMAC-SHA256(apiKey + timestamp + sorted_query_string, secret)
  POST: HMAC-SHA256(apiKey + timestamp + json_body, secret)
"""

import hashlib
import hmac
import json
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode


class SpotAuth:
    """Spot API authentication (Binance V3 compatible).

    Signature = HMAC-SHA256(secret, queryString + requestBody concatenated without separator).
    The API key is sent via the X-MEXC-APIKEY header.
    The signature is appended as a query parameter named 'signature'.
    """

    def __init__(self, api_key: str, api_secret: str) -> None:
        self.api_key = api_key
        self.api_secret = api_secret

    def _compute_signature(self, message: str) -> str:
        """Compute HMAC-SHA256 signature."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Sign parameters with HMAC-SHA256 for spot API requests.

        Adds timestamp and signature to params dict.
        """
        params = dict(params)
        params["timestamp"] = params.get("timestamp", int(time.time() * 1000))
        query = urlencode(sorted(params.items()))
        signature = self._compute_signature(query)
        params["signature"] = signature
        return params

    def headers(self) -> Dict[str, str]:
        """Return authentication headers for spot API."""
        return {
            "X-MEXC-APIKEY": self.api_key,
            "Content-Type": "application/json",
        }

    def sign_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Sign a Spot API request.

        Returns a dict with:
            - headers: dict containing X-MEXC-APIKEY
            - params: dict with signature appended (for GET/DELETE)
            - data: dict with signature appended (for POST/PUT)
        """
        headers: Dict[str, str] = {
            "X-MEXC-APIKEY": self.api_key,
            "Content-Type": "application/json",
        }

        # Build the payload string to sign: queryString + requestBody
        query_string = urlencode(sorted((params or {}).items())) if params else ""
        body_string = ""
        if data and method.upper() in ("POST", "PUT", "PATCH"):
            body_string = json.dumps(data, separators=(",", ":"), sort_keys=True)

        sign_payload = query_string + body_string
        signature = self._compute_signature(sign_payload)

        result_params = dict(params) if params else {}
        result_data = dict(data) if data else None

        if method.upper() in ("GET", "DELETE"):
            result_params["signature"] = signature
        else:
            if result_data is None:
                result_data = {}
            result_data["signature"] = signature

        return {
            "headers": headers,
            "params": result_params,
            "data": result_data,
        }


class FuturesAuth:
    """Futures API authentication.

    Headers required:
        - ApiKey: the API key
        - Request-Time: millisecond timestamp
        - Signature: HMAC-SHA256 signature

    Signature computation:
        - GET:  HMAC-SHA256(apiKey + timestamp + sorted_query_string, secret)
        - POST: HMAC-SHA256(apiKey + timestamp + json_body, secret)
    """

    def __init__(self, api_key: str, api_secret: str) -> None:
        self.api_key = api_key
        self.api_secret = api_secret

    def _compute_signature(self, message: str) -> str:
        """Compute HMAC-SHA256 signature."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def sign(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Sign parameters for futures API requests.

        Returns the original params (signature goes in headers for futures).
        """
        if params is None:
            return {}
        return dict(params)

    def headers(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """Return authentication headers for futures API."""
        timestamp = str(int(time.time() * 1000))
        sorted_query = urlencode(sorted((params or {}).items())) if params else ""
        sign_payload = self.api_key + timestamp + sorted_query
        signature = self._compute_signature(sign_payload)

        return {
            "ApiKey": self.api_key,
            "Request-Time": timestamp,
            "Signature": signature,
            "Content-Type": "application/json",
        }

    def sign_request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Sign a Futures API request.

        Returns a dict with:
            - headers: dict containing ApiKey, Request-Time, Signature
            - params: query parameters (unchanged)
            - data: request body (unchanged)
        """
        timestamp = str(int(time.time() * 1000))

        if method.upper() in ("GET", "DELETE"):
            # Signature = HMAC-SHA256(apiKey + timestamp + sorted_query_string, secret)
            sorted_query = urlencode(sorted((params or {}).items())) if params else ""
            sign_payload = self.api_key + timestamp + sorted_query
        else:
            # Signature = HMAC-SHA256(apiKey + timestamp + json_body, secret)
            body_str = json.dumps(data, separators=(",", ":"), sort_keys=True) if data else ""
            sign_payload = self.api_key + timestamp + body_str

        signature = self._compute_signature(sign_payload)

        headers: Dict[str, str] = {
            "ApiKey": self.api_key,
            "Request-Time": timestamp,
            "Signature": signature,
            "Content-Type": "application/json",
        }

        return {
            "headers": headers,
            "params": dict(params) if params else {},
            "data": dict(data) if data else None,
        }
