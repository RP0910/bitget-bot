import pandas as pd
import numpy as np
import ta
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime

class AdvancedTechnicalIndicators:
    """Advanced technical indicators for enhanced market analysis"""
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range (ATR) for volatility measurement"""
        try:
            return ta.volatility.average_true_range(
                df['high'], df['low'], df['close'], window=period
            )
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating ATR: {e}")
            return pd.Series([0] * len(df))
    
    @staticmethod
    def calculate_stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> Tuple[pd.Series, pd.Series]:
        """Calculate Stochastic Oscillator (%K and %D)"""
        try:
            stoch_k = ta.momentum.stoch(
                df['high'], df['low'], df['close'], window=k_period
            )
            stoch_d = stoch_k.rolling(window=d_period).mean()
            return stoch_k, stoch_d
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating Stochastic: {e}")
            return pd.Series([0] * len(df)), pd.Series([0] * len(df))
    
    @staticmethod
    def calculate_williams_r(df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Williams %R indicator"""
        try:
            return ta.momentum.williams_r(
                df['high'], df['low'], df['close'], lbp=period
            )
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating Williams %R: {e}")
            return pd.Series([-50] * len(df))
    
    @staticmethod
    def calculate_ichimoku(df: pd.DataFrame) -> Dict[str, pd.Series]:
        """Calculate Ichimoku Cloud components"""
        try:
            ichimoku = ta.trend.IchimokuIndicator(
                high=df['high'], low=df['low'], window1=9, window2=26, window3=52
            )
            
            return {
                'ichimoku_conversion': ichimoku.ichimoku_conversion(),
                'ichimoku_base': ichimoku.ichimoku_base(),
                'ichimoku_a': ichimoku.ichimoku_a(),
                'ichimoku_b': ichimoku.ichimoku_b()
            }
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating Ichimoku: {e}")
            return {}
    
    @staticmethod
    def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0) -> Dict[str, pd.Series]:
        """Calculate Bollinger Bands with configurable parameters"""
        try:
            bb = ta.volatility.BollingerBands(
                close=df['close'], window=period, window_dev=std_dev
            )
            
            return {
                'bollinger_mavg': bb.bollinger_mavg(),
                'bollinger_hband': bb.bollinger_hband(),
                'bollinger_lband': bb.bollinger_lband(),
                'bollinger_wband': bb.bollinger_wband(),
                'bollinger_pband': bb.bollinger_pband()
            }
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating Bollinger Bands: {e}")
            return {}
    
    @staticmethod
    def calculate_pivot_points(df: pd.DataFrame) -> Dict[str, float]:
        """Calculate Pivot Points for support/resistance levels"""
        try:
            high = df['high'].iloc[-1]
            low = df['low'].iloc[-1]
            close = df['close'].iloc[-1]
            
            pivot = (high + low + close) / 3
            r1 = 2 * pivot - low
            s1 = 2 * pivot - high
            r2 = pivot + (high - low)
            s2 = pivot - (high - low)
            r3 = high + 2 * (pivot - low)
            s3 = low - 2 * (high - pivot)
            
            return {
                'pivot': pivot,
                'r1': r1, 'r2': r2, 'r3': r3,
                's1': s1, 's2': s2, 's3': s3
            }
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating Pivot Points: {e}")
            return {}
    
    @staticmethod
    def calculate_volume_profile(df: pd.DataFrame, bins: int = 20) -> Dict[str, float]:
        """Calculate Volume Profile metrics"""
        try:
            price_range = df['close'].max() - df['close'].min()
            bin_size = price_range / bins
            
            # Volume at Price (simplified)
            price_levels = np.linspace(df['close'].min(), df['close'].max(), bins)
            volume_at_price = []
            
            for level in price_levels:
                mask = (df['close'] >= level - bin_size/2) & (df['close'] < level + bin_size/2)
                volume = df.loc[mask, 'volume'].sum() if mask.any() else 0
                volume_at_price.append(volume)
            
            max_volume_idx = np.argmax(volume_at_price)
            poc = price_levels[max_volume_idx]  # Point of Control
            
            # Calculate Value Area (70% of volume)
            total_volume = sum(volume_at_price)
            sorted_volumes = sorted(volume_at_price, reverse=True)
            value_area_volume = 0
            value_area_high = 0
            value_area_low = 0
            
            for i, vol in enumerate(sorted_volumes):
                if value_area_volume / total_volume <= 0.7:
                    value_area_volume += vol
                    idx = volume_at_price.index(vol)
                    if value_area_high == 0 or price_levels[idx] > value_area_high:
                        value_area_high = price_levels[idx]
                    if value_area_low == 0 or price_levels[idx] < value_area_low:
                        value_area_low = price_levels[idx]
                else:
                    break
            
            return {
                'poc': poc,  # Point of Control
                'value_area_high': value_area_high,
                'value_area_low': value_area_low,
                'total_volume': total_volume
            }
        except Exception as e:
            logging.getLogger(__name__).error(f"Error calculating Volume Profile: {e}")
            return {}

