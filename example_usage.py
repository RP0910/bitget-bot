#!/usr/bin/env python3
"""
Example usage of the Bitget Trading Bot

This script demonstrates how to use the trading bot components
for basic market analysis and trading operations.
"""

import time
from config import Config
from bitget_client import BitgetClient
from market_data import MarketDataHandler
from trading_strategy import RSIStrategy, MACDStrategy, CombinedStrategy
from risk_manager import RiskManager

def example_market_analysis():
    """Example: Analyze market data and indicators"""
    print("🔍 Market Analysis Example")
    print("=" * 50)
    
    try:
        # Initialize components
        client = BitgetClient()
        market_handler = MarketDataHandler(client)
        
        symbol = "ETHUSDT"
        
        # Get current price
        current_price = market_handler.get_current_price(symbol)
        print(f"💰 Current {symbol} price: ${current_price:,.4f}")
        
        # Get kline data with technical indicators
        df = market_handler.get_klines_dataframe(symbol, '5m', 50)
        df_with_indicators = market_handler.add_technical_indicators(df)
        
        # Display latest indicators
        latest = df_with_indicators.iloc[-1]
        print(f"📊 RSI: {latest['rsi']:.2f}")
        print(f"📈 MACD: {latest['macd']:.4f}")
        print(f"📉 MACD Signal: {latest['macd_signal']:.4f}")
        print(f"🎯 SMA 20: ${latest['sma_20']:.2f}")
        
        # Orderbook analysis
        orderbook_analysis = market_handler.get_orderbook_analysis(symbol)
        print(f"💹 Spread: ${orderbook_analysis['spread']:.2f} ({orderbook_analysis['spread_percentage']:.3f}%)")
        print(f"⚖️  Order Imbalance: {orderbook_analysis['imbalance']:.3f}")
        
    except Exception as e:
        print(f"❌ Error in market analysis: {e}")

def example_strategy_signals():
    """Example: Generate trading signals using different strategies"""
    print("\n📡 Trading Signals Example")
    print("=" * 50)
    
    try:
        # Initialize components
        client = BitgetClient()
        market_handler = MarketDataHandler(client)
        
        # Initialize strategies
        rsi_strategy = RSIStrategy(market_handler)
        macd_strategy = MACDStrategy(market_handler)
        combined_strategy = CombinedStrategy(market_handler)
        
        symbol = "ETHUSDT"
        
        strategies = [
            ("RSI Strategy", rsi_strategy),
            ("MACD Strategy", macd_strategy),
            ("Combined Strategy", combined_strategy)
        ]
        
        for name, strategy in strategies:
            signal, info = strategy.generate_signal(symbol)
            print(f"\n🎯 {name}:")
            print(f"   Signal: {signal.value.upper()}")
            print(f"   Reason: {info.get('reason', 'N/A')}")
            
            if 'rsi' in info:
                print(f"   RSI: {info['rsi']:.2f}")
            if 'macd' in info:
                print(f"   MACD: {info['macd']:.4f}")
                
    except Exception as e:
        print(f"❌ Error generating signals: {e}")

def example_risk_management():
    """Example: Risk management calculations"""
    print("\n🛡️ Risk Management Example")
    print("=" * 50)
    
    try:
        # Initialize components
        client = BitgetClient()
        risk_manager = RiskManager(client)
        
        # Example position
        symbol = "ETHUSDT"
        entry_price = 2500.0
        current_price = 2550.0
        position_size = 0.1
        
        # Calculate stop loss and take profit
        stop_loss = risk_manager.calculate_stop_loss(entry_price, 'buy')
        take_profit = risk_manager.calculate_take_profit(entry_price, 'buy')
        
        print(f"📊 Position Analysis for {symbol}:")
        print(f"   Entry Price: ${entry_price:,.2f}")
        print(f"   Current Price: ${current_price:,.2f}")
        print(f"   Position Size: {position_size} ETH")
        print(f"   Stop Loss: ${stop_loss:,.2f} ({Config.STOP_LOSS_PERCENTAGE}%)")
        print(f"   Take Profit: ${take_profit:,.2f} ({Config.TAKE_PROFIT_PERCENTAGE}%)")
        
        # Add position to risk manager
        position = risk_manager.add_position(symbol, 'buy', position_size, entry_price)
        risk_manager.update_position_price(symbol, 'buy', current_price)
        
        # Calculate P&L
        print(f"   Current P&L: ${position.pnl:.2f} ({position.pnl_percentage:.2f}%)")
        
        # Portfolio summary
        portfolio_pnl = risk_manager.get_portfolio_pnl()
        print(f"\n💼 Portfolio Summary:")
        print(f"   Total P&L: ${portfolio_pnl['total_pnl']:.2f}")
        print(f"   Active Positions: {portfolio_pnl['position_count']}")
        
    except Exception as e:
        print(f"❌ Error in risk management: {e}")

def example_account_info():
    """Example: Get account information"""
    print("\n👤 Account Information Example")
    print("=" * 50)
    
    try:
        client = BitgetClient()
        
        # Get account info
        account_info = client.get_account_info()
        if account_info.get('code') == '00000':
            print("✅ Account connection successful")
        
        # Get balance
        balance_info = client.get_balance()
        if balance_info.get('code') == '00000' and balance_info.get('data'):
            print("💰 Account Balances:")
            for asset in balance_info['data'][:5]:  # Show first 5 assets
                if float(asset['available']) > 0:
                    print(f"   {asset['coin']}: {float(asset['available']):.8f}")
        
        # Get recent orders (if any)
        orders = client.get_order_history(limit=5)
        if orders.get('code') == '00000' and orders.get('data'):
            print(f"\n📋 Recent Orders: {len(orders['data'])} found")
        
    except Exception as e:
        print(f"❌ Error getting account info: {e}")

def main():
    """Run all examples"""
    print("🤖 Bitget Trading Bot - Usage Examples")
    print("=" * 60)
    
    # Check configuration
    try:
        Config.validate_config()
        print("✅ Configuration validated")
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        print("Please set up your .env file with valid API credentials.")
        return
    
    # Run examples
    examples = [
        example_account_info,
        example_market_analysis,
        example_strategy_signals,
        example_risk_management
    ]
    
    for example_func in examples:
        try:
            example_func()
            time.sleep(1)  # Small delay between examples
        except Exception as e:
            print(f"❌ Error in {example_func.__name__}: {e}")
    
    print("\n✅ Examples completed!")
    print("💡 Ready to run the full trading bot with: python main.py")

if __name__ == "__main__":
    main()
