# Binance Futures Testnet Trading Bot (USDT-M)

A professional, lightweight Python 3.x command-line trading bot designed to validate, configure, and execute orders on the Binance Futures Testnet (USDT-M) API.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # HTTP API client layer with signing & time synchronization
    orders.py          # High-level order placement flow
    validators.py      # Argument and value validation rules
    logging_config.py  # Structured file logging setup
  cli.py               # Main CLI entrypoint (argument-based & interactive wizard)
  requirements.txt     # Third-party dependency definitions
  .env.example         # Template for setting up API credentials
  README.md            # Comprehensive project documentation
```

## Features

- **Standardized Execution**: Direct API interactions via HTTP POST/GET utilizing raw standard cryptography (`hmac-sha256`) rather than heavy SDK wrappers.
- **Precision Time Synchronization**: Automatically fetches server time from `/fapi/v1/time` to calculate local time drift, avoiding `-1021 Timestamp for this request is outside of the recvWindow` errors.
- **Multi-Mode CLI**:
  - **Interactive Mode**: Guided step-by-step terminal wizard with visual confirmation menus.
  - **Argument Command Mode**: Quick one-line executions using click argument flags.
- **Robust Exception Handling**: Custom errors separating validation checks, API issues, and connection timeouts/failures.
- **Clean Audit Logs**: Automatically saves all requests, payloads, signatures, and raw responses to `trading_bot.log`.

---

## Setup Instructions

### 1. Prerequisites
- Python 3.8+ installed on your system.
- Binance Futures Testnet API Credentials (Key and Secret). You can generate these at [testnet.binancefuture.com](https://testnet.binancefuture.com).

### 2. Install Dependencies
Navigate to the project root directory and install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Configure Credentials
Copy the `.env.example` template to `.env`:
```bash
cp .env.example .env
```
Open the `.env` file and insert your API credentials:
```ini
BINANCE_API_KEY=your_actual_api_key_here
BINANCE_API_SECRET=your_actual_api_secret_here
```

---

## Usage Examples

### 1. Interactive Mode (Wizard)
Simply execute `cli.py` without arguments:
```bash
python cli.py
```
This launches a guided walkthrough, prompting you for the symbol, side, order type, quantity, and price (if LIMIT), showcasing an interactive preview prior to execution.

### 2. Command-Line Arguments Mode
Place orders directly in one command using the `place` subcommand:

#### Place a MARKET BUY Order:
```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
```

#### Place a LIMIT SELL Order (Requires Price):
```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 95000
```

---

## Design Assumptions & Key Choices

- **Direct REST over SDKs**: Direct calls via `requests` provide full control over HTTP headers, parameters serialization, error checking, and exact signature generation. It eliminates library version mismatch errors.
- **Time Offset Sync**: Server/Client clock synchronization is performed before every runtime start to resolve local computer system time discrepancies.
- **Environment Variables**: API keys are securely loaded from a local `.env` file or environment variables rather than hardcoded. CLI options can also override variables during testing.
