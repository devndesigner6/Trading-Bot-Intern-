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
from bot.orders import place_order, get_balance, get_positions
from bot.logging_config import setup_logging
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_type,
    validate_quantity,
    validate_price,
    validate_stop_price
)

console = Console()

def show_order_summary(symbol: str, side: str, order_type: str, quantity: float, price: float | None, stop_price: float | None = None):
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
    if stop_price is not None:
        summary_text += f"[bold]Stop Price:[/bold]   {stop_price}\n"
        
    console.print(Panel(summary_text, title="[bold cyan]Order Request Summary[/bold cyan]", border_style="cyan"))

def check_and_display_balance(client: BinanceFuturesClient):
    """Queries the user's testnet wallet balance and renders it in a beautiful table."""
    with console.status("[bold yellow]Querying account balance from Testnet...[/bold yellow]"):
        try:
            balances = get_balance(client)
            success = True
        except Exception as e:
            console.print(f"[bold red]Error fetching balances: {e}[/bold red]")
            success = False
            
    if success:
        # Filter for USDT asset
        usdt_balance = next((b for b in balances if b.get("asset") == "USDT"), None)
        
        table = Table(title="[bold green]Binance Futures USDT Wallet Status (USDT-M)[/bold green]", show_header=True, header_style="bold magenta")
        table.add_column("Property", style="dim")
        table.add_column("Value (USDT)", style="bold green")
        
        if usdt_balance:
            table.add_row("Total Wallet Balance", f"{float(usdt_balance.get('balance', 0)):,.4f}")
            table.add_row("Available Balance", f"{float(usdt_balance.get('availableBalance', 0)):,.4f}")
            table.add_row("Max Withdraw Amount", f"{float(usdt_balance.get('maxWithdrawAmount', 0)):,.4f}")
            unrealized_pnl = float(usdt_balance.get('crossUnPnl', 0))
            pnl_style = "green" if unrealized_pnl >= 0 else "red"
            table.add_row("Unrealized Profit/Loss", f"[{pnl_style}]{unrealized_pnl:,.4f}[/{pnl_style}]")
            console.print(table)
        else:
            console.print("[yellow]No USDT balance information returned from Binance Testnet.[/yellow]")

def check_and_display_positions(client: BinanceFuturesClient):
    """Queries open positions and prints active ones in a clean table."""
    with console.status("[bold yellow]Querying active open positions from Testnet...[/bold yellow]"):
        try:
            positions = get_positions(client)
            success = True
        except Exception as e:
            console.print(f"[bold red]Error fetching positions: {e}[/bold red]")
            success = False
            
    if success:
        # Filter for active positions (amount != 0)
        active_positions = [p for p in positions if float(p.get("positionAmt", 0)) != 0]
        
        if not active_positions:
            console.print("[yellow]No active open positions on Binance Futures Testnet.[/yellow]")
            return
            
        table = Table(title="[bold green]Active Open Positions (USDT-M)[/bold green]", show_header=True, header_style="bold magenta")
        table.add_column("Symbol", style="dim")
        table.add_column("Side", style="bold")
        table.add_column("Size", style="bold white")
        table.add_column("Entry Price", style="bold white")
        table.add_column("Mark Price", style="bold white")
        table.add_column("Leverage", style="bold white")
        table.add_column("Unrealized PnL", style="bold")
        
        for p in active_positions:
            symbol = p.get("symbol")
            size = float(p.get("positionAmt", 0))
            side = "LONG" if size > 0 else "SHORT"
            side_style = "green" if size > 0 else "red"
            entry = float(p.get("entryPrice", 0))
            mark = float(p.get("markPrice", 0))
            lev = p.get("leverage")
            pnl = float(p.get("unRealizedProfit", 0))
            pnl_style = "green" if pnl >= 0 else "red"
            
            table.add_row(
                symbol,
                f"[{side_style}]{side}[/{side_style}]",
                f"{abs(size)}",
                f"{entry:,.2f}",
                f"{mark:,.2f}",
                f"{lev}x",
                f"[{pnl_style}]{pnl:,.4f}[/{pnl_style}]"
            )
        console.print(table)

