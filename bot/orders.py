import logging
from bot.client import BinanceFuturesClient
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price
)

logger = logging.getLogger("trading_bot")

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    time_in_force: str = "GTC"
) -> dict:
    """
    Validates the order parameters, formats them according to Binance Futures API rules,
    and sends the order creation request.
    
    :param client: The BinanceFuturesClient instance.
    :param symbol: Ticker symbol (e.g., BTCUSDT).
    :param side: BUY or SELL.
    :param order_type: MARKET or LIMIT.
    :param quantity: Quantity to trade.
    :param price: Price (required for LIMIT orders).
    :param time_in_force: Time in Force rule (default GTC).
    :return: The API response dictionary.
    """
    logger.info(f"Preparing order: {side} {order_type} {quantity} {symbol} (Price: {price})")
    
    # Validate and clean parameters
    valid_symbol = validate_symbol(symbol)
    valid_side = validate_side(side)
    valid_type = validate_type(order_type)
    valid_qty = validate_quantity(quantity)
    valid_price = validate_price(price, valid_type)
    
    # Prepare API payload
    # Note: Binance expects float fields to be strings or properly formatted floats.
    # Passing them as standard string/float representations works well.
    params = {
        "symbol": valid_symbol,
        "side": valid_side,
        "type": valid_type,
        "quantity": str(valid_qty)
    }
    
    if valid_type == "LIMIT":
        params["price"] = str(valid_price)
        params["timeInForce"] = time_in_force
        
    logger.info(f"Order validation succeeded. Sending payload: {params}")
    
    try:
        response = client.request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info(f"Order placed successfully. Order ID: {response.get('orderId')}")
        return response
    except Exception as e:
        logger.error(f"Failed to place order: {e}")
        raise
