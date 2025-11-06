from typing import Dict, Any, Optional, List
import time
from dataclasses import dataclass
from enum import Enum
from config import Config
from bitget_client import BitgetClient

class OrderStatus(Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    PARTIAL_FILLED = "partial_filled"

@dataclass
class Position:
    symbol: str
    side: str  # 'buy' or 'sell'
    size: float
    entry_price: float
    current_price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    timestamp: float = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()
    
    @property
    def pnl(self) -> float:
        """Calculate unrealized PnL"""
        if self.side == 'buy':
            return (self.current_price - self.entry_price) * self.size
        else:
            return (self.entry_price - self.current_price) * self.size
    
    @property
    def pnl_percentage(self) -> float:
        """Calculate PnL percentage"""
        if self.entry_price == 0:
            return 0
        return (self.pnl / (self.entry_price * self.size)) * 100

class RiskManager:
    """Risk management for trading operations"""
    
    def __init__(self, client: BitgetClient):
        self.client = client
        self.positions: Dict[str, Position] = {}
        self.max_position_size = Config.MAX_POSITION_SIZE
        self.stop_loss_percentage = Config.STOP_LOSS_PERCENTAGE
        self.take_profit_percentage = Config.TAKE_PROFIT_PERCENTAGE
        
    def calculate_stop_loss(self, entry_price: float, side: str) -> float:
        """Calculate stop loss price"""
        if side == 'buy':
            return entry_price * (1 - self.stop_loss_percentage / 100)
        else:
            return entry_price * (1 + self.stop_loss_percentage / 100)
    
    def calculate_take_profit(self, entry_price: float, side: str) -> float:
        """Calculate take profit price"""
        if side == 'buy':
            return entry_price * (1 + self.take_profit_percentage / 100)
        else:
            return entry_price * (1 - self.take_profit_percentage / 100)
    
    def validate_position_size(self, size: float, current_price: float, available_balance: float) -> bool:
        """Validate if position size is within risk limits"""
        position_value = size * current_price
        
        # Check against maximum position size
        if size > self.max_position_size:
            return False
        
        # Check against available balance (use max 50% of balance)
        max_position_value = available_balance * 0.5
        if position_value > max_position_value:
            return False
        
        return True
    
    def add_position(self, symbol: str, side: str, size: float, entry_price: float) -> Position:
        """Add a new position"""
        stop_loss = self.calculate_stop_loss(entry_price, side)
        take_profit = self.calculate_take_profit(entry_price, side)
        
        position = Position(
            symbol=symbol,
            side=side,
            size=size,
            entry_price=entry_price,
            current_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit
        )
        
        position_key = f"{symbol}_{side}"
        self.positions[position_key] = position
        return position
    
    def update_position_price(self, symbol: str, side: str, current_price: float):
        """Update current price for a position"""
        position_key = f"{symbol}_{side}"
        if position_key in self.positions:
            self.positions[position_key].current_price = current_price
    
    def remove_position(self, symbol: str, side: str):
        """Remove a position"""
        position_key = f"{symbol}_{side}"
        if position_key in self.positions:
            del self.positions[position_key]
    
    def check_stop_loss_triggers(self) -> List[Position]:
        """Check which positions should trigger stop loss"""
        triggered_positions = []
        
        for position in self.positions.values():
            if position.stop_loss is None:
                continue
                
            should_trigger = False
            if position.side == 'buy' and position.current_price <= position.stop_loss:
                should_trigger = True
            elif position.side == 'sell' and position.current_price >= position.stop_loss:
                should_trigger = True
                
            if should_trigger:
                triggered_positions.append(position)
        
        return triggered_positions
    
    def check_take_profit_triggers(self) -> List[Position]:
        """Check which positions should trigger take profit"""
        triggered_positions = []
        
        for position in self.positions.values():
            if position.take_profit is None:
                continue
                
            should_trigger = False
            if position.side == 'buy' and position.current_price >= position.take_profit:
                should_trigger = True
            elif position.side == 'sell' and position.current_price <= position.take_profit:
                should_trigger = True
                
            if should_trigger:
                triggered_positions.append(position)
        
        return triggered_positions
    
    def get_portfolio_pnl(self) -> Dict[str, float]:
        """Get total portfolio PnL"""
        total_pnl = 0
        total_pnl_percentage = 0
        position_count = len(self.positions)
        
        for position in self.positions.values():
            total_pnl += position.pnl
            total_pnl_percentage += position.pnl_percentage
        
        avg_pnl_percentage = total_pnl_percentage / position_count if position_count > 0 else 0
        
        return {
            'total_pnl': total_pnl,
            'average_pnl_percentage': avg_pnl_percentage,
            'position_count': position_count
        }
    
    def get_position_summary(self) -> List[Dict[str, Any]]:
        """Get summary of all positions"""
        summary = []
        for position in self.positions.values():
            summary.append({
                'symbol': position.symbol,
                'side': position.side,
                'size': position.size,
                'entry_price': position.entry_price,
                'current_price': position.current_price,
                'pnl': position.pnl,
                'pnl_percentage': position.pnl_percentage,
                'stop_loss': position.stop_loss,
                'take_profit': position.take_profit,
                'timestamp': position.timestamp
            })
        return summary
    
    def calculate_portfolio_risk(self, total_balance: float) -> Dict[str, Any]:
        """Calculate overall portfolio risk metrics"""
        total_exposure = 0
        max_loss = 0
        
        for position in self.positions.values():
            position_value = position.size * position.current_price
            total_exposure += position_value
            
            # Calculate maximum potential loss (to stop loss)
            if position.stop_loss:
                if position.side == 'buy':
                    potential_loss = (position.entry_price - position.stop_loss) * position.size
                else:
                    potential_loss = (position.stop_loss - position.entry_price) * position.size
                max_loss += potential_loss
        
        exposure_percentage = (total_exposure / total_balance * 100) if total_balance > 0 else 0
        risk_percentage = (max_loss / total_balance * 100) if total_balance > 0 else 0
        
        return {
            'total_exposure': total_exposure,
            'exposure_percentage': exposure_percentage,
            'maximum_potential_loss': max_loss,
            'risk_percentage': risk_percentage,
            'total_balance': total_balance
        }
