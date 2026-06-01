#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples:
    # Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

    # Stop-Market BUY (bonus order type)
    python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --price 95000

    # Provide API credentials inline (overrides .env / environment variables)
    python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.logging_config import setup_logging
from bot.orders import place_order

# ── load .env (silently ignored if file doesn't exist) ────────────────────────
load_dotenv()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet — simple order placement bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market buy:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  Limit sell:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

  Stop-Market (bonus):
    python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --price 95000
        """,
    )

    # --- Credentials (can also be set via BINANCE_API_KEY / BINANCE_API_SECRET env vars) ---
    creds = parser.add_argument_group("API credentials")
    creds.add_argument(
        "--api-key",
        default=None,
        metavar="KEY",
        help="Binance Testnet API key (or set BINANCE_API_KEY env var)",
    )
    creds.add_argument(
        "--api-secret",
        default=None,
        metavar="SECRET",
        help="Binance Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    # --- Order parameters ---
    order = parser.add_argument_group("Order parameters")
    order.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        metavar="SIDE",
        help="BUY or SELL",
    )
    order.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    order.add_argument(
        "--quantity",
        required=True,
        type=float,
        metavar="QTY",
        help="Contract quantity, e.g. 0.001",
    )
    order.add_argument(
        "--price",
        default=None,
        type=float,
        metavar="PRICE",
        help="Limit / stop price (required for LIMIT and STOP_MARKET)",
    )

    # --- Misc ---
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    parser.add_argument(
        "--log-dir",
        default="logs",
        help="Directory for log files (default: logs/)",
    )

    return parser


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """
    Resolve API credentials with precedence:
        1. CLI flags (--api-key / --api-secret)
        2. Environment variables (BINANCE_API_KEY / BINANCE_API_SECRET)

    Exits with an error message if neither is found.
    """
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key:
        print(
            "[ERROR] No API key found.\n"
            "  Set BINANCE_API_KEY in your .env file, or pass --api-key.\n"
            "  Get your testnet credentials at: https://testnet.binancefuture.com"
        )
        sys.exit(1)
    if not api_secret:
        print(
            "[ERROR] No API secret found.\n"
            "  Set BINANCE_API_SECRET in your .env file, or pass --api-secret."
        )
        sys.exit(1)

    return api_key, api_secret


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Set up logging first so all subsequent calls are captured
    logger = setup_logging(log_dir=args.log_dir, log_level=args.log_level)
    logger.info(
        "CLI invoked | symbol=%s side=%s type=%s qty=%s price=%s",
        args.symbol, args.side, args.order_type, args.quantity, args.price,
    )

    # Resolve credentials
    api_key, api_secret = resolve_credentials(args)

    # Build client
    try:
        client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        print(f"[ERROR] Failed to initialise client: {exc}")
        sys.exit(1)

    # Connectivity check
    print("Connecting to Binance Futures Testnet…", end=" ", flush=True)
    if not client.ping():
        print("FAILED")
        print(
            "[ERROR] Cannot reach testnet. Check your internet connection and "
            "that https://testnet.binancefuture.com is accessible."
        )
        logger.error("Testnet ping failed.")
        sys.exit(1)
    print("OK")

    # Place the order
    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
    )

    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
