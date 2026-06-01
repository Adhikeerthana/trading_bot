"""
Binance Futures Testnet REST client.

Uses direct HTTP calls (requests) so there is no dependency on
python-binance, making the setup simpler.

All public methods return the raw parsed JSON from Binance.
All errors are raised as BinanceClientError (a subclass of RuntimeError).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

BASE_URL = "https://testnet.binancefuture.com"

logger = logging.getLogger("trading_bot.client")


class BinanceClientError(RuntimeError):
    """Raised when the Binance API returns an error or the request fails."""

    def __init__(self, message: str, code: int | None = None, raw: dict | None = None):
        super().__init__(message)
        self.code = code          # Binance error code, if available
        self.raw = raw or {}      # Full error payload


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.

    Args:
        api_key: Your testnet API key.
        api_secret: Your testnet API secret.
        recv_window: Milliseconds the request stays valid (default 5000).
        timeout: HTTP request timeout in seconds (default 10).
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        recv_window: int = 5000,
        timeout: int = 10,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._recv_window = recv_window
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})
        logger.info("BinanceFuturesClient initialised (base_url=%s)", BASE_URL)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Return True if the testnet is reachable."""
        try:
            self._get("/fapi/v1/ping")
            return True
        except BinanceClientError:
            return False

    def get_exchange_info(self) -> dict:
        """Fetch exchange metadata (symbols, filters, etc.)."""
        return self._get("/fapi/v1/exchangeInfo")

    def get_account(self) -> dict:
        """Fetch account information (balances, positions)."""
        return self._signed_get("/fapi/v2/account")

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place a new order on Binance Futures Testnet.

        Args:
            symbol: e.g. "BTCUSDT"
            side: "BUY" or "SELL"
            order_type: "MARKET", "LIMIT", or "STOP_MARKET"
            quantity: Contract quantity.
            price: Required for LIMIT orders.
            stop_price: Required for STOP_MARKET orders.
            time_in_force: "GTC" (default), "IOC", "FOK" — only for LIMIT.

        Returns:
            Parsed JSON order response from Binance.
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = f"{price:.8f}"
            params["timeInForce"] = time_in_force

        elif order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stop_price (price) is required for STOP_MARKET orders.")
            params["stopPrice"] = f"{stop_price:.8f}"

        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s",
            symbol, side, order_type, quantity, price or stop_price or "N/A",
        )
        response = self._signed_post("/fapi/v1/order", params)
        logger.info("Order response: %s", response)
        return response

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query a single order by its ID."""
        return self._signed_get("/fapi/v1/order", {"symbol": symbol, "orderId": order_id})

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        return self._signed_delete("/fapi/v1/order", {"symbol": symbol, "orderId": order_id})

    # ------------------------------------------------------------------
    # Internal HTTP helpers
    # ------------------------------------------------------------------

    def _get(self, path: str, params: dict | None = None) -> dict:
        url = BASE_URL + path
        logger.debug("GET %s params=%s", url, params)
        try:
            resp = self._session.get(url, params=params, timeout=self._timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on GET %s: %s", path, exc)
            raise BinanceClientError(f"Network error: {exc}") from exc
        return self._handle_response(resp)

    def _signed_get(self, path: str, params: dict | None = None) -> dict:
        params = self._sign(params or {})
        return self._get(path, params)

    def _signed_post(self, path: str, params: dict) -> dict:
        params = self._sign(params)
        url = BASE_URL + path
        logger.debug("POST %s params=%s", url, params)
        try:
            resp = self._session.post(url, params=params, timeout=self._timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on POST %s: %s", path, exc)
            raise BinanceClientError(f"Network error: {exc}") from exc
        return self._handle_response(resp)

    def _signed_delete(self, path: str, params: dict) -> dict:
        params = self._sign(params)
        url = BASE_URL + path
        logger.debug("DELETE %s params=%s", url, params)
        try:
            resp = self._session.delete(url, params=params, timeout=self._timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on DELETE %s: %s", path, exc)
            raise BinanceClientError(f"Network error: {exc}") from exc
        return self._handle_response(resp)

    def _sign(self, params: dict) -> dict:
        """Append timestamp + HMAC-SHA256 signature to params."""
        params["recvWindow"] = self._recv_window
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    @staticmethod
    def _handle_response(resp: requests.Response) -> dict:
        """Parse response and raise BinanceClientError on failure."""
        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (status=%s): %s", resp.status_code, resp.text[:200])
            raise BinanceClientError(
                f"Unexpected non-JSON response (HTTP {resp.status_code}): {resp.text[:200]}"
            )

        if resp.ok and not isinstance(data, dict):
            # Some endpoints return a list (e.g. open orders) — wrap it
            return {"result": data}

        if not resp.ok or (isinstance(data, dict) and "code" in data and data["code"] != 200):
            code = data.get("code") if isinstance(data, dict) else None
            msg = data.get("msg", str(data)) if isinstance(data, dict) else str(data)
            logger.error("Binance API error (HTTP %s, code=%s): %s", resp.status_code, code, msg)
            raise BinanceClientError(f"Binance API error: {msg}", code=code, raw=data)

        return data
