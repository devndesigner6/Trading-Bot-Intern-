import logging
from bot.client import BinanceFuturesClient
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price
)

logger = logging.getLogger("trading_bot")

def get_balance(client: BinanceFuturesClient) -> list:
    """
    Fetches the futures wallet balances.
    :param client: The BinanceFuturesClient instance.
    :return: A list of asset balances.
    """
    logger.info("Fetching futures account balances...")
    try:
        response = client.request("GET", "/fapi/v2/balance", signed=True)
        logger.info("Account balance details retrieved successfully.")
        return response
    except Exception as e:
        logger.error(f"Failed to fetch account balance: {e}")
        raise

def get_positions(client: BinanceFuturesClient) -> list:
    """
    Fetches open position risk information.
    :param client: The BinanceFuturesClient instance.
    :return: A list of positions.
    """
    logger.info("Fetching active positions...")
    try:
        response = client.request("GET", "/fapi/v2/positionRisk", signed=True)
        logger.info("Position details retrieved successfully.")
        return response
    except Exception as e:
        logger.error(f"Failed to fetch active positions: {e}")
        raise

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    stop_price: float | str | None = None,
    time_in_force: str = "GTC"
) -> dict:
    """
    Validates the order parameters, formats them according to Binance Futures API rules,
    and sends the order creation request. Automatically routes conditional trigger orders
    to the correct Algo Order endpoint.
    
    :param client: The BinanceFuturesClient instance.
    :param symbol: Ticker symbol (e.g., BTCUSDT).
    :param side: BUY or SELL.
    :param order_type: MARKET, LIMIT, or STOP_MARKET.
    :param quantity: Quantity to trade.
    :param price: Price (required for LIMIT orders).
    :param stop_price: Stop trigger price (required for STOP_MARKET orders).
    :param time_in_force: Time in Force rule (default GTC).
    :return: The API response dictionary.
    """
    logger.info(f"Preparing order: {side} {order_type} {quantity} {symbol} (Price: {price}, StopPrice: {stop_price})")
    
    # Validate and clean parameters
    valid_symbol = validate_symbol(symbol)
    valid_side = validate_side(side)
    valid_type = validate_type(order_type)
    valid_qty = validate_quantity(quantity)
    valid_price = validate_price(price, valid_type)
    valid_stop_price = validate_stop_price(stop_price, valid_type)
    
    # Prepare API payload
    params = {
        "symbol": valid_symbol,
        "side": valid_side,
        "type": valid_type,
        "quantity": str(valid_qty)
    }
    
    # Route based on order type
    if valid_type == "LIMIT":
        params["price"] = str(valid_price)
        params["timeInForce"] = time_in_force
        endpoint = "/fapi/v1/order"
    elif valid_type == "STOP_MARKET":
        # Algo Order API expects triggerPrice instead of stopPrice
        params["triggerPrice"] = str(valid_stop_price)
        params["algoType"] = "CONDITIONAL"
        endpoint = "/fapi/v1/algoOrder"
    else:  # MARKET
        endpoint = "/fapi/v1/order"
        
    logger.info(f"Order validation succeeded. Sending payload to {endpoint}: {params}")
    
    try:
        response = client.request("POST", endpoint, params=params, signed=True)
        # Handle the fact that algoOrder responses might have slightly different keys
        # like algoId instead of orderId. Let's map it if needed to standard format.
        if "algoId" in response and "orderId" not in response:
            response["orderId"] = response["algoId"]
        logger.info(f"Order processed successfully. Reference ID: {response.get('orderId') or response.get('algoId')}")
        return response
    except Exception as e:
        logger.error(f"Failed to place order: {e}")
        raise


