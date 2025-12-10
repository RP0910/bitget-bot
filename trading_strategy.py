import pandas as pd
from typing import Dict, Any, Optional, Tuple
from config import Config
from market_data import MarketDataHandler
from signal_enum import Signal

class TradingStrategy:
    """Base class for trading strategies"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        self.market_data_handler = market_data_handler
        self.name = "Base Strategy"
        
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate trading signal. Should be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement generate_signal method")
    
    def get_position_size(self, signal: Signal, current_price: float, balance: float) -> float:
        """Calculate position size based on risk management rules"""
        if signal == Signal.HOLD:
            return 0
        
        # Use percentage of available balance
        max_position_value = balance * 0.1  # Use 10% of balance
        position_size = min(max_position_value / current_price, Config.MAX_POSITION_SIZE)
        
        return round(position_size, 8)  # Round to 8 decimal places

class RSIStrategy(TradingStrategy):
    """RSI-based trading strategy"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "RSI Strategy"
        self.rsi_period = Config.RSI_PERIOD
        self.rsi_oversold = Config.RSI_OVERSOLD
        self.rsi_overbought = Config.RSI_OVERBOUGHT
        
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate signal based on RSI indicator"""
        try:
            # Get recent price data
            df = self.market_data_handler.get_klines_dataframe(symbol, '5m', 100)
            df = self.market_data_handler.add_technical_indicators(df)
            
            if len(df) < self.rsi_period:
                return Signal.HOLD, {"reason": "Insufficient data for RSI calculation"}
            
            # Get latest RSI value
            current_rsi = df['rsi'].iloc[-1]
            previous_rsi = df['rsi'].iloc[-2] if len(df) > 1 else current_rsi
            
            # Get current price and trend
            current_price = df['close'].iloc[-1]
            sma_20 = df['sma_20'].iloc[-1] if not pd.isna(df['sma_20'].iloc[-1]) else current_price
            
            signal_info = {
                "rsi": current_rsi,
                "previous_rsi": previous_rsi,
                "price": current_price,
                "sma_20": sma_20,
                "reason": ""
            }
            
            # Generate signals
            if current_rsi < self.rsi_oversold and previous_rsi >= current_rsi:
                # RSI is oversold and declining - potential buy signal
                signal_info["reason"] = f"RSI oversold ({current_rsi:.2f} < {self.rsi_oversold})"
                return Signal.BUY, signal_info
                
            elif current_rsi > self.rsi_overbought and previous_rsi <= current_rsi:
                # RSI is overbought and rising - potential sell signal
                signal_info["reason"] = f"RSI overbought ({current_rsi:.2f} > {self.rsi_overbought})"
                return Signal.SELL, signal_info
            
            else:
                signal_info["reason"] = f"RSI neutral ({current_rsi:.2f})"
                return Signal.HOLD, signal_info
                
        except Exception as e:
            return Signal.HOLD, {"reason": f"Error generating signal: {str(e)}"}

class MACDStrategy(TradingStrategy):
    """MACD-based trading strategy"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "MACD Strategy"
        
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate signal based on MACD crossover"""
        try:
            # Get recent price data
            df = self.market_data_handler.get_klines_dataframe(symbol, '15m', 100)
            df = self.market_data_handler.add_technical_indicators(df)
            
            if len(df) < 26:  # MACD needs at least 26 periods
                return Signal.HOLD, {"reason": "Insufficient data for MACD calculation"}
            
            # Get latest MACD values
            current_macd = df['macd'].iloc[-1]
            current_signal = df['macd_signal'].iloc[-1]
            previous_macd = df['macd'].iloc[-2]
            previous_signal = df['macd_signal'].iloc[-2]
            
            signal_info = {
                "macd": current_macd,
                "macd_signal": current_signal,
                "macd_histogram": df['macd_histogram'].iloc[-1],
                "price": df['close'].iloc[-1],
                "reason": ""
            }
            
            # Check for bullish crossover (MACD crosses above signal)
            if previous_macd <= previous_signal and current_macd > current_signal:
                signal_info["reason"] = "MACD bullish crossover"
                return Signal.BUY, signal_info
            
            # Check for bearish crossover (MACD crosses below signal)
            elif previous_macd >= previous_signal and current_macd < current_signal:
                signal_info["reason"] = "MACD bearish crossover"
                return Signal.SELL, signal_info
            
            else:
                signal_info["reason"] = "No MACD crossover"
                return Signal.HOLD, signal_info
                
        except Exception as e:
            return Signal.HOLD, {"reason": f"Error generating signal: {str(e)}"}

class CombinedStrategy(TradingStrategy):
    """Combined strategy using multiple indicators"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "Combined Strategy"
        self.rsi_strategy = RSIStrategy(market_data_handler)
        self.macd_strategy = MACDStrategy(market_data_handler)
        
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate signal based on multiple indicators"""
        try:
            # Get signals from both strategies
            rsi_signal, rsi_info = self.rsi_strategy.generate_signal(symbol)
            macd_signal, macd_info = self.macd_strategy.generate_signal(symbol)
            
            # Get orderbook analysis for additional confirmation
            orderbook_analysis = self.market_data_handler.get_orderbook_analysis(symbol)
            
            combined_info = {
                "rsi_signal": rsi_signal.value,
                "rsi_info": rsi_info,
                "macd_signal": macd_signal.value,
                "macd_info": macd_info,
                "orderbook": orderbook_analysis,
                "reason": ""
            }
            
            # Combine signals with confirmation logic
            if rsi_signal == Signal.BUY and macd_signal == Signal.BUY:
                combined_info["reason"] = "Both RSI and MACD suggest BUY"
                return Signal.BUY, combined_info
            
            elif rsi_signal == Signal.SELL and macd_signal == Signal.SELL:
                combined_info["reason"] = "Both RSI and MACD suggest SELL"
                return Signal.SELL, combined_info
            
            elif rsi_signal == Signal.BUY and macd_signal == Signal.HOLD:
                # Check orderbook imbalance for confirmation
                if orderbook_analysis.get('imbalance', 0) > 0.1:  # More bids than asks
                    combined_info["reason"] = "RSI suggests BUY, confirmed by orderbook imbalance"
                    return Signal.BUY, combined_info
                    
            elif rsi_signal == Signal.SELL and macd_signal == Signal.HOLD:
                # Check orderbook imbalance for confirmation
                if orderbook_analysis.get('imbalance', 0) < -0.1:  # More asks than bids
                    combined_info["reason"] = "RSI suggests SELL, confirmed by orderbook imbalance"
                    return Signal.SELL, combined_info
            
            combined_info["reason"] = "No clear signal from combined indicators"
            return Signal.HOLD, combined_info
            
        except Exception as e:
            return Signal.HOLD, {"reason": f"Error in combined strategy: {str(e)}"}

class AdvancedCombinedStrategy(TradingStrategy):
    """Advanced combined strategy using all indicators and strategies"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "Advanced Combined Strategy"
        
        # Initialize all strategies
        self.rsi_strategy = RSIStrategy(market_data_handler)
        self.macd_strategy = MACDStrategy(market_data_handler)
        self.bollinger_strategy = BollingerBandStrategy(market_data_handler)
        self.mean_reversion_strategy = MeanReversionStrategy(market_data_handler)
        self.momentum_strategy = MomentumBreakoutStrategy(market_data_handler)
        self.grid_strategy = GridTradingStrategy(market_data_handler)
        
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate signal using comprehensive analysis"""
        try:
            # Get signals from all strategies
            strategies_signals = []
            
            # Basic strategies
            rsi_signal, rsi_info = self.rsi_strategy.generate_signal(symbol)
            macd_signal, macd_info = self.macd_strategy.generate_signal(symbol)
            strategies_signals.append(("RSI", rsi_signal, rsi_info))
            strategies_signals.append(("MACD", macd_signal, macd_info))
            
            # Advanced strategies
            bb_signal, bb_info = self.bollinger_strategy.generate_signal(symbol)
            mr_signal, mr_info = self.mean_reversion_strategy.generate_signal(symbol)
            mom_signal, mom_info = self.momentum_strategy.generate_signal(symbol)
            grid_signal, grid_info = self.grid_strategy.generate_signal(symbol)
            
            strategies_signals.extend([
                ("Bollinger", bb_signal, bb_info),
                ("MeanReversion", mr_signal, mr_info),
                ("Momentum", mom_signal, mom_info),
                ("Grid", grid_signal, grid_info)
            ])
            
            # Get comprehensive market data analysis
            df = self.market_data_handler.get_klines_dataframe(symbol, '5m', 150)
            if len(df) >= 50:
                df = self.market_data_handler.add_technical_indicators(df)
                comprehensive_signals = self.market_data_handler.get_comprehensive_signals(symbol, df)
            else:
                comprehensive_signals = {}
            
            # Get orderbook analysis
            orderbook_analysis = self.market_data_handler.get_orderbook_analysis(symbol)
            
            # Combine all signals
            buy_votes = 0
            sell_votes = 0
            total_votes = 0
            signal_details = {}
            
            for strategy_name, signal, info in strategies_signals:
                signal_details[strategy_name] = {
                    'signal': signal.value,
                    'confidence': info.get('confidence', 0.5),
                    'reason': info.get('reason', 'No reason provided')
                }
                
                if signal == Signal.BUY:
                    buy_votes += info.get('confidence', 0.5)
                    total_votes += 1
                elif signal == Signal.SELL:
                    sell_votes += info.get('confidence', 0.5)
                    total_votes += 1
            
            # Add comprehensive signals if available
            if comprehensive_signals and 'strength' in comprehensive_signals:
                comp_strength = comprehensive_signals['strength']
                if comp_strength > 0:
                    buy_votes += comprehensive_signals.get('confidence', 0.3)
                    total_votes += 1
                elif comp_strength < 0:
                    sell_votes += comprehensive_signals.get('confidence', 0.3)
                    total_votes += 1
            
            # Determine final signal
            final_signal = Signal.HOLD
            final_reason = "No consensus among strategies"
            
            if total_votes >= 3:  # Need at least 3 votes
                if buy_votes > sell_votes * 1.2:  # 20% threshold for buy
                    final_signal = Signal.BUY
                    final_reason = f"Strong buy consensus ({buy_votes:.2f} vs {sell_votes:.2f})"
                elif sell_votes > buy_votes * 1.2:  # 20% threshold for sell
                    final_signal = Signal.SELL
                    final_reason = f"Strong sell consensus ({sell_votes:.2f} vs {buy_votes:.2f})"
                elif buy_votes > 0 and sell_votes > 0 and abs(buy_votes - sell_votes) < 0.5:
                    final_reason = f"Mixed signals - Buy: {buy_votes:.2f}, Sell: {sell_votes:.2f}"
            
            # Apply filters
            if final_signal != Signal.HOLD:
                # Volume filter
                latest_data = df.iloc[-1] if len(df) >= 50 else None
                if latest_data is not None and latest_data.get('volume_ratio', 1) < 1.2:
                    final_signal = Signal.HOLD
                    final_reason += " (Low volume filter)"
                
                # Volatility filter
                if latest_data is not None:
                    volatility = latest_data.get('atr', 0) / latest_data.get('close', 1)
                    if volatility > 0.05:  # 5% volatility threshold
                        final_signal = Signal.HOLD
                        final_reason += " (High volatility filter)"
                
                # Market conditions filter
                if orderbook_analysis:
                    spread_pct = orderbook_analysis.get('spread_percentage', 0)
                    if spread_pct > 0.5:  # 0.5% spread threshold
                        final_signal = Signal.HOLD
                        final_reason += " (Wide spread filter)"
            
            # Prepare comprehensive response
            result_info = {
                'final_signal': final_signal.value,
                'reason': final_reason,
                'buy_votes': buy_votes,
                'sell_votes': sell_votes,
                'total_votes': total_votes,
                'consensus_strength': max(buy_votes, sell_votes),
                'signal_details': signal_details,
                'comprehensive_signals': comprehensive_signals,
                'orderbook_analysis': orderbook_analysis,
                'market_conditions': {
                    'volume_ratio': latest_data.get('volume_ratio', 1) if latest_data else 1,
                    'volatility': latest_data.get('atr', 0) / latest_data.get('close', 1) if latest_data else 0,
                    'spread_percentage': orderbook_analysis.get('spread_percentage', 0)
                }
            }
            
            return final_signal, result_info
            
        except Exception as e:
            self.market_data_handler.logger.error(f"Error in advanced combined strategy: {e}")
            return Signal.HOLD, {"reason": f"Error: {str(e)}"}
