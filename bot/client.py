"""
Binance Futures Testnet REST client.

Wraps raw HMAC-signed requests to the Binance USDT-M Futures testnet API.
All API interaction (signing, error parsing, retries) lives here so that
higher-level order logic stays clean.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logger("client")


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """Lightweight HMAC-signed client for Binance Futures Testnet (USDT-M)."""

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": api_key})

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Append a HMAC-SHA256 signature to the params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret,
            query_string.encode(),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _handle_response(self, response: requests.Response) -> Any:
        """Parse and validate a response, raising BinanceAPIError on failure."""
        logger.debug("HTTP %s %s", response.status_code, response.url)
        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response: %s", response.text)
            response.raise_for_status()

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error envelope: {"code": -XXXX, "msg": "..."}
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        response.raise_for_status()
        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds (useful for clock sync checks)."""
        resp = self._session.get(f"{BASE_URL}/fapi/v1/time", timeout=self._timeout)
        data = self._handle_response(resp)
        return data["serverTime"]

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        """Return exchange info (all symbols or a specific one)."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        resp = self._session.get(
            f"{BASE_URL}/fapi/v1/exchangeInfo", params=params, timeout=self._timeout
        )
        return self._handle_response(resp)

    def get_account(self) -> dict:
        """Return futures account details (requires signed request)."""
        params = self._sign({})
        resp = self._session.get(
            f"{BASE_URL}/fapi/v2/account", params=params, timeout=self._timeout
        )
        return self._handle_response(resp)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> dict:
        """
        Place a new futures order.

        Args:
            symbol: Trading pair (e.g. 'BTCUSDT').
            side: 'BUY' or 'SELL'.
            order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET'.
            quantity: Contract quantity.
            price: Limit price (required for LIMIT orders).
            stop_price: Trigger price (required for STOP_MARKET orders).
            time_in_force: 'GTC', 'IOC', 'FOK' (LIMIT orders only).
            reduce_only: If True, only reduce an open position.

        Returns:
            Raw order response dict from Binance.
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stopPrice is required for STOP_MARKET orders")
            params["stopPrice"] = stop_price

        if reduce_only:
            params["reduceOnly"] = "true"

        signed = self._sign(params)

        logger.debug("Order request params: %s", {k: v for k, v in signed.items() if k != "signature"})

        try:
            resp = self._session.post(
                f"{BASE_URL}/fapi/v1/order", params=signed, timeout=self._timeout
            )
            data = self._handle_response(resp)
            logger.debug("Order response: %s", data)
            return data
        except BinanceAPIError:
            raise
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise ConnectionError(f"Could not connect to Binance testnet: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s", exc)
            raise TimeoutError("Binance API request timed out.") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error: %s", exc)
            raise RuntimeError(f"Unexpected network error: {exc}") from exc
