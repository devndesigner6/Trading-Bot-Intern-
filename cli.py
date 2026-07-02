import os
import sys
import click
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

# Force load variables from local environment if .env exists
load_dotenv()

from bot.client import BinanceFuturesClient, BinanceAPIException, BinanceNetworkException
from bot.orders import place_order
from bot.logging_config import setup_logging
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price
)

console = Console()

def show_order_summary(symbol: str, side: str, order_type: str, quantity: float, price: float | None):
    """Displays a clean summary of the order request parameters."""
    side_color = "green" if side == "BUY" else "red"
    summary_text = (
        f"[bold]Symbol:[/bold]       {symbol}\n"
        f"[bold]Side:[/bold]         [{side_color}]{side}[/{side_color}]\n"
        f"[bold]Type:[/bold]         {order_type}\n"
        f"[bold]Quantity:[/bold]     {quantity}\n"
    )
    if price is not None:
        summary_text += f"[bold]Price:[/bold]        {price}\n"
        
    console.print(Panel(summary_text, title="[bold cyan]Order Request Summary[/bold cyan]", border_style="cyan"))

def execute_and_display(client: BinanceFuturesClient, symbol: str, side: str, order_type: str, quantity: float, price: float | None):
    """Executes the order and renders a rich visual table of results or errors."""
    with console.status("[bold yellow]Submitting order to Binance Futures Testnet...[/bold yellow]"):
        try:
            response = place_order(
                client=client,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price
            )
            success = True
        except BinanceAPIException as api_err:
            response = {"error_code": api_err.code, "error_msg": api_err.message}
            success = False
        except BinanceNetworkException as net_err:
            response = {"error_msg": str(net_err)}
            success = False
        except Exception as e:
            response = {"error_msg": str(e)}
            success = False
            
    if success:
        console.print("\n[bold green][SUCCESS] Order placed successfully on Testnet![/bold green]")
        
        # Details Table
        table = Table(title="Binance Order response details", show_header=True, header_style="bold magenta")
        table.add_column("Property", style="dim")
        table.add_column("Value", style="bold green")
        
        table.add_row("orderId", str(response.get("orderId")))
        table.add_row("status", str(response.get("status")))
        table.add_row("executedQty", str(response.get("executedQty")))
        # Binance returns avgPrice as a string field in some endpoints, or it can be derived.
        # Fallback to general price field if avgPrice is empty or zero.
        avg_price = response.get("avgPrice") or response.get("price")
        table.add_row("avgPrice", str(avg_price) if float(avg_price or 0) > 0 else "N/A")
        table.add_row("symbol", str(response.get("symbol")))
        table.add_row("side", str(response.get("side")))
        table.add_row("type", str(response.get("type")))
        table.add_row("timeInForce", str(response.get("timeInForce")))
        
        console.print(table)
    else:
        console.print("\n[bold red][FAILURE] Order execution failed![/bold red]")
        if "error_code" in response:
            console.print(f"[bold red]Binance API Code:[/bold red] {response['error_code']}")
            console.print(f"[bold red]Message:[/bold red] {response['error_msg']}")
        else:
            console.print(f"[bold red]Details:[/bold red] {response['error_msg']}")

