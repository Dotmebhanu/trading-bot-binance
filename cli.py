#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

# Stop-Market (bonus order type)
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 95000

Environment variables (set before running):
  BINANCE_API_KEY     — your testnet API key
  BINANCE_API_SECRET  — your testnet API secret
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from bot.client import BinanceClient
from bot.logging_config import setup_logger
from bot.orders import place_order

logger = setup_logger("cli")

# ANSI colours for terminal output (gracefully disabled on Windows)
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _colour(text: str, code: str) -> str:
    """Apply ANSI colour if stdout is a TTY."""
    if sys.stdout.isatty():
        return f"{code}{text}{RESET}"
    return text


def _print_divider(char: str = "─", width: int = 60) -> None:
    print(char * width)


def _print_order_request(params: dict) -> None:
    """Print a formatted table of order request parameters."""
    _print_divider()
    print(_colour("  ORDER REQUEST SUMMARY", BOLD + CYAN))
    _print_divider()
    rows = [
        ("Symbol", params.get("symbol", "—")),
        ("Side", params.get("side", "—")),
        ("Type", params.get("order_type", "—")),
        ("Quantity", params.get("quantity", "—")),
    ]
    if params.get("price"):
        rows.append(("Price", params["price"]))
    if params.get("stop_price"):
        rows.append(("Stop Price", params["stop_price"]))
    for label, value in rows:
        print(f"  {label:<14}: {value}")
    _print_divider()


def _print_order_response(resp: dict) -> None:
    """Print the key fields from the Binance order response."""
    print(_colour("  ORDER RESPONSE DETAILS", BOLD + CYAN))
    _print_divider()
    fields = [
        ("Order ID", resp.get("orderId")),
        ("Status", resp.get("status")),
        ("Type", resp.get("type")),
        ("Side", resp.get("side")),
        ("Orig Qty", resp.get("origQty")),
        ("Executed Qty", resp.get("executedQty")),
        ("Avg Price", resp.get("avgPrice")),
        ("Price", resp.get("price")),
        ("Time In Force", resp.get("timeInForce")),
        ("Update Time", resp.get("updateTime")),
    ]
    for label, value in fields:
        if value is not None and value != "":
            print(f"  {label:<14}: {value}")
    _print_divider()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--symbol", required=True, help="Trading pair, e.g. BTCUSDT"
    )
    parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"], help="Order side"
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type",
    )
    parser.add_argument(
        "--quantity", required=True, type=float, help="Contract quantity"
    )
    parser.add_argument(
        "--price", type=float, default=None, help="Limit price (required for LIMIT orders)"
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        type=float,
        default=None,
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    parser.add_argument(
        "--reduce-only",
        action="store_true",
        default=False,
        help="Only reduce an existing position",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Print the raw order response as JSON",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # --- Load credentials from environment ---
    api_key = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            _colour(
                "ERROR: BINANCE_API_KEY and BINANCE_API_SECRET environment variables must be set.",
                RED,
            )
        )
        logger.error("Missing API credentials — set BINANCE_API_KEY and BINANCE_API_SECRET.")
        sys.exit(1)

    # --- Build client ---
    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        print(_colour(f"ERROR: {exc}", RED))
        sys.exit(1)

    # --- Place order ---
    result = place_order(
        client=client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
        reduce_only=args.reduce_only,
    )

    # --- Print output ---
    print()
    if result["params"]:
        _print_order_request(result["params"])
        print()

    if result["success"]:
        if args.json:
            print(json.dumps(result["response"], indent=2))
        else:
            _print_order_response(result["response"])
            print()
            print(_colour("  ✓  Order placed successfully!", BOLD + GREEN))
    else:
        print(_colour(f"  ✗  Order failed: {result['error']}", RED))
        print()
        sys.exit(1)

    print()


if __name__ == "__main__":
    main()
