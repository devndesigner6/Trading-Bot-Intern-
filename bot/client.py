import hashlib
import hmac
import logging
import time
import urllib.parse
import requests

logger = logging.getLogger("trading_bot")

class BinanceBotException(Exception):
    """Base exception class for the trading bot."""
    pass

class BinanceAPIException(BinanceBotException):
    """Exception raised for Binance API-specific errors (e.g., balance insufficient, invalid symbol)."""
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")

class BinanceNetworkException(BinanceBotException):
    """Exception raised for connection issues, timeouts, or non-JSON errors."""
    pass

class BinanceFuturesClient:
    """
    HTTP client wrapper for interacting with the Binance Futures Testnet API (USDT-M).
    Handles authentication, request signing, timestamp synchronization, and detailed logging.
    """
    def __init__(self, api_key: str, api_secret: str, base_url: str = "https://testnet.binancefuture.com", recv_window: int = 5000):
        self.api_key = api_key.strip() if api_key else ""
        self.api_secret = api_secret.strip() if api_secret else ""
        self.base_url = base_url.rstrip("/")
        self.recv_window = recv_window
        
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/x-www-form-urlencoded",
            "X-MBX-APIKEY": self.api_key
        })
        self.time_offset = 0
        
    def synchronize_time(self) -> int:
        """
        Retrieves the server time from Binance and calculates the difference with local time.
        This offset is added to local timestamps to prevent request rejection due to clock drift.
        """
        url = f"{self.base_url}/fapi/v1/time"
        start_time = int(time.time() * 1000)
        
        try:
            logger.info("Synchronizing client time with Binance server time...")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            server_time = response.json()["serverTime"]
            end_time = int(time.time() * 1000)
            
            # Calculate round trip time (RTT)
            rtt = (end_time - start_time) // 2
            local_time_est = start_time + rtt
            self.time_offset = server_time - local_time_est
            
            logger.info(f"Time synchronization complete. Local time offset: {self.time_offset}ms | RTT: {rtt * 2}ms")
            return self.time_offset
        except Exception as e:
            logger.warning(f"Could not synchronize server time: {e}. Using local system time (offset = 0).")
            self.time_offset = 0
            return 0
            
    def _get_timestamp(self) -> int:
        """Returns the synchronized current time in milliseconds."""
        return int(time.time() * 1000) + self.time_offset

    def _sign(self, query_string: str) -> str:
        """Generates an HMAC-SHA256 signature using the API Secret Key."""
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

    def ping(self) -> bool:
        """Tests the connectivity to the Binance Futures API."""
        url = f"{self.base_url}/fapi/v1/ping"
        try:
            logger.info("Pinging Binance Futures API...")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            logger.info("Ping successful.")
            return True
        except Exception as e:
            logger.error(f"Ping failed: {e}")
            return False

    def request(self, method: str, path: str, params: dict = None, signed: bool = False) -> dict:
        """
        Performs an HTTP request to the Binance Futures API.
        Handles query parameter formatting, signing, and logging.
        """
        if params is None:
            params = {}
            
        url = f"{self.base_url}{path}"
        req_params = params.copy()
        
        if signed:
            if not self.api_key or not self.api_secret:
                raise ValueError("API credentials (key/secret) are required for signed requests.")
            req_params["timestamp"] = self._get_timestamp()
            req_params["recvWindow"] = self.recv_window
            
            # Binance requires the signature to be calculated on the raw query string.
            # Convert dict parameters to query string format
            query_string = urllib.parse.urlencode(req_params)
            signature = self._sign(query_string)
            req_params["signature"] = signature

        # Log request parameters. Note: API Key is in header, signature is in params, secret is never sent.
        logger.info(f"HTTP Request: {method} {path} | Params: {req_params}")
        
        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=req_params, timeout=15)
            elif method.upper() == "POST":
                # Send parameters in request body using x-www-form-urlencoded
                response = self.session.post(url, data=req_params, timeout=15)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # Log response details
            logger.info(f"HTTP Response: Status {response.status_code} | Body: {response.text}")
            
            # Handle HTTP error status codes
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.HTTPError as http_err:
            try:
                err_data = response.json()
                api_code = err_data.get("code")
                api_msg = err_data.get("msg")
                raise BinanceAPIException(api_code, api_msg) from http_err
            except (ValueError, TypeError, KeyError):
                # The response wasn't valid JSON, fallback to standard HTTP details
                raise BinanceNetworkException(f"HTTP error {response.status_code}: {response.text}") from http_err
                
        except requests.exceptions.RequestException as conn_err:
            raise BinanceNetworkException(f"Network error during request: {conn_err}") from conn_err
