import re

def validate_symbol(symbol: str) -> str:
    """
    Validates and standardizes the symbol name.
    Binance symbols are alphanumeric, uppercase, and usually end with USDT, BUSD, etc.
    """
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    
    symbol_clean = symbol.strip().upper()
    # Match alphanumeric between 3 and 12 chars (e.g., BTCUSDT, DOGEUSDT)
    if not re.match(r"^[A-Z0-9]{3,12}$", symbol_clean):
        raise ValueError(f"Invalid symbol format: '{symbol}'. Must be 3-12 alphanumeric characters (e.g., BTCUSDT).")
    
    return symbol_clean

def validate_side(side: str) -> str:
    """
    Validates and standardizes the order side. Must be BUY or SELL.
    """
    if not side:
        raise ValueError("Side cannot be empty.")
    
    side_clean = side.strip().upper()
    if side_clean not in ("BUY", "SELL"):
        raise ValueError(f"Invalid side: '{side}'. Must be either 'BUY' or 'SELL'.")
    
    return side_clean

def validate_type(order_type: str) -> str:
    """
    Validates and standardizes the order type. Must be MARKET, LIMIT, or STOP_MARKET.
    """
    if not order_type:
        raise ValueError("Order type cannot be empty.")
    
    type_clean = order_type.strip().upper()
    if type_clean not in ("MARKET", "LIMIT", "STOP_MARKET"):
        raise ValueError(f"Invalid order type: '{order_type}'. Must be 'MARKET', 'LIMIT', or 'STOP_MARKET'.")
    
    return type_clean

def validate_quantity(quantity: str | float | int) -> float:
    """
    Validates and parses the quantity. Must be a positive number.
    """
    if quantity is None:
        raise ValueError("Quantity is required.")
        
    try:
        qty_float = float(quantity)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid quantity: '{quantity}'. Must be a valid number.")
        
    if qty_float <= 0:
        raise ValueError(f"Quantity must be greater than zero. Got {qty_float}.")
        
    return qty_float

def validate_price(price: str | float | int | None, order_type: str) -> float | None:
    """
    Validates the price parameter.
    Required and must be a positive number for LIMIT orders.
    Must be empty/None for MARKET and STOP_MARKET orders.
    """
    order_type_clean = validate_type(order_type)
    
    if order_type_clean == "LIMIT":
        if price is None or str(price).strip() == "":
            raise ValueError("Price is required for LIMIT orders.")
        try:
            price_float = float(price)
        except (ValueError, TypeError):
            raise ValueError(f"Invalid price: '{price}'. Must be a valid number.")
            
        if price_float <= 0:
            raise ValueError(f"Price must be greater than zero. Got {price_float}.")
        return price_float
        
    else: # MARKET or STOP_MARKET order
        if price is not None and str(price).strip() != "":
            raise ValueError(f"Price should not be provided for {order_type_clean} orders.")
        return None

def validate_stop_price(stop_price: str | float | int | None, order_type: str) -> float | None:
    """
    Validates the stopPrice parameter.
    Required and must be a positive number for STOP_MARKET orders.
    Must be empty/None for MARKET and LIMIT orders.
    """
    order_type_clean = validate_type(order_type)
    
    if order_type_clean == "STOP_MARKET":
        if stop_price is None or str(stop_price).strip() == "":
            raise ValueError("Stop Price (trigger price) is required for STOP_MARKET orders.")
        try:
            stop_price_float = float(stop_price)
        except (ValueError, TypeError):
            raise ValueError(f"Invalid stop price: '{stop_price}'. Must be a valid number.")
            
        if stop_price_float <= 0:
            raise ValueError(f"Stop price must be greater than zero. Got {stop_price_float}.")
        return stop_price_float
    else:
        if stop_price is not None and str(stop_price).strip() != "":
            raise ValueError(f"Stop price should not be provided for {order_type_clean} orders.")
        return None

