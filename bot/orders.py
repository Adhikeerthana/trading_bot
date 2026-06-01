"""
Order placement logic.

This module is the bridge between the CLI layer and the Binance client.
It handles:
- building the correct parameter set for each order type
- printing a human-readable summary before and after placing the order
- returning a structured result dict
"""

from __future__ import annotations

import logging
from typing import Any

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.validators import validate_all

logger = logging.getLogger("trading_bot.orders")


def _fmt(value: Any, decimals: int = 6) -> str:
    """Format a numeric-ish value, falling back gracefully."""
    try:
        return f"{float(value):.{decimals}f}"
    except (TypeError, ValueError):
        return str(value) if value is not None else "N/A"


def print_request_summary(params: dict) -> None:
    """Print the order request to stdout before sending."""
    print("\n" + "=" * 50)
    print("  ORDER REQUEST SUMMARY")
    print("=" * 50)
    print(f"  Symbol     : {params['symbol']}")
    print(f"  Side       : {params['side']}")
    print(f"  Type       : {params['order_type']}")
    print(f"  Quantity   : {params['quantity']}")
    if params.get("price"):
        print(f"  Price      : {params['price']}")
    print("=" * 50)


def print_order_response(response: dict) -> None:
    """Print the Binance order response in a clean format."""
    print("\n" + "=" * 50)
    print("  ORDER RESPONSE")
    print("=" * 50)
    print(f"  Order ID   : {response.get('orderId', 'N/A')}")
    print(f"  Symbol     : {response.get('symbol', 'N/A')}")
    print(f"  Side       : {response.get('side', 'N/A')}")
    print(f"  Type       : {response.get('type', 'N/A')}")
    print(f"  Status     : {response.get('status', 'N/A')}")
    print(f"  Orig Qty   : {_fmt(response.get('origQty'), 6)}")
    print(f"  Exec Qty   : {_fmt(response.get('executedQty'), 6)}")
    avg = response.get("avgPrice") or response.get("price")
    print(f"  Avg Price  : {_fmt(avg, 4)}")
    if response.get("stopPrice"):
        print(f"  Stop Price : {_fmt(response.get('stopPrice'), 4)}")
    print(f"  Time       : {response.get('updateTime', 'N/A')}")
    print("=" * 50)


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
) -> dict:
    """
    Validate inputs, place an order, and return a result dict.

    Args:
        client: Authenticated BinanceFuturesClient instance.
        symbol: Trading pair, e.g. "BTCUSDT".
        side: "BUY" or "SELL".
        order_type: "MARKET", "LIMIT", or "STOP_MARKET".
        quantity: Contract quantity.
        price: Limit / stop price (required for non-MARKET orders).

    Returns:
        {
            "success": bool,
            "params": dict,          # validated input params
            "response": dict | None, # raw Binance response on success
            "error": str | None,     # error message on failure
        }
    """
    # --- Validate inputs ---
    try:
        params = validate_all(symbol, side, order_type, quantity, price)
    except ValueError as exc:
        logger.warning("Validation failed: %s", exc)
        print(f"\n[VALIDATION ERROR] {exc}")
        return {"success": False, "params": {}, "response": None, "error": str(exc)}

    print_request_summary(params)

    # --- Place order ---
    try:
        response = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"] if params["order_type"] == "LIMIT" else None,
            stop_price=params["price"] if params["order_type"] == "STOP_MARKET" else None,
        )
    except BinanceClientError as exc:
        logger.error("Order placement failed: %s (code=%s)", exc, exc.code)
        print(f"\n[ORDER FAILED] {exc}")
        if exc.code:
            print(f"  Binance error code: {exc.code}")
        return {"success": False, "params": params, "response": None, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error placing order: %s", exc)
        print(f"\n[UNEXPECTED ERROR] {exc}")
        return {"success": False, "params": params, "response": None, "error": str(exc)}

    print_order_response(response)
    print("\n✅  Order placed successfully!\n")
    logger.info(
        "Order placed successfully | orderId=%s status=%s",
        response.get("orderId"),
        response.get("status"),
    )
    return {"success": True, "params": params, "response": response, "error": None}
