"""
Order placement logic.

Sits between the CLI layer and the raw Binance client.
Handles validation, logging of human-readable summaries, and result formatting.
"""

from __future__ import annotations

from typing import Any

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import setup_logger
from bot.validators import validate_order_params

logger = setup_logger("orders")


def _format_order_summary(params: dict) -> str:
    """Return a human-readable one-line summary of the intended order."""
    parts = [
        f"symbol={params['symbol']}",
        f"side={params['side']}",
        f"type={params['order_type']}",
        f"qty={params['quantity']}",
    ]
    if params.get("price"):
        parts.append(f"price={params['price']}")
    if params.get("stop_price"):
        parts.append(f"stopPrice={params['stop_price']}")
    return " | ".join(parts)


def _format_order_response(resp: dict) -> str:
    """Return a concise string of the key order response fields."""
    fields = {
        "orderId": resp.get("orderId"),
        "status": resp.get("status"),
        "executedQty": resp.get("executedQty"),
        "avgPrice": resp.get("avgPrice"),
        "price": resp.get("price"),
        "origQty": resp.get("origQty"),
        "type": resp.get("type"),
        "side": resp.get("side"),
        "timeInForce": resp.get("timeInForce"),
    }
    return " | ".join(f"{k}={v}" for k, v in fields.items() if v is not None and v != "")


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    stop_price: float | str | None = None,
    reduce_only: bool = False,
) -> dict[str, Any]:
    """
    Validate inputs, place an order, and return a structured result dict.

    Returns:
        {
            "success": bool,
            "params": dict,          # cleaned/validated params
            "response": dict | None, # raw Binance response (on success)
            "error": str | None,     # error message (on failure)
        }
    """
    # 1. Validate
    try:
        params = validate_order_params(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        logger.warning("Validation error: %s", exc)
        return {"success": False, "params": {}, "response": None, "error": str(exc)}

    summary = _format_order_summary(params)
    logger.info("Placing order — %s", summary)

    # 2. Send to exchange
    try:
        resp = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
            reduce_only=reduce_only,
        )
    except BinanceAPIError as exc:
        logger.error("API error placing order — %s | error=%s", summary, exc)
        return {"success": False, "params": params, "response": None, "error": str(exc)}
    except (ConnectionError, TimeoutError, RuntimeError) as exc:
        logger.error("Network/runtime error — %s | error=%s", summary, exc)
        return {"success": False, "params": params, "response": None, "error": str(exc)}

    logger.info("Order placed successfully — %s", _format_order_response(resp))
    return {"success": True, "params": params, "response": resp, "error": None}