class EnhancedMarketDataHandler:
    """Enhanced market data handler with advanced indicators"""
    
    def __init__(self, client = None):
        self.client = client
        self.indicators = AdvancedTechnicalIndicators()
        self.logger = logging.getLogger(__name__)
    
    def add_advanced_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add all advanced technical indicators to dataframe"""
        try:
            if len(df) < 52:  # Need enough data for all indicators
                return df
            
            # Original indicators (RSI, MACD, etc.)
            df = self.add_technical_indicators(df)
            
            # Advanced indicators
            df['atr'] = self.indicators.calculate_atr(df)
            
            stoch_k, stoch_d = self.indicators.calculate_stochastic(df)
            df['stoch_k'] = stoch_k
            df['stoch_d'] = stoch_d
            
            df['williams_r'] = self.indicators.calculate_williams_r(df)
            
            # Ichimoku
            ichimoku_data = self.indicators.calculate_ichimoku(df)
            for key, series in ichimoku_data.items():
                df[key] = series
            
            # Bollinger Bands
            bb_data = self.indicators.calculate_bollinger_bands(df)
            for key, series in bb_data.items():
                df[key] = series
            
            # Volume indicators
            df['volume_sma'] = df['volume'].rolling(window=20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_sma']
            
            # Price action
            df['price_change'] = df['close'].pct_change()
            df['price_change_abs'] = df['price_change'].abs()
            
            return df
        except Exception as e:
            self.logger.error(f"Error adding advanced indicators: {e}")
            return df
    
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Original technical indicators method (keeping for compatibility)"""
        try:
            # RSI
            df['rsi'] = ta.momentum.rsi(df['close'], window=14)
            
            # MACD
            macd = ta.trend.MACD(df['close'])
            df['macd'] = macd.macd()
            df['macd_signal'] = macd.macd_signal()
            df['macd_histogram'] = macd.macd_diff()
            
            # Simple Moving Averages
            df['sma_20'] = df['close'].rolling(window=20).mean()
            df['sma_50'] = df['close'].rolling(window=50).mean()
            
            # Bollinger Bands
            bb = ta.volatility.BollingerBands(df['close'], window=20, window_dev=2)
            df['bb_upper'] = bb.bollinger_hband()
            df['bb_lower'] = bb.bollinger_lband()
            df['bb_middle'] = bb.bollinger_mavg()
            
            return df
        except Exception as e:
            self.logger.error(f"Error adding basic technical indicators: {e}")
            return df
    
    def get_advanced_signals(self, symbol: str, df: pd.DataFrame) -> Dict[str, any]:
        """Generate comprehensive trading signals from all indicators"""
        try:
            signals = {
                'timestamp': datetime.now(),
                'symbol': symbol,
                'price': df['close'].iloc[-1],
                'signals': {},
                'strength': 0,
                'confidence': 0
            }
            
            if len(df) < 50:
                return signals
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # RSI signals
            if latest['rsi'] < 30:
                signals['signals']['rsi'] = 'BUY'
                signals['strength'] += 1
            elif latest['rsi'] > 70:
                signals['signals']['rsi'] = 'SELL'
                signals['strength'] -= 1
            
            # MACD signals
            if latest['macd'] > latest['macd_signal'] and prev['macd'] <= prev['macd_signal']:
                signals['signals']['macd'] = 'BUY'
                signals['strength'] += 1
            elif latest['macd'] < latest['macd_signal'] and prev['macd'] >= prev['macd_signal']:
                signals['signals']['macd'] = 'SELL'
                signals['strength'] -= 1
            
            # Stochastic signals
            if latest['stoch_k'] < 20 and latest['stoch_d'] < 20:
                signals['signals']['stochastic'] = 'BUY'
                signals['strength'] += 1
            elif latest['stoch_k'] > 80 and latest['stoch_d'] > 80:
                signals['signals']['stochastic'] = 'SELL'
                signals['strength'] -= 1
            
            # Williams %R signals
            if latest['williams_r'] < -80:
                signals['signals']['williams_r'] = 'BUY'
                signals['strength'] += 1
            elif latest['williams_r'] > -20:
                signals['signals']['williams_r'] = 'SELL'
                signals['strength'] -= 1
            
            # Bollinger Bands signals
            if latest['close'] < latest['bollinger_lband']:
                signals['signals']['bollinger'] = 'BUY'
                signals['strength'] += 1
            elif latest['close'] > latest['bollinger_hband']:
                signals['signals']['bollinger'] = 'SELL'
                signals['strength'] -= 1
            
            # ATR-based volatility
            signals['atr'] = latest['atr']
            signals['volatility'] = latest['atr'] / latest['close'] * 100
            
            # Volume confirmation
            signals['volume_ratio'] = latest['volume_ratio']
            if signals['volume_ratio'] > 1.5:  # High volume
                signals['confidence'] += 0.2
            
            # Overall signal strength
            signals['confidence'] = min(abs(signals['strength']) / 5, 1.0)
            
            return signals
        except Exception as e:
            self.logger.error(f"Error generating advanced signals: {e}")
            return {}