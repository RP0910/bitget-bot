# Bitget Trading Bot

A sophisticated cryptocurrency trading bot for the Bitget exchange, featuring multiple trading strategies, comprehensive risk management, and real-time market analysis.

## 🚀 Features

- **Multiple Trading Strategies**
  - RSI-based strategy
  - MACD crossover strategy
  - Combined multi-indicator strategy
- **Risk Management**

  - Automatic stop-loss and take-profit orders
  - Position sizing based on available balance
  - Portfolio risk monitoring
  - Maximum position size limits

- **Technical Analysis**

  - RSI, MACD, Bollinger Bands
  - Moving averages (SMA)
  - Orderbook analysis and market depth
  - Real-time price monitoring

- **Advanced Features**
  - Colorful console output with status updates
  - Comprehensive logging system
  - Configuration management via environment variables
  - Connection testing and dry-run modes

## 📋 Requirements

- Python 3.8+
- Bitget account with API access
- Minimum balance for trading (recommended: $100+ USDT)

## 🛠️ Installation

1. **Clone or download the project files**

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API credentials**

   Copy the example environment file:

   ```bash
   cp env_example.txt .env
   ```

   Edit `.env` with your Bitget API credentials:

   ```
   BITGET_API_KEY=your_api_key_here
   BITGET_SECRET_KEY=your_secret_key_here
   BITGET_PASSPHRASE=your_passphrase_here
   ```

## 🔑 Bitget API Setup

1. **Log into your Bitget account**
2. **Navigate to Personal Center → API Management**
3. **Create a new API key**
   - Set a memorable name
   - Create a secure passphrase
   - Enable trading permissions
   - (Optional) Bind to specific IP addresses for security
4. **Copy the API Key, Secret Key, and Passphrase to your `.env` file**

⚠️ **Security Note**: Never share your API credentials. Store them securely and consider using IP restrictions.

## 🚀 Usage

### Basic Usage

Run the bot with default settings (Combined strategy, BTCUSDT pair):

```bash
python main.py
```

### Advanced Usage

**Test API connection:**

```bash
python main.py --test-connection
```

**Use specific strategy:**

```bash
python main.py --strategy rsi
python main.py --strategy macd
python main.py --strategy combined
```

**Monitor multiple trading pairs:**

```bash
python main.py --symbols BTCUSDT ETHUSDT ADAUSDT
```

**Adjust check interval:**

```bash
python main.py --interval 30  # Check every 30 seconds
```

**Dry run mode (no actual trades):**

```bash
python main.py --dry-run
```

### Command Line Options

| Option              | Description                          | Default  |
| ------------------- | ------------------------------------ | -------- |
| `--strategy`        | Trading strategy (rsi/macd/combined) | combined |
| `--symbols`         | Trading pairs to monitor             | BTCUSDT  |
| `--interval`        | Check interval in seconds            | 60       |
| `--test-connection` | Test API connection and exit         | -        |
| `--dry-run`         | Simulation mode (no trades)          | -        |

## 📊 Trading Strategies

### RSI Strategy

- **Buy Signal**: RSI < 30 (oversold) and declining
- **Sell Signal**: RSI > 70 (overbought) and rising
- **Timeframe**: 5-minute candles

### MACD Strategy

- **Buy Signal**: MACD line crosses above signal line
- **Sell Signal**: MACD line crosses below signal line
- **Timeframe**: 15-minute candles

### Combined Strategy

- Uses both RSI and MACD signals
- Requires confirmation from orderbook analysis
- More conservative approach with higher accuracy

## ⚙️ Configuration

Edit the `.env` file to customize bot behavior:

```bash
# Trading Configuration
TRADING_PAIR=BTCUSDT
SANDBOX_MODE=false

# Risk Management
MAX_POSITION_SIZE=100
STOP_LOSS_PERCENTAGE=2.0
TAKE_PROFIT_PERCENTAGE=3.0

# Strategy Parameters
RSI_PERIOD=14
RSI_OVERSOLD=30
RSI_OVERBOUGHT=70
```

## 🛡️ Risk Management

The bot includes several risk management features:

- **Stop Loss**: Automatically set at 2% loss (configurable)
- **Take Profit**: Automatically set at 3% profit (configurable)
- **Position Sizing**: Uses maximum 10% of available balance per trade
- **Maximum Position Size**: Configurable limit on position size
- **Balance Validation**: Ensures sufficient funds before trading

## 📈 Monitoring

The bot provides real-time status updates including:

- Current account balance
- Active positions and P&L
- Trading signals and reasoning
- Risk metrics and exposure
- Execution confirmations

## 📝 Logging

All bot activities are logged to `trading_bot.log` including:

- Trading signals and decisions
- Order executions and failures
- Risk management actions
- API errors and warnings

## ⚠️ Important Warnings

1. **Start Small**: Begin with small amounts to test the bot
2. **Monitor Closely**: Always supervise automated trading
3. **Risk Management**: Never risk more than you can afford to lose
4. **Market Conditions**: Bot performance varies with market conditions
5. **API Limits**: Be aware of Bitget's API rate limits
6. **Security**: Keep your API keys secure and never share them

## 🔧 Troubleshooting

### Common Issues

**"Configuration error: Missing required configuration"**

- Ensure all API credentials are set in `.env` file

**"API connection failed"**

- Verify API credentials are correct
- Check if API key has trading permissions
- Ensure IP restrictions allow your connection

**"Insufficient balance for trading"**

- Ensure you have at least $10 USDT in your account
- Check that funds are in spot trading account

**"Position size validation failed"**

- Reduce MAX_POSITION_SIZE in configuration
- Ensure you have sufficient balance for the trade

### Getting Help

1. Check the log file `trading_bot.log` for detailed error information
2. Verify your Bitget API settings and permissions
3. Test with `--test-connection` flag to verify setup
4. Start with `--dry-run` mode to test without real trades

## 📄 File Structure

```
getapi/
├── main.py              # Main entry point
├── trading_bot.py       # Main bot orchestration
├── bitget_client.py     # Bitget API client
├── market_data.py       # Market data and technical analysis
├── trading_strategy.py  # Trading strategies
├── risk_manager.py      # Risk management
├── config.py           # Configuration management
├── requirements.txt    # Python dependencies
├── env_example.txt     # Environment variables example
└── README.md          # This file
```

## 📜 License

This project is for educational purposes. Use at your own risk. The authors are not responsible for any financial losses.

## 🤝 Contributing

Feel free to submit issues, feature requests, or improvements to make this bot even better!

---

**Happy Trading! 🚀📈**
