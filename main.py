#!/usr/bin/env python3
"""
Bitget Trading Bot - Main Entry Point

This script initializes and runs the trading bot with the Bitget API.
Make sure to configure your API keys in the .env file before running.
"""

import sys
import argparse
from colorama import Fore, Style, init
from trading_bot import TradingBot
from config import Config

# Initialize colorama
init(autoreset=True)

def print_banner():
    """Print bot banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                      BITGET TRADING BOT                      ║
    ║                                                              ║
    ║  🚀 Automated cryptocurrency trading with technical analysis ║
    ║  📊 RSI, MACD, and combined strategies                       ║
    ║  🛡️  Built-in risk management and stop-loss                  ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(Fore.CYAN + banner + Style.RESET_ALL)

def validate_environment():
    """Validate that the environment is properly configured"""
    try:
        Config.validate_config()
        print(Fore.GREEN + "✅ Configuration validated successfully" + Style.RESET_ALL)
        return True
    except ValueError as e:
        print(Fore.RED + f"❌ Configuration error: {e}" + Style.RESET_ALL)
        print(Fore.YELLOW + "Please check your .env file and ensure all required API keys are set." + Style.RESET_ALL)
        return False

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Bitget Trading Bot')
    
    # Trading strategy options (including new advanced strategies)
    parser.add_argument('--strategy', 
                       choices=['rsi', 'macd', 'combined', 'advanced_combined', 
                               'bollinger', 'mean_reversion', 'grid', 'momentum'], 
                       default='advanced_combined',
                       help='Trading strategy to use (default: advanced_combined)')
    
    # Trading symbols
    parser.add_argument('--symbols', 
                       nargs='+', 
                       default=['ETHUSDT'],
                       help='Trading pairs to monitor (default: ETHUSDT)')
    
    # Check interval
    parser.add_argument('--interval', 
                       type=int, 
                       default=60,
                       help='Check interval in seconds (default: 60)')
    
    # Connection and mode options
    parser.add_argument('--test-connection', 
                       action='store_true',
                       help='Test API connection and exit')
    parser.add_argument('--dry-run', 
                       action='store_true',
                       help='Run in simulation mode (no actual trades)')
    parser.add_argument('--websocket', 
                       action='store_true',
                       help='Enable WebSocket for real-time data (experimental)')
    parser.add_argument('--advanced-mode', 
                       action='store_true',
                       default=True,
                       help='Enable advanced features (default: enabled)')
    
    args = parser.parse_args()
    
    print_banner()
    
    # Validate environment
    if not validate_environment():
        sys.exit(1)
    
    try:
        # Initialize bot
        print(Fore.BLUE + f"🔧 Initializing bot with {args.strategy} strategy..." + Style.RESET_ALL)
        bot = TradingBot(strategy_name=args.strategy)
        
        # Enable/disable advanced features
        bot.advanced_mode = args.advanced_mode
        
        # Test connection if requested
        if args.test_connection:
            print(Fore.BLUE + "🔗 Testing API connection..." + Style.RESET_ALL)
            try:
                account_info = bot.client.get_account_info()
                if account_info.get('code') == '00000':
                    print(Fore.GREEN + "✅ API connection successful!" + Style.RESET_ALL)
                    
                    # Get balance
                    balance = bot.get_account_balance()
                    print(Fore.WHITE + f"💰 Available balance: ${balance:.2f} USDT" + Style.RESET_ALL)
                    
                    # Test market data
                    for symbol in args.symbols:
                        try:
                            price = bot.market_data_handler.get_current_price(symbol)
                            print(Fore.WHITE + f"📊 {symbol} current price: ${price:.4f}" + Style.RESET_ALL)
                            
                            # Test advanced analysis if enabled
                            if args.advanced_mode:
                                try:
                                    analysis = bot.analyze_with_advanced_indicators(symbol)
                                    if 'error' not in analysis:
                                        indicators = analysis['technical_indicators']
                                        print(Fore.WHITE + f"📈 Advanced Analysis - RSI: {indicators['rsi']:.1f}, "
                                                         f"MACD: {indicators['macd']:.4f}, "
                                                         f"Vol: {analysis['market_conditions']['volatility']:.2%}" + Style.RESET_ALL)
                                except Exception as e:
                                    print(Fore.YELLOW + f"⚠️ Advanced analysis unavailable: {e}" + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"❌ Error getting price for {symbol}: {e}" + Style.RESET_ALL)
                else:
                    print(Fore.RED + f"❌ API connection failed: {account_info}" + Style.RESET_ALL)
                    sys.exit(1)
            except Exception as e:
                print(Fore.RED + f"❌ Connection test failed: {e}" + Style.RESET_ALL)
                sys.exit(1)
            return
        
        # Dry run warning
        if args.dry_run:
            print(Fore.YELLOW + "⚠️  DRY RUN MODE: No actual trades will be executed" + Style.RESET_ALL)
        
        # Print configuration
        print(Fore.WHITE + f"📋 Configuration:" + Style.RESET_ALL)
        print(f"   Strategy: {args.strategy}")
        print(f"   Symbols: {', '.join(args.symbols)}")
        print(f"   Check interval: {args.interval}s")
        print(f"   Max position size: {Config.MAX_POSITION_SIZE}")
        print(f"   Stop loss: {Config.STOP_LOSS_PERCENTAGE}%")
        print(f"   Take profit: {Config.TAKE_PROFIT_PERCENTAGE}%")
        print(f"   Advanced mode: {'✅ Enabled' if args.advanced_mode else '❌ Disabled'}")
        if args.websocket:
            print(f"   WebSocket mode: ✅ Enabled (experimental)")
        
        # Start bot
        print(Fore.GREEN + "\n🚀 Starting trading bot... Press Ctrl+C to stop" + Style.RESET_ALL)
        
        # Choose execution mode
        if args.websocket and args.advanced_mode:
            print(Fore.YELLOW + "🔌 Starting in WebSocket real-time mode..." + Style.RESET_ALL)
            bot.run_async_websocket_mode(symbols=args.symbols, check_interval=args.interval)
        else:
            # Standard mode
            bot.run(symbols=args.symbols, check_interval=args.interval)
        
    except KeyboardInterrupt:
        print(Fore.YELLOW + "\n👋 Bot stopped by user" + Style.RESET_ALL)
    except Exception as e:
        print(Fore.RED + f"❌ Fatal error: {e}" + Style.RESET_ALL)
        sys.exit(1)

if __name__ == "__main__":
    main()
