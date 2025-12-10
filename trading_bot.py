import time
import logging
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime
from colorama import Fore, Back, Style, init

from config import Config
from bitget_client import BitgetClient
from market_data import MarketDataHandler
from trading_strategy import (RSIStrategy, MACDStrategy, CombinedStrategy, Signal)
from advanced_strategies import (BollingerBandStrategy, MeanReversionStrategy, 
                                GridTradingStrategy, MomentumBreakoutStrategy, 
                                AdvancedCombinedStrategy)
from risk_manager import RiskManager
from websocket_client import BitgetWebSocketClient
from advanced_strategies import AdvancedPortfolioManager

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
        
        # Initialize WebSocket client for real-time data
        self.ws_client = None
        self.websocket_enabled = False
        
        # Initialize advanced portfolio manager
        self.portfolio_manager = AdvancedPortfolioManager(self.client)
        
        # Initialize strategy
        self.strategy = self._initialize_strategy(strategy_name)
        
        # Bot state
        self.is_running = False
        self.last_signal_time = {}
        self.min_signal_interval = 300  # 5 minutes between signals for same pair
        self.advanced_mode = True  # Enable advanced features by default
        
        self.logger.info(f"Trading Bot initialized with {self.strategy.name} (Advanced Mode)")
    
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
            'combined': CombinedStrategy(self.market_data_handler),
            'advanced_combined': AdvancedCombinedStrategy(self.market_data_handler),
            'bollinger': BollingerBandStrategy(self.market_data_handler),
            'mean_reversion': MeanReversionStrategy(self.market_data_handler),
            'grid': GridTradingStrategy(self.market_data_handler),
            'momentum': MomentumBreakoutStrategy(self.market_data_handler)
        }
        
        strategy = strategies.get(strategy_name.lower())
        if not strategy:
            self.logger.warning(f"Unknown strategy '{strategy_name}', using advanced_combined strategy")
            strategy = strategies['advanced_combined']
        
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
    
    async def enable_websocket(self, symbols: list):
        """Enable WebSocket for real-time data"""
        try:
            self.ws_client = BitgetWebSocketClient()
            await self.ws_client.connect()
            
            # Subscribe to tickers for all symbols
            for symbol in symbols:
                await self.ws_client.subscribe_ticker(symbol, self._handle_ticker_update)
                await self.ws_client.subscribe_kline(symbol, '5m', self._handle_kline_update)
            
            self.websocket_enabled = True
            self.print_colored("🔌 WebSocket connection enabled", Fore.GREEN)
            
        except Exception as e:
            self.logger.error(f"Failed to enable WebSocket: {e}")
            self.print_colored(f"❌ WebSocket error: {e}", Fore.RED)
    
    async def _handle_ticker_update(self, data: Dict[str, Any]):
        """Handle real-time ticker updates"""
        try:
            symbol = data.get('instId', '')
            price = float(data.get('lastPr', 0))
            volume = float(data.get('baseVolume', 0))
            
            # Log price updates
            self.logger.debug(f"Real-time update - {symbol}: ${price:.4f} (Vol: {volume:.2f})")
            
            # Could trigger immediate analysis on significant price changes
            price_change = data.get('changeUtc8', '0')
            if price_change and abs(float(price_change)) > 2.0:  # 2% price change
                self.logger.info(f"Significant price movement in {symbol}: {price_change}%")
                # Optionally trigger immediate analysis
                
        except Exception as e:
            self.logger.error(f"Error handling ticker update: {e}")
    
    async def _handle_kline_update(self, data: Dict[str, Any]):
        """Handle real-time kline updates"""
        try:
            symbol = data.get('instId', '')
            kline_data = data.get('candle', {})
            
            # Process new candle data
            if kline_data:
                timestamp = kline_data.get('ts', '')
                open_price = float(kline_data.get('open', 0))
                high_price = float(kline_data.get('high', 0))
                low_price = float(kline_data.get('low', 0))
                close_price = float(kline_data.get('close', 0))
                volume = float(kline_data.get('baseVolume', 0))
                
                self.logger.debug(f"New candle - {symbol}: O:{open_price:.4f} H:{high_price:.4f} "
                                f"L:{low_price:.4f} C:{close_price:.4f} V:{volume:.2f}")
                
        except Exception as e:
            self.logger.error(f"Error handling kline update: {e}")
    
    def get_advanced_status(self) -> Dict[str, Any]:
        """Get comprehensive bot status including advanced metrics"""
        try:
            balance = self.get_account_balance()
            portfolio_pnl = self.risk_manager.get_portfolio_pnl()
            positions = self.risk_manager.get_position_summary()
            
            # Get portfolio metrics
            if hasattr(self, 'portfolio_manager') and positions:
                portfolio_metrics = self.portfolio_manager.calculate_portfolio_metrics(positions)
            else:
                portfolio_metrics = {}
            
            return {
                'timestamp': datetime.now().isoformat(),
                'is_running': self.is_running,
                'strategy': self.strategy.name,
                'websocket_enabled': self.websocket_enabled,
                'balance': balance,
                'portfolio_pnl': portfolio_pnl,
                'portfolio_metrics': portfolio_metrics,
                'positions': positions,
                'active_symbols': len([p for p in positions if p['size'] > 0]),
                'last_signals': dict(self.last_signal_time),
                'advanced_mode': self.advanced_mode
            }
            
        except Exception as e:
            self.logger.error(f"Error getting advanced status: {e}")
            return {}
    
    def analyze_with_advanced_indicators(self, symbol: str) -> Dict[str, Any]:
        """Perform comprehensive analysis using all advanced indicators"""
        try:
            # Get kline data
            df = self.market_data_handler.get_klines_dataframe(symbol, '5m', 150)
            if len(df) < 50:
                return {'error': 'Insufficient data'}
            
            # Add all technical indicators
            df = self.market_data_handler.add_technical_indicators(df)
            
            # Get comprehensive signals
            comprehensive_signals = self.market_data_handler.get_comprehensive_signals(symbol, df)
            
            # Get orderbook analysis
            orderbook_analysis = self.market_data_handler.get_orderbook_analysis(symbol)
            
            # Get current price
            current_price = self.market_data_handler.get_current_price(symbol)
            
            # Prepare comprehensive analysis
            latest = df.iloc[-1]
            
            analysis = {
                'symbol': symbol,
                'timestamp': datetime.now().isoformat(),
                'current_price': current_price,
                'technical_indicators': {
                    'rsi': latest.get('rsi', 0),
                    'macd': latest.get('macd', 0),
                    'macd_signal': latest.get('macd_signal', 0),
                    'stoch_k': latest.get('stoch_k', 0),
                    'stoch_d': latest.get('stoch_d', 0),
                    'williams_r': latest.get('williams_r', 0),
                    'atr': latest.get('atr', 0),
                    'bb_position': (latest.get('close', 0) - latest.get('bb_lower', 0)) / 
                                 (latest.get('bb_upper', 0) - latest.get('bb_lower', 1)) if latest.get('bb_upper', 0) != latest.get('bb_lower', 0) else 0,
                    'volume_ratio': latest.get('volume_ratio', 1)
                },
                'comprehensive_signals': comprehensive_signals,
                'orderbook_analysis': orderbook_analysis,
                'market_conditions': {
                    'volatility': latest.get('atr', 0) / current_price if current_price > 0 else 0,
                    'trend': 'up' if latest.get('sma_20', 0) > latest.get('sma_50', 0) else 'down',
                    'momentum': 'strong' if abs(latest.get('macd', 0)) > 0.001 else 'weak'
                }
            }
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error in advanced analysis: {e}")
            return {'error': str(e)}
    
    def run_async_websocket_mode(self, symbols: list, check_interval: int = 60):
        """Run bot with WebSocket integration for real-time data"""
        async def run_bot():
            try:
                # Enable WebSocket
                await self.enable_websocket(symbols)
                
                # Run main trading loop with WebSocket
                while self.is_running:
                    # Check for any pending analysis
                    self.print_colored(f"\n🔌 Real-time Analysis - {datetime.now().strftime('%H:%M:%S')}", Fore.CYAN)
                    
                    # Perform regular analysis updates
                    for symbol in symbols:
                        if self.last_signal_time.get(symbol, 0) + self.min_signal_interval < time.time():
                            analysis = self.analyze_with_advanced_indicators(symbol)
                            
                            if 'error' not in analysis:
                                # Check for immediate trading opportunities
                                if analysis['comprehensive_signals'].get('strength', 0) > 2:
                                    signal = Signal.BUY if analysis['comprehensive_signals']['strength'] > 0 else Signal.SELL
                                    signal_info = analysis['comprehensive_signals']
                                    
                                    self.print_colored(f"⚡ Quick Signal - {symbol}: {signal.value}", 
                                                     Fore.GREEN if signal == Signal.BUY else Fore.RED)
                                    
                                    if self.execute_trade(symbol, signal, signal_info):
                                        self.last_signal_time[symbol] = time.time()
                    
                    # Check exits
                    for symbol in symbols:
                        self.check_and_handle_exits(symbol)
                    
                    # Print status
                    self.print_status()
                    
                    # Wait before next iteration
                    await asyncio.sleep(check_interval)
                    
            except KeyboardInterrupt:
                self.print_colored("\n⏹️ Stopping WebSocket bot...", Fore.YELLOW)
                self.is_running = False
            except Exception as e:
                self.logger.error(f"WebSocket bot error: {e}")
            finally:
                if self.ws_client:
                    await self.ws_client.disconnect()
        
        # Run the async bot
        asyncio.run(run_bot())
