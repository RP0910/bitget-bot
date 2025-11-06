import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the trading bot"""
    
    # API Configuration
    API_KEY = os.getenv('BITGET_API_KEY')
    SECRET_KEY = os.getenv('BITGET_SECRET_KEY')
    PASSPHRASE = os.getenv('BITGET_PASSPHRASE')
    BASE_URL = os.getenv('BASE_URL', 'https://api.bitget.com')
    SANDBOX_MODE = os.getenv('SANDBOX_MODE', 'true').lower() == 'true'
    
    # Trading Configuration
    TRADING_PAIR = os.getenv('TRADING_PAIR', 'ETHUSDT')
    
    # Risk Management
    MAX_POSITION_SIZE = float(os.getenv('MAX_POSITION_SIZE', 100))
    STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', 2.0))
    TAKE_PROFIT_PERCENTAGE = float(os.getenv('TAKE_PROFIT_PERCENTAGE', 3.0))
    
    # Strategy Parameters
    RSI_PERIOD = int(os.getenv('RSI_PERIOD', 14))
    RSI_OVERSOLD = float(os.getenv('RSI_OVERSOLD', 30))
    RSI_OVERBOUGHT = float(os.getenv('RSI_OVERBOUGHT', 70))
    
    @classmethod
    def validate_config(cls):
        """Validate that all required configuration is present"""
        required_fields = ['API_KEY', 'SECRET_KEY', 'PASSPHRASE']
        missing_fields = []
        
        for field in required_fields:
            if not getattr(cls, field):
                missing_fields.append(field)
        
        if missing_fields:
            raise ValueError(f"Missing required configuration: {', '.join(missing_fields)}")
        
        return True
