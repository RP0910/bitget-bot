import asyncio
import websockets
import json
import logging
from typing import Dict, Callable, Optional
from datetime import datetime

class BitgetWebSocketClient:
    """WebSocket client for real-time Bitget data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.ws_url = "wss://ws.bitget.com/spot/v1"
        self.connection = None
        self.subscriptions = {}
        self.message_handlers = {}
        self.is_connected = False
        
    async def connect(self):
        """Connect to Bitget WebSocket"""
        try:
            self.connection = await websockets.connect(self.ws_url)
            self.is_connected = True
            self.logger.info("WebSocket connected to Bitget")
            
            # Start listening for messages
            asyncio.create_task(self._listen())
            
        except Exception as e:
            self.logger.error(f"Failed to connect to WebSocket: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from WebSocket"""
        if self.connection:
            await self.connection.close()
            self.is_connected = False
            self.logger.info("WebSocket disconnected")
    
    async def subscribe_ticker(self, symbol: str, callback: Callable):
        """Subscribe to ticker updates for a symbol"""
        if not self.is_connected:
            await self.connect()
        
        subscribe_msg = {
            "op": "subscribe",
            "args": [
                {
                    "instType": "sp",
                    "channel": f"ticker_{symbol}",
                    "instId": symbol
                }
            ]
        }
        
        await self.connection.send(json.dumps(subscribe_msg))
        self.subscriptions[f"ticker_{symbol}"] = symbol
        self.message_handlers[f"ticker_{symbol}"] = callback
        self.logger.info(f"Subscribed to ticker for {symbol}")
    
    async def subscribe_kline(self, symbol: str, interval: str, callback: Callable):
        """Subscribe to kline updates for a symbol"""
        if not self.is_connected:
            await self.connect()
        
        subscribe_msg = {
            "op": "subscribe",
            "args": [
                {
                    "instType": "sp",
                    "channel": f"candle_{interval}_{symbol}",
                    "instId": symbol
                }
            ]
        }
        
        await self.connection.send(json.dumps(subscribe_msg))
        channel = f"candle_{interval}_{symbol}"
        self.subscriptions[channel] = symbol
        self.message_handlers[channel] = callback
        self.logger.info(f"Subscribed to {interval} klines for {symbol}")
    
    async def subscribe_orderbook(self, symbol: str, callback: Callable):
        """Subscribe to orderbook updates for a symbol"""
        if not self.is_connected:
            await self.connect()
        
        subscribe_msg = {
            "op": "subscribe",
            "args": [
                {
                    "instType": "sp",
                    "channel": f"books_{symbol}",
                    "instId": symbol
                }
            ]
        }
        
        await self.connection.send(json.dumps(subscribe_msg))
        self.subscriptions[f"books_{symbol}"] = symbol
        self.message_handlers[f"books_{symbol}"] = callback
        self.logger.info(f"Subscribed to orderbook for {symbol}")
    
    async def _listen(self):
        """Listen for incoming WebSocket messages"""
        try:
            async for message in self.connection:
                data = json.loads(message)
                await self._handle_message(data)
        except websockets.exceptions.ConnectionClosed:
            self.logger.warning("WebSocket connection closed")
            self.is_connected = False
        except Exception as e:
            self.logger.error(f"Error in WebSocket listener: {e}")
            self.is_connected = False
    
    async def _handle_message(self, data: Dict):
        """Handle incoming WebSocket messages"""
        try:
            if "data" in data and data["data"]:
                for item in data["data"]:
                    channel = item.get("instType", "") + "_" + item.get("instId", "")
                    
                    # Find the handler for this channel
                    for sub_channel, handler in self.message_handlers.items():
                        if sub_channel in channel:
                            await handler(item)
                            break
        except Exception as e:
            self.logger.error(f"Error handling WebSocket message: {e}")
    
    async def ping(self):
        """Send ping to keep connection alive"""
        if self.is_connected:
            ping_msg = {"op": "ping"}
            await self.connection.send(json.dumps(ping_msg))