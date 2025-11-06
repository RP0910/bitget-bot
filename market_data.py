import pandas as pd
import numpy as np
from typing import List, Dict, Any
import ta
from bitget_client import BitgetClient

class MarketDataHandler:
    """Handle market data fetching and processing"""
    
    def __init__(self, client: BitgetClient):
        self.client = client
        
    def get_current_price(self, symbol: str) -> float:
        """Get current price for a symbol"""
        try:
            ticker = self.client.get_ticker(symbol)
            if ticker.get('code') == '00000' and ticker.get('data'):
                return float(ticker['data']['lastPr'])
            else:
                raise ValueError(f"Failed to get price for {symbol}: {ticker}")
        except Exception as e:
            print(f"Error getting current price: {e}")
            raise
    
    def get_klines_dataframe(self, symbol: str, granularity: str = '1m', limit: int = 100) -> pd.DataFrame:
        """Get kline data as pandas DataFrame"""
        try:
            response = self.client.get_klines(symbol, granularity, limit)
            if response.get('code') == '00000' and response.get('data'):
                klines = response['data']
                
                # Convert to DataFrame
                df = pd.DataFrame(klines, columns=[
                    'timestamp', 'open', 'high', 'low', 'close', 'volume', 'quote_volume'
                ])
                
                # Convert data types
                df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
                numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'quote_volume']
                for col in numeric_columns:
                    df[col] = pd.to_numeric(df[col])
                
                # Sort by timestamp
                df = df.sort_values('timestamp').reset_index(drop=True)
                return df
            else:
                raise ValueError(f"Failed to get klines for {symbol}: {response}")
        except Exception as e:
            print(f"Error getting klines: {e}")
            raise
    
    def calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate RSI indicator"""
        return ta.momentum.RSIIndicator(df['close'], window=period).rsi()
    
    def calculate_macd(self, df: pd.DataFrame) -> Dict[str, pd.Series]:
        """Calculate MACD indicator"""
        macd = ta.trend.MACD(df['close'])
        return {
            'macd': macd.macd(),
            'macd_signal': macd.macd_signal(),
            'macd_histogram': macd.macd_diff()
        }
    
    def calculate_bollinger_bands(self, df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> Dict[str, pd.Series]:
        """Calculate Bollinger Bands"""
        bb = ta.volatility.BollingerBands(df['close'], window=period, window_dev=std_dev)
        return {
            'upper': bb.bollinger_hband(),
            'middle': bb.bollinger_mavg(),
            'lower': bb.bollinger_lband()
        }
    
    def calculate_moving_averages(self, df: pd.DataFrame, periods: List[int] = [10, 20, 50]) -> Dict[str, pd.Series]:
        """Calculate Simple Moving Averages"""
        mas = {}
        for period in periods:
            mas[f'sma_{period}'] = ta.trend.SMAIndicator(df['close'], window=period).sma_indicator()
        return mas
    
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add all technical indicators to DataFrame"""
        df_copy = df.copy()
        
        # RSI
        df_copy['rsi'] = self.calculate_rsi(df_copy)
        
        # MACD
        macd_data = self.calculate_macd(df_copy)
        df_copy['macd'] = macd_data['macd']
        df_copy['macd_signal'] = macd_data['macd_signal']
        df_copy['macd_histogram'] = macd_data['macd_histogram']
        
        # Bollinger Bands
        bb_data = self.calculate_bollinger_bands(df_copy)
        df_copy['bb_upper'] = bb_data['upper']
        df_copy['bb_middle'] = bb_data['middle']
        df_copy['bb_lower'] = bb_data['lower']
        
        # Moving Averages
        ma_data = self.calculate_moving_averages(df_copy)
        for key, value in ma_data.items():
            df_copy[key] = value
        
        return df_copy
    
    def get_orderbook_analysis(self, symbol: str) -> Dict[str, Any]:
        """Analyze orderbook for market depth"""
        try:
            orderbook = self.client.get_orderbook(symbol)
            if orderbook.get('code') == '00000' and orderbook.get('data'):
                data = orderbook['data']
                
                # Calculate bid/ask spread
                best_bid = float(data['bids'][0][0]) if data['bids'] else 0
                best_ask = float(data['asks'][0][0]) if data['asks'] else 0
                spread = best_ask - best_bid if best_bid and best_ask else 0
                spread_percentage = (spread / best_ask * 100) if best_ask else 0
                
                # Calculate total volume at top levels
                bid_volume = sum([float(bid[1]) for bid in data['bids'][:5]])
                ask_volume = sum([float(ask[1]) for ask in data['asks'][:5]])
                
                return {
                    'best_bid': best_bid,
                    'best_ask': best_ask,
                    'spread': spread,
                    'spread_percentage': spread_percentage,
                    'bid_volume_top5': bid_volume,
                    'ask_volume_top5': ask_volume,
                    'imbalance': (bid_volume - ask_volume) / (bid_volume + ask_volume) if (bid_volume + ask_volume) > 0 else 0
                }
            else:
                raise ValueError(f"Failed to get orderbook for {symbol}: {orderbook}")
        except Exception as e:
            print(f"Error analyzing orderbook: {e}")
            raise