def execute_and_display(client: BinanceFuturesClient, symbol: str, side: str, order_type: str, quantity: float, price: float | None, stop_price: float | None = None):
    """Executes the order and renders a rich visual table of results or errors."""
    with console.status("[bold yellow]Submitting order to Binance Futures Testnet...[/bold yellow]"):
        try:
            response = place_order(
                client=client,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price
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
        
        avg_price = response.get("avgPrice") or response.get("price")
        table.add_row("avgPrice", str(avg_price) if float(avg_price or 0) > 0 else "N/A")
        table.add_row("symbol", str(response.get("symbol")))
        table.add_row("side", str(response.get("side")))
        table.add_row("type", str(response.get("type")))
        
        if response.get("stopPrice") and float(response.get("stopPrice")) > 0:
            table.add_row("stopPrice", str(response.get("stopPrice")))
            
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
    """Interactive CLI menu wizard for placing orders and querying information."""
    console.print(Panel(
        "[bold green]Binance Futures Testnet Trading Wizard (USDT-M)[/bold green]\n"
        "Configure orders, view balances, and check open positions live.",
        title="[bold yellow]Binance Futures Bot[/bold yellow]",
        border_style="green"
    ))
    
    api_key = config["api_key"]
    api_secret = config["api_secret"]
    
    # Prompt for credentials if not loaded
    if not api_key or not api_secret:
        console.print("[yellow]Warning: API Credentials not found in .env or arguments.[/yellow]")
        api_key = Prompt.ask("Enter your API Key", password=True)
        api_secret = Prompt.ask("Enter your API Secret", password=True)
        if not api_key or not api_secret:
            console.print("[bold red]Error: API credentials are required to run the bot.[/bold red]")
            sys.exit(1)
            
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
    client.synchronize_time()
    
    if not client.ping():
        console.print("[bold red]Error: Could not ping Binance Futures Testnet. Verify network or API key authorization.[/bold red]")
        sys.exit(1)
        
    while True:
        console.print("\n[bold cyan]=== Trading Bot Main Menu ===[/bold cyan]")
        console.print("  [bold green]1)[/bold green] Place an Order")
        console.print("  [bold green]2)[/bold green] Check Wallet Balance")
        console.print("  [bold green]3)[/bold green] View Open Positions")
        console.print("  [bold green]4)[/bold green] Test Connection (Ping)")
        console.print("  [bold green]5)[/bold green] Exit")
        
        choice = Prompt.ask("Select an option", choices=["1", "2", "3", "4", "5"], default="1")
        
        if choice == "5":
            console.print("[yellow]Exiting trading wizard. Goodbye![/yellow]")
            break
            
        elif choice == "4":
            if client.ping():
                console.print("[bold green]Connection status: ONLINE[/bold green]")
            else:
                console.print("[bold red]Connection status: OFFLINE[/bold red]")
                
        elif choice == "3":
            check_and_display_positions(client)
            
        elif choice == "2":
            check_and_display_balance(client)
            
        elif choice == "1":
            # Placement wizard flow
            # Step 1: Symbol
            symbol_opts = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "Other (Custom)"]
            console.print("\n[bold cyan]--> Select Trading Pair[/bold cyan]")
            for idx, opt in enumerate(symbol_opts, 1):
                console.print(f"  [bold green]{idx})[/bold green] {opt}")
                
            pair_choice = Prompt.ask("Select choice", choices=[str(i) for i in range(1, len(symbol_opts) + 1)], default="1")
            if pair_choice == str(len(symbol_opts)):
                symbol = Prompt.ask("Enter custom symbol (e.g. XRPUSDT)")
            else:
                symbol = symbol_opts[int(pair_choice) - 1]
                
            try:
                symbol = validate_symbol(symbol)
            except ValueError as e:
                console.print(f"[bold red]Validation error: {e}[/bold red]")
                continue

            # Step 2: Side
            side = Prompt.ask("Side", choices=["BUY", "SELL"], default="BUY")
            
            # Step 3: Type
            order_type = Prompt.ask("Order Type", choices=["MARKET", "LIMIT", "STOP_MARKET"], default="MARKET")
            
            # Step 4: Quantity
            while True:
                qty_str = Prompt.ask(f"Quantity (positive float, e.g. for {symbol})")
                try:
                    quantity = validate_quantity(qty_str)
                    break
                except ValueError as e:
                    console.print(f"[bold red]{e}[/bold red]")
                    
            # Step 5: Price (for LIMIT)
            price = None
            if order_type == "LIMIT":
                while True:
                    price_str = Prompt.ask("Limit Price")
                    try:
                        price = validate_price(price_str, order_type)
                        break
                    except ValueError as e:
                        console.print(f"[bold red]{e}[/bold red]")
                        
            # Step 6: Stop Price (for STOP_MARKET)
            stop_price = None
            if order_type == "STOP_MARKET":
                while True:
                    stop_price_str = Prompt.ask("Trigger Price (stopPrice)")
                    try:
                        stop_price = validate_stop_price(stop_price_str, order_type)
                        break
                    except ValueError as e:
                        console.print(f"[bold red]{e}[/bold red]")
                        
            # Summary and confirm
            console.print()
            show_order_summary(symbol, side, order_type, quantity, price, stop_price)
            
            confirm = Confirm.ask("\nSubmit this order to Binance Futures Testnet?", default=True)
            if confirm:
                execute_and_display(client, symbol, side, order_type, quantity, price, stop_price)
            else:
                console.print("[yellow]Order execution cancelled.[/yellow]")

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
    logger = setup_logging(log_file)
    
    final_key = api_key or os.getenv("BINANCE_API_KEY")
    final_secret = api_secret or os.getenv("BINANCE_API_SECRET")
    
    ctx.obj = {
        "api_key": final_key,
        "api_secret": final_secret,
        "log_file": log_file,
        "logger": logger
    }
    
    if ctx.invoked_subcommand is None:
        try:
            interactive_wizard(ctx.obj)
        except KeyboardInterrupt:
            console.print("\n[yellow]Bot terminated by user (KeyboardInterrupt).[/yellow]")
            sys.exit(0)

