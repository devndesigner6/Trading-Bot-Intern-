import unittest
from unittest.mock import patch, MagicMock
import hmac
import hashlib

from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price
)
from bot.client import BinanceFuturesClient, BinanceAPIException, BinanceNetworkException

class TestValidators(unittest.TestCase):
    def test_validate_symbol(self):
        # Valid symbols
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")
        self.assertEqual(validate_symbol("ETHUSDT  "), "ETHUSDT")
        self.assertEqual(validate_symbol("solusdt"), "SOLUSDT")
        
        # Invalid symbols
        with self.assertRaises(ValueError):
            validate_symbol("")
        with self.assertRaises(ValueError):
            validate_symbol("BTC-USDT")
        with self.assertRaises(ValueError):
            validate_symbol("BTC_USDT")
        with self.assertRaises(ValueError):
            validate_symbol("INVALID_SYMBOL_LONG_NAME")

    def test_validate_side(self):
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("  SELL  "), "SELL")
        
        with self.assertRaises(ValueError):
            validate_side("HOLD")
        with self.assertRaises(ValueError):
            validate_side("")

    def test_validate_type(self):
        self.assertEqual(validate_type("market"), "MARKET")
        self.assertEqual(validate_type("limit"), "LIMIT")
        self.assertEqual(validate_type("stop_market"), "STOP_MARKET")
        
        with self.assertRaises(ValueError):
            validate_type("STOP_LOSS")

    def test_validate_quantity(self):
        self.assertEqual(validate_quantity(0.001), 0.001)
        self.assertEqual(validate_quantity("0.5"), 0.5)
        self.assertEqual(validate_quantity("10"), 10.0)
        
        with self.assertRaises(ValueError):
            validate_quantity(-0.01)
        with self.assertRaises(ValueError):
            validate_quantity(0)
        with self.assertRaises(ValueError):
            validate_quantity("abc")

    def test_validate_price(self):
        # LIMIT order price validation
        self.assertEqual(validate_price(100.5, "LIMIT"), 100.5)
        self.assertEqual(validate_price("35000", "LIMIT"), 35000.0)
        
        with self.assertRaises(ValueError):
            validate_price(None, "LIMIT")
        with self.assertRaises(ValueError):
            validate_price("", "LIMIT")
        with self.assertRaises(ValueError):
            validate_price(-50, "LIMIT")
        with self.assertRaises(ValueError):
            validate_price("abc", "LIMIT")
            
        # MARKET & STOP_MARKET order price validation (price should be None)
        self.assertIsNone(validate_price(None, "MARKET"))
        self.assertIsNone(validate_price(None, "STOP_MARKET"))
        with self.assertRaises(ValueError):
            validate_price(100.5, "MARKET")
        with self.assertRaises(ValueError):
            validate_price(100.5, "STOP_MARKET")

    def test_validate_stop_price(self):
        # STOP_MARKET trigger price validation
        self.assertEqual(validate_stop_price(95000, "STOP_MARKET"), 95000.0)
        self.assertEqual(validate_stop_price("94200.5", "STOP_MARKET"), 94200.5)
        
        with self.assertRaises(ValueError):
            validate_stop_price(None, "STOP_MARKET")
        with self.assertRaises(ValueError):
            validate_stop_price("", "STOP_MARKET")
        with self.assertRaises(ValueError):
            validate_stop_price(-5, "STOP_MARKET")
            
        # Other types should not have stop price
        self.assertIsNone(validate_stop_price(None, "LIMIT"))
        self.assertIsNone(validate_stop_price(None, "MARKET"))
        with self.assertRaises(ValueError):
            validate_stop_price(95000, "LIMIT")
        with self.assertRaises(ValueError):
            validate_stop_price(95000, "MARKET")



class TestBinanceClient(unittest.TestCase):
    def setUp(self):
        self.api_key = "test_api_key"
        self.api_secret = "test_api_secret"
        self.client = BinanceFuturesClient(self.api_key, self.api_secret)

    def test_signature_generation(self):
        # Verify HMAC-SHA256 signature logic
        query = "symbol=BTCUSDT&side=BUY&type=LIMIT&quantity=1&price=9000&timeInForce=GTC&timestamp=1626294727123"
        expected = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        actual = self.client._sign(query)
        self.assertEqual(actual, expected)

    @patch("requests.Session.get")
    def test_synchronize_time(self, mock_get):
        # Mock /fapi/v1/time server response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"serverTime": 1700000000000}
        mock_get.return_value = mock_response
        
        offset = self.client.synchronize_time()
        self.assertTrue(mock_get.called)
        
    @patch("requests.Session.post")
    def test_api_error_handling(self, mock_post):
        # Mock API error code 200 (but with error payload or non-200 HTTP status)
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": -1102, "msg": "Mandatory parameter 'signature' was not sent, was empty/null, or malformed."}
        
        import requests
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("Bad Request", response=mock_response)
        mock_post.return_value = mock_response
        
        with self.assertRaises(BinanceAPIException) as context:
            self.client.request("POST", "/fapi/v1/order", params={"symbol": "BTCUSDT"}, signed=True)
            
        self.assertEqual(context.exception.code, -1102)
        self.assertIn("Mandatory parameter 'signature'", context.exception.message)


if __name__ == "__main__":
    unittest.main()
