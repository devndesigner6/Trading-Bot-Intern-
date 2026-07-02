from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import urllib.parse
import time

class MockBinanceHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Silence default http server logs on terminal to keep it clean
        pass

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        if path == "/fapi/v1/time":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            server_time = int(time.time() * 1000)
            response = {"serverTime": server_time}
            self.wfile.write(json.dumps(response).encode("utf-8"))
            
        elif path == "/fapi/v1/ping":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b"{}")
            
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found")

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        # Get POST content length
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')
        params = urllib.parse.parse_qs(post_data)
        
        # Flatten dictionary values
        params = {k: v[0] for k, v in params.items()}
        
        if path == "/fapi/v1/order":
            # Basic signature validation check
            if "signature" not in params:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                err = {"code": -1102, "msg": "Mandatory parameter 'signature' was not sent, was empty/null, or malformed."}
                self.wfile.write(json.dumps(err).encode("utf-8"))
                return
                
            symbol = params.get("symbol", "BTCUSDT")
            side = params.get("side", "BUY")
            order_type = params.get("type", "MARKET")
            quantity = params.get("quantity", "0.001")
            
            # Construct response
            if order_type == "MARKET":
                response = {
                    "orderId": 12345678,
                    "symbol": symbol,
                    "status": "FILLED",
                    "clientOrderId": "mock_market_order_id",
                    "price": "0",
                    "avgPrice": "95123.45",
                    "origQty": quantity,
                    "executedQty": quantity,
                    "cumQuote": str(float(quantity) * 95123.45),
                    "timeInForce": "GTC",
                    "type": "MARKET",
                    "side": side,
                    "updateTime": int(time.time() * 1000)
                }
            else:  # LIMIT
                price = params.get("price", "90000")
                response = {
                    "orderId": 87654321,
                    "symbol": symbol,
                    "status": "NEW",
                    "clientOrderId": "mock_limit_order_id",
                    "price": price,
                    "avgPrice": "0",
                    "origQty": quantity,
                    "executedQty": "0",
                    "cumQuote": "0",
                    "timeInForce": "GTC",
                    "type": "LIMIT",
                    "side": side,
                    "updateTime": int(time.time() * 1000)
                }
                
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode("utf-8"))
            
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found")

def run_server():
    server_address = ('127.0.0.1', 8000)
    httpd = HTTPServer(server_address, MockBinanceHandler)
    print("Mock Binance Futures Testnet Server running on http://127.0.0.1:8000")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()

if __name__ == "__main__":
    run_server()