def interactive_wizard(config: dict):
    """Interactive CLI menu wizard for placing orders."""
    console.print(Panel(
        "[bold green]Binance Futures Testnet Trading Wizard (USDT-M)[/bold green]\n"
        "Configure and execute orders with live testnet verification.",
        title="[bold yellow]Binance Futures Bot[/bold yellow]",
        border_style="green"
    ))
    
    api_key = config["api_key"]
    api_secret = config["api_secret"]
    
    # Prompt for credentials if not loaded
    if not api_key or not api_secret:
        console.print("[yellow]Warning: API Credentials not found in .env or arguments.[/yellow]")
        api_key = Prompt.ask("Enter your Binance Futures Testnet API Key", password=True)
        api_secret = Prompt.ask("Enter your Binance Futures Testnet API Secret", password=True)
        if not api_key or not api_secret:
            console.print("[bold red]Error: API credentials are required to run the bot.[/bold red]")
            sys.exit(1)
            
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
    client.synchronize_time()
    
    if not client.ping():
        console.print("[bold red]Error: Could not ping Binance Futures Testnet. Verify network or API key authorization.[/bold red]")
        sys.exit(1)
        
    # Step 1: Symbol
    symbol_opts = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "Other (Custom)"]
    console.print("\n[bold cyan]1. Select Trading Pair[/bold cyan]")
    for idx, opt in enumerate(symbol_opts, 1):
        console.print(f"  [bold green]{idx})[/bold green] {opt}")
        
    choice = Prompt.ask("Select choice", choices=[str(i) for i in range(1, len(symbol_opts) + 1)], default="1")
    if choice == str(len(symbol_opts)):
        symbol = Prompt.ask("Enter custom symbol (e.g. XRPUSDT)")
    else:
        symbol = symbol_opts[int(choice) - 1]
        
    try:
        symbol = validate_symbol(symbol)
    except ValueError as e:
        console.print(f"[bold red]Validation error: {e}[/bold red]")
        return

    # Step 2: Side
    console.print("\n[bold cyan]2. Select Side[/bold cyan]")
    side = Prompt.ask("Side", choices=["BUY", "SELL"], default="BUY")
    
    # Step 3: Type
    console.print("\n[bold cyan]3. Select Order Type[/bold cyan]")
    order_type = Prompt.ask("Order Type", choices=["MARKET", "LIMIT"], default="MARKET")
    
    # Step 4: Quantity
    console.print("\n[bold cyan]4. Enter Quantity[/bold cyan]")
    while True:
        qty_str = Prompt.ask(f"Quantity (positive float, e.g. for {symbol})")
        try:
            quantity = validate_quantity(qty_str)
            break
        except ValueError as e:
            console.print(f"[bold red]{e}[/bold red]")
            
    # Step 5: Price
    price = None
    if order_type == "LIMIT":
        console.print("\n[bold cyan]5. Enter Price[/bold cyan]")
        while True:
            price_str = Prompt.ask("Limit Price")
            try:
                price = validate_price(price_str, order_type)
                break
            except ValueError as e:
                console.print(f"[bold red]{e}[/bold red]")
                
    # Display Order request summary
    console.print()
    show_order_summary(symbol, side, order_type, quantity, price)
    
    # Execute confirmation
    confirm = Confirm.ask("\nSubmit this order to Binance Futures Testnet?", default=True)
    if confirm:
        execute_and_display(client, symbol, side, order_type, quantity, price)
    else:
        console.print("[yellow]Order execution cancelled by user.[/yellow]")

@click.group(invoke_without_command=True)
@click.option("--api-key", help="Binance Testnet API Key override")
@click.option("--api-secret", help="Binance Testnet API Secret override")
@click.option("--log-file", default="trading_bot.log", help="Log file path")
@click.pass_context
def main(ctx, api_key, api_secret, log_file):
    """
    Binance Futures Testnet (USDT-M) Trading Bot.
    Runs interactive wizard by default if no subcommand is provided.
    """
    # Setup logger
    logger = setup_logging(log_file)
    
    # Credentials search (argument -> env variable)
    final_key = api_key or os.getenv("BINANCE_API_KEY")
    final_secret = api_secret or os.getenv("BINANCE_API_SECRET")
    
    ctx.obj = {
        "api_key": final_key,
        "api_secret": final_secret,
        "log_file": log_file,
        "logger": logger
    }
    
    if ctx.invoked_subcommand is None:
        # Launch wizard
        try:
            interactive_wizard(ctx.obj)
        except KeyboardInterrupt:
            console.print("\n[yellow]Bot terminated by user (KeyboardInterrupt).[/yellow]")
            sys.exit(0)

@main.command(name="place")
@click.option("--symbol", "-s", required=True, help="Symbol name (e.g. BTCUSDT)")
@click.option("--side", "-d", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="Side (BUY/SELL)")
@click.option("--type", "-t", "order_type", required=True, type=click.Choice(["MARKET", "LIMIT"], case_sensitive=False), help="Order Type (MARKET/LIMIT)")
@click.option("--qty", "-q", "quantity", required=True, help="Quantity to trade")
@click.option("--price", "-p", help="Price (required for LIMIT orders)")
@click.pass_obj
def place_command(config, symbol, side, order_type, quantity, price):
    """Place a Futures order directly via argument flags."""
    api_key = config["api_key"]
    api_secret = config["api_secret"]
    
    if not api_key or not api_secret:
        console.print("[bold red]Error: API Key and API Secret are required. Provide them in a .env file or use --api-key and --api-secret options.[/bold red]")
        sys.exit(1)
        
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
    client.synchronize_time()
    
    # 1. Validation
    try:
        valid_symbol = validate_symbol(symbol)
        valid_side = validate_side(side)
        valid_type = validate_type(order_type)
        valid_qty = validate_quantity(quantity)
        valid_price = validate_price(price, valid_type)
    except ValueError as e:
        console.print(f"[bold red]Validation error: {e}[/bold red]")
        sys.exit(1)
        
    # 2. Summary
    show_order_summary(valid_symbol, valid_side, valid_type, valid_qty, valid_price)
    
    # 3. Execution
    execute_and_display(client, valid_symbol, valid_side, valid_type, valid_qty, valid_price)

if __name__ == "__main__":
    main()
