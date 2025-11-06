import requests
import hmac
import hashlib
import base64
import time
import json
from typing import Dict, List, Optional, Any
from config import Config

class BitgetClient:
    """Bitget API Client for trading operations"""
    
    def __init__(self):
        """Initialize the Bitget client with configuration"""
        Config.validate_config()
        self.api_key = Config.API_KEY
        self.secret_key = Config.SECRET_KEY
        self.passphrase = Config.PASSPHRASE
        self.base_url = Config.BASE_URL
        self.session = requests.Session()
        
    def _generate_signature(self, timestamp: str, method: str, request_path: str, body: str = "") -> str:
        """Generate signature for API authentication"""
        message = timestamp + method + request_path + body
        signature = hmac.new(
            self.secret_key.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        return base64.b64encode(signature).decode('utf-8')
    
    def _get_headers(self, method: str, request_path: str, body: str = "") -> Dict[str, str]:
        """Generate headers for API requests"""
        timestamp = str(int(time.time() * 1000))
        signature = self._generate_signature(timestamp, method, request_path, body)
        
        return {
            'ACCESS-KEY': self.api_key,
            'ACCESS-SIGN': signature,
            'ACCESS-TIMESTAMP': timestamp,
            'ACCESS-PASSPHRASE': self.passphrase,
            'Content-Type': 'application/json',
            'locale': 'en-US'
        }
    
    def _make_request(self, method: str, endpoint: str, params: Optional[Dict] = None, data: Optional[Dict] = None) -> Dict[str, Any]:
        """Make authenticated request to Bitget API"""
        url = f"{self.base_url}{endpoint}"
        body = ""
        
        if method.upper() == 'GET' and params:
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            url += f"?{query_string}"
            endpoint += f"?{query_string}"
        elif data:
            body = json.dumps(data)
        
        headers = self._get_headers(method.upper(), endpoint, body)
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, headers=headers)
            elif method.upper() == 'POST':
                response = self.session.post(url, headers=headers, data=body)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            print(f"API request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response: {e.response.text}")
            raise
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get account information"""
        return self._make_request('GET', '/api/v2/spot/account/info')
    
    def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Get ticker information for a symbol"""
        return self._make_request('GET', '/api/v2/spot/market/ticker', {'symbol': symbol})
    
    def get_klines(self, symbol: str, granularity: str = '1m', limit: int = 100) -> Dict[str, Any]:
        """Get kline/candlestick data"""
        params = {
            'symbol': symbol,
            'granularity': granularity,
            'limit': limit
        }
        return self._make_request('GET', '/api/v2/spot/market/candles', params)
    
    def get_orderbook(self, symbol: str, limit: int = 50) -> Dict[str, Any]:
        """Get orderbook data"""
        params = {
            'symbol': symbol,
            'limit': limit
        }
        return self._make_request('GET', '/api/v2/spot/market/orderbook', params)
    
    def place_order(self, symbol: str, side: str, order_type: str, size: str, price: str = None) -> Dict[str, Any]:
        """Place a trading order"""
        order_data = {
            'symbol': symbol,
            'side': side,  # 'buy' or 'sell'
            'orderType': order_type,  # 'limit', 'market'
            'size': size
        }
        
        if order_type == 'limit' and price:
            order_data['price'] = price
            
        return self._make_request('POST', '/api/v2/spot/trade/place-order', data=order_data)
    
    def cancel_order(self, symbol: str, order_id: str) -> Dict[str, Any]:
        """Cancel an order"""
        data = {
            'symbol': symbol,
            'orderId': order_id
        }
        return self._make_request('POST', '/api/v2/spot/trade/cancel-order', data=data)
    
    def get_open_orders(self, symbol: str = None) -> Dict[str, Any]:
        """Get open orders"""
        params = {}
        if symbol:
            params['symbol'] = symbol
        return self._make_request('GET', '/api/v2/spot/trade/unfilled-orders', params)
    
    def get_order_history(self, symbol: str = None, limit: int = 100) -> Dict[str, Any]:
        """Get order history"""
        params = {'limit': limit}
        if symbol:
            params['symbol'] = symbol
        return self._make_request('GET', '/api/v2/spot/trade/history-orders', params)
    
    def get_balance(self) -> Dict[str, Any]:
        """Get account balance"""
        return self._make_request('GET', '/api/v2/spot/account/assets')
