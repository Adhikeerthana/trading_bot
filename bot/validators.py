"""
Input validation for order parameters.
All validation raises ValueError with human-readable messages.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """Normalise and validate a trading symbol (e.g. BTCUSDT)."""
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(f"Invalid symbol '{symbol}'. Use only letters and digits, e.g. BTCUSDT.")
    if len(symbol) < 3:
        raise ValueError(f"Symbol '{symbol}' is too short. Expected something like BTCUSDT.")
    return symbol


def validate_side(side: str) -> str:
    """Validate order side — must be BUY or SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}.")
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> float:
    """Validate and parse order quantity — must be a positive number."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty}.")
    return qty


def validate_price(price: str | float | None, order_type: str) -> float | None:
    """
    Validate and parse price.
    - Required (and must be positive) for LIMIT orders.
    - Must be positive if provided for STOP_MARKET (used as stopPrice).
    - Ignored for MARKET orders.
    """
    if order_type == "MARKET":
        if price is not None:
            # Silently discard — market orders don't use a price
            return None
        return None

    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")

    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than zero, got {p}.")
    return p


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
) -> dict:
    """
    Run all validations and return a clean dict of validated parameters.

    Returns:
        {
            "symbol": str,
            "side": str,
            "order_type": str,
            "quantity": float,
            "price": float | None,
        }
    """
    order_type_clean = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": order_type_clean,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type_clean),
    }
