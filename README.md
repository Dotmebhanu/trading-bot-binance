# Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

- Place **MARKET**, **LIMIT**, and **STOP_MARKET** orders (bonus type)
- Supports **BUY** and **SELL** sides
- Full CLI interface via `argparse` with `--json` raw output mode
- Structured project layout with a separated client/API layer, order logic, and validators
- Structured log files (rotating daily) capturing all API requests, responses, and errors
- Graceful error handling: validation errors, Binance API errors, network failures

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # HMAC-signed Binance REST client
│   ├── orders.py          # Order placement + result formatting
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # Structured logger (file + console)
├── cli.py                 # CLI entry point (argparse)
├── logs/                  # Auto-created; contains daily .log files
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / extract the project

```bash
git clone <repo-url>
cd trading_bot
```

### 2. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Get Testnet API credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Generate API Key & Secret under **API Key** section

### 4. Set environment variables

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

On Windows (PowerShell):

```powershell
$env:BINANCE_API_KEY="your_testnet_api_key"
$env:BINANCE_API_SECRET="your_testnet_api_secret"
```

---

## How to Run

### Market Order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market Order (SELL)

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Limit Order (SELL)

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000
```

### Limit Order (BUY)

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 75000
```

### Stop-Market Order (Bonus)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 80000
```

### Raw JSON output

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --json
```

### Reduce-only flag

```bash
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001 --reduce-only
```

---

## Example Output

```
────────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────────
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Quantity      : 0.001
────────────────────────────────────────────────────────────
  ORDER RESPONSE DETAILS
────────────────────────────────────────────────────────────
  Order ID      : 3851209374
  Status        : FILLED
  Type          : MARKET
  Side          : BUY
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 83241.50
  Update Time   : 1743674924602
────────────────────────────────────────────────────────────

  ✓  Order placed successfully!
```

---

## Logging

Log files are written to `logs/trading_bot_YYYYMMDD.log`.

Each log entry includes timestamp, log level, component name, and a structured message:

```
2026-04-03T09:12:04 | INFO     | orders | Placing order — symbol=BTCUSDT | side=BUY | type=MARKET | qty=0.001
2026-04-03T09:12:04 | INFO     | orders | Order placed successfully — orderId=3851209374 | status=FILLED | ...
```

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing `--price` on LIMIT order | Validation error printed; exits with code 1 |
| Invalid `--side` value | argparse rejects it immediately |
| Binance API error (e.g. -2015 Invalid API Key) | Error message with Binance code displayed |
| Network timeout / connection refused | Human-readable error; logged at ERROR level |
| Missing env vars | Immediate exit with clear message before any API call |

---

## Assumptions

- Testnet base URL is `https://testnet.binancefuture.com` (USDT-M Futures only).
- `timeInForce` defaults to `GTC` for LIMIT orders; not exposed as a CLI flag to keep the interface minimal.
- Quantity precision is not enforced client-side — Binance returns an error if quantity step size is violated (e.g. use 0.001 BTC not 0.0011234).
- Credentials are read from environment variables, not hard-coded or passed as CLI flags, to avoid accidental exposure in shell history.

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for Binance REST API |

No third-party Binance SDK is used — all signing and request handling is implemented directly for transparency and minimal dependency footprint.
