import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from colorama import Fore, Back, Style, init

from config import Config
from bitget_client import BitgetClient
from market_data import MarketDataHandler
from trading_strategy import RSIStrategy, MACDStrategy, CombinedStrategy, Signal
from risk_manager import RiskManager

# Initialize colorama for colored output
init(autoreset=True)

class TradingBot:
    """Main trading bot class that orchestrates all components"""
    
    def __init__(self, strategy_name: str = "combined"):
        """Initialize the trading bot"""
        self.setup_logging()
        self.logger.info("Initializing Trading Bot...")
        
        # Initialize components
        self.client = BitgetClient()
        self.market_data_handler = MarketDataHandler(self.client)
        self.risk_manager = RiskManager(self.client)
        
        # Initialize strategy
        self.strategy = self._initialize_strategy(strategy_name)
        
        # Bot state
        self.is_running = False
        self.last_signal_time = {}
        self.min_signal_interval = 300  # 5 minutes between signals for same pair
        
        self.logger.info(f"Trading Bot initialized with {self.strategy.name}")
    
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('trading_bot.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def _initialize_strategy(self, strategy_name: str):
        """Initialize trading strategy based on name"""
        strategies = {
            'rsi': RSIStrategy(self.market_data_handler),
            'macd': MACDStrategy(self.market_data_handler),
            'combined': CombinedStrategy(self.market_data_handler)
        }
        
        strategy = strategies.get(strategy_name.lower())
        if not strategy:
            self.logger.warning(f"Unknown strategy '{strategy_name}', using combined strategy")
            strategy = strategies['combined']
        
        return strategy
    
    def print_colored(self, message: str, color: str = Fore.WHITE):
        """Print colored message"""
        print(f"{color}{message}{Style.RESET_ALL}")
    
    def get_account_balance(self) -> float:
        """Get available balance for trading"""
        try:
            balance_response = self.client.get_balance()
            if balance_response.get('code') == '00000' and balance_response.get('data'):
                # Find USDT balance
                for asset in balance_response['data']:
                    if asset['coin'] == 'USDT':
                        return float(asset['available'])
            return 0.0
        except Exception as e:
            self.logger.error(f"Error getting balance: {e}")
            return 0.0
    
    def execute_trade(self, symbol: str, signal: Signal, signal_info: Dict[str, Any]) -> bool:
        """Execute a trade based on signal"""
        try:
            current_price = self.market_data_handler.get_current_price(symbol)
            balance = self.get_account_balance()
            
            if balance < 10:  # Minimum balance check
                self.logger.warning("Insufficient balance for trading")
                return False
            
            # Calculate position size
            position_size = self.strategy.get_position_size(signal, current_price, balance)
            
            if position_size == 0:
                self.logger.info("Position size calculated as 0, skipping trade")
                return False
            
            # Validate position size with risk manager
            if not self.risk_manager.validate_position_size(position_size, current_price, balance):
                self.logger.warning("Position size validation failed")
                return False
            
            # Place order
            side = signal.value  # 'buy' or 'sell'
            order_response = self.client.place_order(
                symbol=symbol,
                side=side,
                order_type='market',
                size=str(position_size)
            )
            
            if order_response.get('code') == '00000':
                self.logger.info(f"Order placed successfully: {side} {position_size} {symbol} at ~{current_price}")
                
                # Add position to risk manager
                self.risk_manager.add_position(symbol, side, position_size, current_price)
                
                self.print_colored(
                    f"✅ TRADE EXECUTED: {side.upper()} {position_size} {symbol} at {current_price}",
                    Fore.GREEN
                )
                return True
            else:
                self.logger.error(f"Order failed: {order_response}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error executing trade: {e}")
            return False
    
    def check_and_handle_exits(self, symbol: str):
        """Check and handle stop loss / take profit exits"""
        try:
            current_price = self.market_data_handler.get_current_price(symbol)
            
            # Update position prices
            for position_key in list(self.risk_manager.positions.keys()):
                if symbol in position_key:
                    side = position_key.split('_')[1]
                    self.risk_manager.update_position_price(symbol, side, current_price)
            
            # Check stop loss triggers
            stop_loss_positions = self.risk_manager.check_stop_loss_triggers()
            for position in stop_loss_positions:
                self.logger.info(f"Stop loss triggered for {position.symbol} {position.side}")
                
                # Place opposite order to close position
                close_side = 'sell' if position.side == 'buy' else 'buy'
                order_response = self.client.place_order(
                    symbol=position.symbol,
                    side=close_side,
                    order_type='market',
                    size=str(position.size)
                )
                
                if order_response.get('code') == '00000':
                    self.print_colored(
                        f"🛑 STOP LOSS: Closed {position.side} position for {position.symbol}",
                        Fore.RED
                    )
                    self.risk_manager.remove_position(position.symbol, position.side)
            
            # Check take profit triggers
            take_profit_positions = self.risk_manager.check_take_profit_triggers()
            for position in take_profit_positions:
                self.logger.info(f"Take profit triggered for {position.symbol} {position.side}")
                
                # Place opposite order to close position
                close_side = 'sell' if position.side == 'buy' else 'buy'
                order_response = self.client.place_order(
                    symbol=position.symbol,
                    side=close_side,
                    order_type='market',
                    size=str(position.size)
                )
                
                if order_response.get('code') == '00000':
                    self.print_colored(
                        f"🎯 TAKE PROFIT: Closed {position.side} position for {position.symbol}",
                        Fore.GREEN
                    )
                    self.risk_manager.remove_position(position.symbol, position.side)
                    
        except Exception as e:
            self.logger.error(f"Error checking exits: {e}")
    
    def analyze_symbol(self, symbol: str):
        """Analyze a symbol and potentially execute trades"""
        try:
            # Check if enough time has passed since last signal
            current_time = time.time()
            last_signal = self.last_signal_time.get(symbol, 0)
            
            if current_time - last_signal < self.min_signal_interval:
                return
            
            # Generate signal
            signal, signal_info = self.strategy.generate_signal(symbol)
            
            # Log signal information
            self.logger.info(f"{symbol} - Signal: {signal.value}, Info: {signal_info.get('reason', 'N/A')}")
            
            # Print signal info
            if signal == Signal.BUY:
                self.print_colored(f"📈 {symbol}: BUY signal - {signal_info.get('reason')}", Fore.GREEN)
            elif signal == Signal.SELL:
                self.print_colored(f"📉 {symbol}: SELL signal - {signal_info.get('reason')}", Fore.RED)
            else:
                self.print_colored(f"➡️ {symbol}: HOLD - {signal_info.get('reason')}", Fore.YELLOW)
            
            # Execute trade if signal is not HOLD
            if signal != Signal.HOLD:
                if self.execute_trade(symbol, signal, signal_info):
                    self.last_signal_time[symbol] = current_time
            
            # Check for exit conditions
            self.check_and_handle_exits(symbol)
            
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
    
    def print_status(self):
        """Print current bot status"""
        try:
            balance = self.get_account_balance()
            portfolio_pnl = self.risk_manager.get_portfolio_pnl()
            positions = self.risk_manager.get_position_summary()
            
            print("\n" + "="*60)
            self.print_colored("🤖 TRADING BOT STATUS", Fore.CYAN)
            print("="*60)
            
            self.print_colored(f"💰 Balance: ${balance:.2f} USDT", Fore.WHITE)
            self.print_colored(f"📊 Total P&L: ${portfolio_pnl['total_pnl']:.2f}", 
                              Fore.GREEN if portfolio_pnl['total_pnl'] >= 0 else Fore.RED)
            self.print_colored(f"📈 Positions: {portfolio_pnl['position_count']}", Fore.WHITE)
            
            if positions:
                print("\n📋 ACTIVE POSITIONS:")
                for pos in positions:
                    pnl_color = Fore.GREEN if pos['pnl'] >= 0 else Fore.RED
                    self.print_colored(
                        f"  {pos['symbol']} {pos['side'].upper()}: {pos['size']:.4f} @ ${pos['entry_price']:.4f} "
                        f"(P&L: ${pos['pnl']:.2f})", pnl_color
                    )
            
            print("="*60)
            
        except Exception as e:
            self.logger.error(f"Error printing status: {e}")
    
    def run(self, symbols: list = None, check_interval: int = 60):
        """Run the trading bot"""
        if symbols is None:
            symbols = [Config.TRADING_PAIR]
        
        self.is_running = True
        self.print_colored("🚀 Starting Trading Bot...", Fore.GREEN)
        self.logger.info(f"Bot started with symbols: {symbols}, check interval: {check_interval}s")
        
        try:
            while self.is_running:
                self.print_colored(f"\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Analyzing markets...", Fore.BLUE)
                
                for symbol in symbols:
                    self.analyze_symbol(symbol)
                    time.sleep(2)  # Small delay between symbols
                
                self.print_status()
                
                # Wait for next iteration
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            self.print_colored("\n⏹️ Stopping bot...", Fore.YELLOW)
            self.is_running = False
        except Exception as e:
            self.logger.error(f"Bot error: {e}")
            self.is_running = False
    
    def stop(self):
        """Stop the trading bot"""
        self.is_running = False
        self.print_colored("⏹️ Trading bot stopped", Fore.YELLOW)