@main.command(name="balance")
@click.pass_obj
def balance_command(config):
    """Fetch and display the current USDT wallet balance on Testnet."""
    api_key = config["api_key"]
    api_secret = config["api_secret"]
    
    if not api_key or not api_secret:
        console.print("[bold red]Error: API Key and API Secret are required. Configure them in a .env file.[/bold red]")
        sys.exit(1)
        
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
    client.synchronize_time()
    
    check_and_display_balance(client)

@main.command(name="positions")
@click.pass_obj
def positions_command(config):
    """Fetch and display active open positions on Testnet."""
    api_key = config["api_key"]
    api_secret = config["api_secret"]
    
    if not api_key or not api_secret:
        console.print("[bold red]Error: API Key and API Secret are required. Configure them in a .env file.[/bold red]")
        sys.exit(1)
        
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, base_url=base_url)
    client.synchronize_time()
    
    check_and_display_positions(client)

@main.command(name="place")
@click.option("--symbol", "-s", required=True, help="Symbol name (e.g. BTCUSDT)")
@click.option("--side", "-d", required=True, type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="Side (BUY/SELL)")
@click.option("--type", "-t", "order_type", required=True, type=click.Choice(["MARKET", "LIMIT", "STOP_MARKET"], case_sensitive=False), help="Order Type (MARKET/LIMIT/STOP_MARKET)")
@click.option("--qty", "-q", "quantity", required=True, help="Quantity to trade")
@click.option("--price", "-p", help="Price (required for LIMIT orders)")
@click.option("--stop-price", "-sp", help="Stop trigger price (required for STOP_MARKET orders)")
@click.pass_obj
def place_command(config, symbol, side, order_type, quantity, price, stop_price):
    """Place a Futures order directly via argument flags."""
    api_key = config["api_key"]
    api_secret = config["api_secret"]
    
    if not api_key or not api_secret:
        console.print("[bold red]Error: API Key and API Secret are required. Provide them in a .env file.[/bold red]")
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
        valid_stop_price = validate_stop_price(stop_price, valid_type)
    except ValueError as e:
        console.print(f"[bold red]Validation error: {e}[/bold red]")
        sys.exit(1)
        
    # 2. Summary
    show_order_summary(valid_symbol, valid_side, valid_type, valid_qty, valid_price, valid_stop_price)
    
    # 3. Execution
    execute_and_display(client, valid_symbol, valid_side, valid_type, valid_qty, valid_price, valid_stop_price)

if __name__ == "__main__":
    main()
