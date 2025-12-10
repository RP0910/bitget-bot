import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Tuple
from config import Config
from market_data import MarketDataHandler
from signal_enum import Signal

class AdvancedTradingStrategy:
    """Base class for advanced trading strategies"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        self.market_data_handler = market_data_handler
        self.name = "Advanced Base Strategy"
        
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate trading signal. Should be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement generate_signal method")
    
    def get_position_size(self, signal: Signal, current_price: float, balance: float, volatility: float = 0.0) -> float:
        """Calculate position size with volatility adjustment"""
        if signal == Signal.HOLD:
            return 0
        
        # Base position size (10% of balance)
        base_position_value = balance * 0.1
        base_position_size = base_position_value / current_price
        
        # Adjust for volatility (higher volatility = smaller position)
        if volatility > 0.02:  # 2% volatility threshold
            volatility_factor = 0.5  # Reduce position size by 50%
        elif volatility > 0.01:  # 1% volatility threshold
            volatility_factor = 0.75  # Reduce position size by 25%
        else:
            volatility_factor = 1.0  # No adjustment
        
        adjusted_position_size = base_position_size * volatility_factor
        position_size = min(adjusted_position_size, Config.MAX_POSITION_SIZE)
        
        return round(position_size, 8)

class BollingerBandStrategy(AdvancedTradingStrategy):
    """Bollinger Bands mean reversion strategy"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "Bollinger Bands Strategy"
    
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate signal based on Bollinger Bands"""
        try:
            df = self.market_data_handler.get_klines_dataframe(symbol, '5m', 100)
            if len(df) < 50:
                return Signal.HOLD, {'reason': 'Insufficient data'}
            
            df = self.market_data_handler.add_technical_indicators(df)
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # Signal logic
            bb_position = (latest['close'] - latest['bb_lower']) / (latest['bb_upper'] - latest['bb_lower'])
            
            signals = []
            reasons = []
            
            # Buy condition: Price near lower band and showing strength
            if latest['close'] < latest['bb_lower'] and latest['rsi'] < 35:
                signals.append(Signal.BUY)
                reasons.append("Price below lower BB + oversold RSI")
            elif bb_position < 0.1 and latest['stoch_k'] < 20:  # Bottom 10% of band
                signals.append(Signal.BUY)
                reasons.append("Price at bottom 10% of BB + oversold Stochastic")
            
            # Sell condition: Price near upper band and showing weakness
            if latest['close'] > latest['bb_upper'] and latest['rsi'] > 65:
                signals.append(Signal.SELL)
                reasons.append("Price above upper BB + overbought RSI")
            elif bb_position > 0.9 and latest['stoch_k'] > 80:  # Top 10% of band
                signals.append(Signal.SELL)
                reasons.append("Price at top 10% of BB + overbought Stochastic")
            
            # Trend confirmation
            if latest['sma_20'] > latest['sma_50']:  # Uptrend
                if Signal.BUY in signals and latest['volume_ratio'] > 1.2:
                    final_signal = Signal.BUY
                    reasons.append("Confirmed by uptrend + high volume")
                else:
                    final_signal = Signal.HOLD
            elif latest['sma_20'] < latest['sma_50']:  # Downtrend
                if Signal.SELL in signals and latest['volume_ratio'] > 1.2:
                    final_signal = Signal.SELL
                    reasons.append("Confirmed by downtrend + high volume")
                else:
                    final_signal = Signal.HOLD
            else:
                final_signal = Signal.HOLD
            
            # Additional filters
            if final_signal != Signal.HOLD:
                # Check ATR for volatility
                if latest['atr'] / latest['close'] > 0.05:  # 5% volatility threshold
                    final_signal = Signal.HOLD
                    reasons.append("High volatility filter triggered")
            
            return final_signal, {
                'reason': '; '.join(reasons) if reasons else 'No clear signal',
                'bb_position': bb_position,
                'bb_squeeze': latest['bb_upper'] - latest['bb_lower'],
                'volatility': latest['atr'] / latest['close'],
                'volume_confirmation': latest['volume_ratio'] > 1.2
            }
            
        except Exception as e:
            self.market_data_handler.logger.error(f"Error in Bollinger Band strategy: {e}")
            return Signal.HOLD, {'reason': f'Error: {str(e)}'}

class MeanReversionStrategy(AdvancedTradingStrategy):
    """Mean reversion strategy using multiple timeframes"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "Mean Reversion Strategy"
    
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate mean reversion signal"""
        try:
            # Get data from multiple timeframes
            df_5m = self.market_data_handler.get_klines_dataframe(symbol, '5m', 100)
            df_15m = self.market_data_handler.get_klines_dataframe(symbol, '15m', 50)
            
            if len(df_5m) < 50 or len(df_15m) < 50:
                return Signal.HOLD, {'reason': 'Insufficient data'}
            
            df_5m = self.market_data_handler.add_technical_indicators(df_5m)
            df_15m = self.market_data_handler.add_technical_indicators(df_15m)
            
            latest_5m = df_5m.iloc[-1]
            latest_15m = df_15m.iloc[-1]
            
            signals = []
            reasons = []
            
            # Calculate z-score (how many standard deviations from mean)
            sma_20 = latest_5m['sma_20']
            std_dev = latest_5m['close'].rolling(20).std().iloc[-1]
            z_score = (latest_5m['close'] - sma_20) / std_dev if std_dev > 0 else 0
            
            # Buy conditions (price below mean)
            if z_score < -2.0:  # 2 standard deviations below mean
                signals.append(Signal.BUY)
                reasons.append(f"Z-score {z_score:.2f} below -2.0")
            
            # Multiple timeframe confirmation
            if latest_5m['rsi'] < 30 and latest_15m['rsi'] < 40:
                signals.append(Signal.BUY)
                reasons.append("5m RSI oversold + 15m RSI oversold")
            
            if latest_5m['stoch_k'] < 20 and latest_15m['stoch_k'] < 30:
                signals.append(Signal.BUY)
                reasons.append("5m Stochastic oversold + 15m Stochastic oversold")
            
            # Sell conditions (price above mean)
            if z_score > 2.0:  # 2 standard deviations above mean
                signals.append(Signal.SELL)
                reasons.append(f"Z-score {z_score:.2f} above 2.0")
            
            if latest_5m['rsi'] > 70 and latest_15m['rsi'] > 60:
                signals.append(Signal.SELL)
                reasons.append("5m RSI overbought + 15m RSI overbought")
            
            if latest_5m['stoch_k'] > 80 and latest_15m['stoch_k'] > 70:
                signals.append(Signal.SELL)
                reasons.append("5m Stochastic overbought + 15m Stochastic overbought")
            
            # Determine final signal
            buy_signals = signals.count(Signal.BUY)
            sell_signals = signals.count(Signal.SELL)
            
            if buy_signals > sell_signals and buy_signals >= 2:
                final_signal = Signal.BUY
            elif sell_signals > buy_signals and sell_signals >= 2:
                final_signal = Signal.SELL
            else:
                final_signal = Signal.HOLD
            
            # Volume confirmation
            volume_confirmation = latest_5m['volume_ratio'] > 1.3
            if final_signal != Signal.HOLD and not volume_confirmation:
                reasons.append("Low volume - signal suppressed")
                final_signal = Signal.HOLD
            
            return final_signal, {
                'reason': '; '.join(reasons) if reasons else 'No clear signal',
                'z_score': z_score,
                'sma_20': sma_20,
                'volume_confirmation': volume_confirmation,
                'multi_timeframe_rsi': f"{latest_5m['rsi']:.1f}/{latest_15m['rsi']:.1f}",
                'multi_timeframe_stoch': f"{latest_5m['stoch_k']:.1f}/{latest_15m['stoch_k']:.1f}"
            }
            
        except Exception as e:
            self.market_data_handler.logger.error(f"Error in Mean Reversion strategy: {e}")
            return Signal.HOLD, {'reason': f'Error: {str(e)}'}

class GridTradingStrategy(AdvancedTradingStrategy):
    """Grid trading strategy for ranging markets"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "Grid Trading Strategy"
        self.grid_levels = 5  # Number of grid levels
        self.grid_spacing = 0.02  # 2% spacing between levels
    
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate grid trading signals"""
        try:
            df = self.market_data_handler.get_klines_dataframe(symbol, '15m', 200)
            if len(df) < 100:
                return Signal.HOLD, {'reason': 'Insufficient data'}
            
            df = self.market_data_handler.add_technical_indicators(df)
            
            # Calculate price range for grid
            recent_prices = df['close'].tail(50)
            high_52 = recent_prices.max()
            low_52 = recent_prices.min()
            range_size = (high_52 - low_52) / low_52
            
            # Check if market is ranging (not trending strongly)
            atr = df['atr'].tail(10).mean()
            current_price = df['close'].iloc[-1]
            atr_percentage = atr / current_price
            
            # Range-bound market conditions
            is_ranging = (range_size < 0.10 and  # Less than 10% range
                         atr_percentage < 0.03 and  # Low volatility
                         abs(df['sma_20'].iloc[-1] - current_price) / current_price < 0.02)  # Near moving average
            
            if not is_ranging:
                return Signal.HOLD, {
                    'reason': 'Market not ranging',
                    'range_size': range_size,
                    'atr_percentage': atr_percentage
                }
            
            # Determine grid position
            grid_center = (high_52 + low_52) / 2
            price_position = (current_price - low_52) / (high_52 - low_52)
            
            signals = []
            reasons = []
            
            # Grid logic
            if price_position < 0.3:  # Price in lower third
                signals.append(Signal.BUY)
                reasons.append("Price in lower grid zone")
            elif price_position > 0.7:  # Price in upper third
                signals.append(Signal.SELL)
                reasons.append("Price in upper grid zone")
            else:
                # Middle zone - look for momentum
                if df['macd'].iloc[-1] > df['macd_signal'].iloc[-1]:
                    signals.append(Signal.BUY)
                    reasons.append("Bullish momentum in middle zone")
                else:
                    signals.append(Signal.SELL)
                    reasons.append("Bearish momentum in middle zone")
            
            # Additional confirmation
            if signals:
                if signals[0] == Signal.BUY:
                    if df['rsi'].iloc[-1] < 50:
                        reasons.append("RSI supports upward movement")
                    else:
                        reasons.append("RSI neutral to bearish")
                        signals[0] = Signal.HOLD
                else:  # Signal.SELL
                    if df['rsi'].iloc[-1] > 50:
                        reasons.append("RSI supports downward movement")
                    else:
                        reasons.append("RSI neutral to bullish")
                        signals[0] = Signal.HOLD
            
            final_signal = signals[0] if signals else Signal.HOLD
            
            return final_signal, {
                'reason': '; '.join(reasons) if reasons else 'No grid signal',
                'price_position': price_position,
                'grid_center': grid_center,
                'range_size': range_size,
                'atr_percentage': atr_percentage,
                'is_ranging': is_ranging
            }
            
        except Exception as e:
            self.market_data_handler.logger.error(f"Error in Grid Trading strategy: {e}")
            return Signal.HOLD, {'reason': f'Error: {str(e)}'}

class MomentumBreakoutStrategy(AdvancedTradingStrategy):
    """Momentum breakout strategy for trending markets"""
    
    def __init__(self, market_data_handler: MarketDataHandler):
        super().__init__(market_data_handler)
        self.name = "Momentum Breakout Strategy"
    
    def generate_signal(self, symbol: str) -> Tuple[Signal, Dict[str, Any]]:
        """Generate momentum breakout signal"""
        try:
            df = self.market_data_handler.get_klines_dataframe(symbol, '5m', 150)
            if len(df) < 100:
                return Signal.HOLD, {'reason': 'Insufficient data'}
            
            df = self.market_data_handler.add_technical_indicators(df)
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # Calculate support and resistance levels
            recent_high = df['high'].tail(20).max()
            recent_low = df['low'].tail(20).min()
            current_price = latest['close']
            
            # Determine if we're breaking out
            resistance_break = current_price > recent_high * 1.001  # 0.1% above resistance
            support_break = current_price < recent_low * 0.999   # 0.1% below support
            
            signals = []
            reasons = []
            
            # Momentum indicators
            price_change_5 = (latest['close'] - df['close'].iloc[-6]) / df['close'].iloc[-6]
            volume_surge = latest['volume_ratio'] > 2.0
            
            # Breakout conditions
            if resistance_break and latest['macd'] > latest['macd_signal'] and price_change_5 > 0.02:
                signals.append(Signal.BUY)
                reasons.append(f"Resistance breakout with momentum (+{price_change_5:.2%})")
            
            if support_break and latest['macd'] < latest['macd_signal'] and price_change_5 < -0.02:
                signals.append(Signal.SELL)
                reasons.append(f"Support breakdown with momentum ({price_change_5:.2%})")
            
            # Alternative breakout using Bollinger Bands
            bb_width = (latest['bb_upper'] - latest['bb_lower']) / latest['bb_middle']
            bb_squeeze = bb_width < 0.02  # Squeeze indicates potential breakout
            
            if bb_squeeze:
                if current_price > latest['bb_upper'] and latest['volume_ratio'] > 1.5:
                    signals.append(Signal.BUY)
                    reasons.append("BB squeeze breakout upward")
                elif current_price < latest['bb_lower'] and latest['volume_ratio'] > 1.5:
                    signals.append(Signal.SELL)
                    reasons.append("BB squeeze breakout downward")
            
            # Determine final signal
            buy_signals = signals.count(Signal.BUY)
            sell_signals = signals.count(Signal.SELL)
            
            if buy_signals > sell_signals:
                final_signal = Signal.BUY
            elif sell_signals > buy_signals:
                final_signal = Signal.SELL
            else:
                final_signal = Signal.HOLD
            
            # Volume filter
            if final_signal != Signal.HOLD and not volume_surge:
                reasons.append("Low volume - signal suppressed")
                final_signal = Signal.HOLD
            
            return final_signal, {
                'reason': '; '.join(reasons) if reasons else 'No breakout signal',
                'resistance_break': resistance_break,
                'support_break': support_break,
                'bb_squeeze': bb_squeeze,
                'volume_surge': volume_surge,
                'price_change_5': price_change_5,
                'momentum_score': abs(price_change_5) + latest['volume_ratio'] * 0.01
            }
            
        except Exception as e:
            self.market_data_handler.logger.error(f"Error in Momentum Breakout strategy: {e}")
            return Signal.HOLD, {'reason': f'Error: {str(e)}'}

class AdvancedCombinedStrategy(AdvancedTradingStrategy):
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

class AdvancedPortfolioManager:
    """Advanced portfolio management with dynamic rebalancing"""
    
    def __init__(self, client):
        self.client = client
        self.logger = logging.getLogger(__name__)
        self.positions = {}
        self.max_correlation_exposure = 0.3  # Maximum 30% in correlated assets
    
    def calculate_portfolio_metrics(self, positions: Dict[str, Any]) -> Dict[str, float]:
        """Calculate portfolio-level metrics"""
        try:
            total_value = 0
            total_pnl = 0
            correlations = {}
            
            for symbol, position in positions.items():
                if position['size'] > 0:
                    market_value = position['size'] * position['current_price']
                    total_value += market_value
                    total_pnl += position['unrealized_pnl']
            
            portfolio_return = total_pnl / total_value if total_value > 0 else 0
            
            # Simplified correlation calculation (would need historical data for full calculation)
            return {
                'total_value': total_value,
                'total_pnl': total_pnl,
                'portfolio_return': portfolio_return,
                'num_positions': len([p for p in positions.values() if p['size'] > 0])
            }
        except Exception as e:
            self.logger.error(f"Error calculating portfolio metrics: {e}")
            return {}
    
    def should_rebalance(self, positions: Dict[str, Any], target_allocations: Dict[str, float]) -> bool:
        """Determine if portfolio should be rebalanced"""
        try:
            total_value = sum(pos['value'] for pos in positions.values())
            if total_value == 0:
                return False
            
            for symbol, position in positions.items():
                if symbol in target_allocations:
                    current_weight = position['value'] / total_value
                    target_weight = target_allocations[symbol]
                    weight_diff = abs(current_weight - target_weight)
                    
                    # Rebalance if weight differs by more than 5%
                    if weight_diff > 0.05:
                        return True
            
            return False
        except Exception as e:
            self.logger.error(f"Error checking rebalance need: {e}")
            return False