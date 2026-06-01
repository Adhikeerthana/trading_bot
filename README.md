# Binance Futures Testnet Trading Bot

A clean, lightweight Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

## Features

- **Order types**: MARKET, LIMIT, STOP_MARKET (bonus)
- **Sides**: BUY and SELL
- Structured codebase — separated client, order logic, validation, and CLI layers
- Structured logging to a daily rotating log file (`logs/trading_bot_YYYYMMDD.log`)
- Detailed console output: request summary + response details
- Full exception handling: invalid input, API errors, network failures

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client wrapper (HMAC signing, HTTP)
│   ├── orders.py          # Order placement logic + pretty printing
│   ├── validators.py      # Input validation (raises ValueError with clear messages)
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # argparse CLI entry point
├── logs/                  # Auto-created; daily log files written here
├── .env.example           # Template for API credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth or email)
3. Go to **API Management** → generate a new key pair
4. Copy your **API Key** and **Secret Key**

### 2. Clone / Download the Project

```bash
git clone https://github.com/YOUR_USERNAME/trading-bot.git
cd trading-bot
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Python 3.8+ required. Using a virtual environment is recommended:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure API Credentials

Create a `.env` file in the project root (copy from the example):

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> Alternatively, pass `--api-key` and `--api-secret` directly on the command line.

---

## Usage

```
python cli.py --symbol SYMBOL --side BUY|SELL --type MARKET|LIMIT|STOP_MARKET --quantity QTY [--price PRICE]
```

### Arguments

| Flag | Required | Description |
|------|----------|-------------|
| `--symbol` | ✅ | Trading pair, e.g. `BTCUSDT` |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | ✅ | Contract quantity, e.g. `0.001` |
| `--price` | For LIMIT / STOP_MARKET | Limit or stop trigger price |
| `--api-key` | Optional | Overrides `BINANCE_API_KEY` env var |
| `--api-secret` | Optional | Overrides `BINANCE_API_SECRET` env var |
| `--log-level` | Optional | `DEBUG` / `INFO` / `WARNING` / `ERROR` (default: `INFO`) |
| `--log-dir` | Optional | Directory for log files (default: `logs/`) |

---

## Examples

### Market BUY
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Output:**
```
Connecting to Binance Futures Testnet… OK

==================================================
  ORDER REQUEST SUMMARY
==================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
==================================================

==================================================
  ORDER RESPONSE
==================================================
  Order ID   : 4031784212
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Status     : FILLED
  Orig Qty   : 0.001000
  Exec Qty   : 0.001000
  Avg Price  : 103412.5000
  Time       : 1752486122001
==================================================

✅  Order placed successfully!
```

---

### Limit SELL
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 106000
```

---

### Stop-Market BUY (bonus order type)
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --price 101500
```

---

### Inline API Credentials (no .env needed)
```bash
python cli.py \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET \
  --symbol ETHUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.01
```

---

### Verbose Debug Logging
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Logging

Log files are written to `logs/trading_bot_YYYYMMDD.log` (auto-created).

Each run appends to the daily file. The file handler captures `DEBUG` and above (full API payloads); the console only shows `WARNING` and above to keep the CLI output clean.

Sample log entries are included in `logs/trading_bot_20250714.log`.

---

## Error Handling

| Scenario | Behaviour |
|----------|-----------|
| Missing required field | Validation error printed; non-zero exit |
| Invalid quantity (≤ 0) | Validation error printed; logged as WARNING |
| Missing price for LIMIT | Validation error before any API call is made |
| Binance API error (e.g. -1121 invalid symbol) | Error message + Binance code printed; logged as ERROR |
| Network failure / timeout | Friendly message printed; logged as ERROR |

---

## Assumptions

- The bot targets **USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`). Changing `BASE_URL` in `bot/client.py` would switch to production — **do not do this without thorough testing**.
- Quantity precision must match the symbol's `stepSize` filter. The testnet is lenient, but production will reject invalid precisions.
- `time_in_force` for LIMIT orders defaults to `GTC` (Good Till Cancelled). Adjustable in `orders.py` if needed.
- The bot places **one-way mode** orders (`positionSide=BOTH`). Hedge mode is not supported.

---

## Dependencies

```
requests>=2.31.0       # HTTP client for REST API calls
python-dotenv>=1.0.0   # Load .env credentials
```

No `python-binance` dependency — all API calls are plain REST with HMAC-SHA256 signing.
