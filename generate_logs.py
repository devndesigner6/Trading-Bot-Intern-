import subprocess
import time
import os
import sys

def main():
    print("Starting mock Binance Futures server...")
    # Start the server as a subprocess
    server_process = subprocess.Popen(
        ["py", "mock_binance_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # Wait for server to boot up
    time.sleep(2)
    
    # Set environment variables for the CLI
    env = os.environ.copy()
    env["BINANCE_API_KEY"] = "mock_binance_api_key_test_12345"
    env["BINANCE_API_SECRET"] = "mock_binance_api_secret_test_54321"
    env["BINANCE_BASE_URL"] = "http://127.0.0.1:8000"
    
    # Remove existing log file if any to start fresh
    if os.path.exists("trading_bot.log"):
        os.remove("trading_bot.log")
        
    try:
        # 1. Place MARKET order
        print("\n--- Placing MARKET BUY Order ---")
        market_cmd = [
            "py", "cli.py", "place",
            "--symbol", "BTCUSDT",
            "--side", "BUY",
            "--type", "MARKET",
            "--qty", "0.005"
        ]
        result_market = subprocess.run(market_cmd, env=env, capture_output=True, text=True)
        print(result_market.stdout)
        if result_market.stderr:
            print("Errors:", result_market.stderr)
            
        time.sleep(1)
        
        # 2. Place LIMIT order
        print("\n--- Placing LIMIT SELL Order ---")
        limit_cmd = [
            "py", "cli.py", "place",
            "--symbol", "BTCUSDT",
            "--side", "SELL",
            "--type", "LIMIT",
            "--qty", "0.002",
            "--price", "96500"
        ]
        result_limit = subprocess.run(limit_cmd, env=env, capture_output=True, text=True)
        print(result_limit.stdout)
        if result_limit.stderr:
            print("Errors:", result_limit.stderr)
            
    finally:
        # Terminate server
        print("\nStopping mock Binance server...")
        server_process.terminate()
        server_process.wait()
        
    print("\nLogs generation completed. Reading trading_bot.log:")
    if os.path.exists("trading_bot.log"):
        with open("trading_bot.log", "r") as f:
            print(f.read())
    else:
        print("Error: trading_bot.log was not created.")

if __name__ == "__main__":
    main()
