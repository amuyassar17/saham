"""
Broker Activity Simulator
Simulates broker flow analysis using volume and price patterns from Yahoo Finance data
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enum import Enum


class Phase(Enum):
    ACCUMULATION = "accumulation"
    DISTRIBUTION = "distribution"
    MIXED = "mixed"


class BrokerSimulator:
    """
    Simulates broker activity from volume and price data
    
    Logic:
    - Accumulation: Price up + high volume, or price stable + increasing volume
    - Distribution: Price down + high volume, or price up + decreasing volume
    - Mixed: Neutral patterns
    """
    
    def __init__(self, df: pd.DataFrame, symbol: str = ""):
        self.df = df.copy()
        self.symbol = symbol
        self._prepare_data()
    
    def _prepare_data(self):
        """Calculate required metrics for simulation"""
        if len(self.df) < 5:
            return
        
        # Calculate returns
        self.df['return'] = self.df['close'].pct_change()
        
        # Calculate volume ratio vs 20-day average
        self.df['volume_sma20'] = self.df['volume'].rolling(window=20).mean()
        self.df['volume_ratio'] = self.df['volume'] / self.df['volume_sma20']
        
        # On Balance Volume (OBV)
        self.df['obv'] = (np.sign(self.df['close'].diff()) * self.df['volume']).fillna(0).cumsum()
        
        # Money Flow Multiplier
        hl_range = self.df['high'] - self.df['low']
        self.df['mf_multiplier'] = np.where(
            hl_range != 0,
            ((self.df['close'] - self.df['low']) - (self.df['high'] - self.df['close'])) / hl_range,
            0
        )
        
        # Money Flow Volume
        self.df['mf_volume'] = self.df['mf_multiplier'] * self.df['volume']
        
        # Accumulation/Distribution Line
        self.df['ad_line'] = self.df['mf_volume'].cumsum()
        
        # Net volume estimation (simulated)
        # Positive = buying pressure, Negative = selling pressure
        self.df['net_volume'] = self.df['mf_volume'].rolling(window=5).sum()
    
    def detect_phase(self) -> Dict:
        """
        Detect current market phase based on volume and price patterns
        """
        if len(self.df) < 20:
            return {'phase': Phase.MIXED, 'confidence': 0, 'reasons': []}
        
        latest = self.df.iloc[-5:]  # Last 5 days
        recent = self.df.iloc[-20:]  # Last 20 days
        
        # Calculate metrics
        price_trend = latest['close'].iloc[-1] / latest['close'].iloc[0] - 1
        volume_trend = latest['volume'].mean() / recent['volume'].mean()
        obv_trend = latest['obv'].iloc[-1] - latest['obv'].iloc[0]
        ad_trend = latest['ad_line'].iloc[-1] - latest['ad_line'].iloc[0]
        net_vol = latest['net_volume'].mean()
        
        # Scoring
        accum_score = 0
        dist_score = 0
        reasons = []
        
        # Price trend
        if price_trend > 0.02:  # >2% up
            accum_score += 2
            reasons.append("Price uptrend")
        elif price_trend < -0.02:  # >2% down
            dist_score += 2
            reasons.append("Price downtrend")
        
        # Volume above average
        if volume_trend > 1.5:
            if price_trend > 0:
                accum_score += 3
                reasons.append("High volume + price up")
            else:
                dist_score += 3
                reasons.append("High volume + price down")
        
        # OBV trend
        if obv_trend > 0:
            accum_score += 2
            reasons.append("OBV rising")
        elif obv_trend < 0:
            dist_score += 2
            reasons.append("OBV falling")
        
        # A/D line
        if ad_trend > 0:
            accum_score += 2
            reasons.append("A/D line positive")
        elif ad_trend < 0:
            dist_score += 2
            reasons.append("A/D line negative")
        
        # Net volume
        if net_vol > 0:
            accum_score += 1
        else:
            dist_score += 1
        
        # Determine phase
        total = accum_score + dist_score
        if total == 0:
            phase = Phase.MIXED
            confidence = 50
        elif accum_score > dist_score * 1.5:
            phase = Phase.ACCUMULATION
            confidence = min(95, int((accum_score / total) * 100))
        elif dist_score > accum_score * 1.5:
            phase = Phase.DISTRIBUTION
            confidence = min(95, int((dist_score / total) * 100))
        else:
            phase = Phase.MIXED
            confidence = 50
        
        return {
            'phase': phase,
            'confidence': confidence,
            'reasons': reasons[:3],
            'accum_score': accum_score,
            'dist_score': dist_score,
        }
    
    def get_net_lot_estimation(self) -> Dict:
        """
        Estimate net lot from volume analysis
        Returns simulated buy/sell lot estimation
        """
        if len(self.df) < 20:
            return {'net_lot': 0, 'buy_est': 0, 'sell_est': 0}
        
        recent = self.df.iloc[-20:]
        
        # Calculate net volume in lots (1 lot = 100 shares)
        total_volume = recent['volume'].sum()
        net_mf_volume = recent['mf_volume'].sum()
        
        # Estimate buy/sell split
        if total_volume > 0:
            buy_ratio = (0.5 + (net_mf_volume / total_volume) * 0.5)
            buy_ratio = max(0, min(1, buy_ratio))
        else:
            buy_ratio = 0.5
        
        total_lots = total_volume / 100
        buy_est = total_lots * buy_ratio
        sell_est = total_lots * (1 - buy_ratio)
        net_lot = buy_est - sell_est
        
        return {
            'net_lot': int(net_lot),
            'buy_est': int(buy_est),
            'sell_est': int(sell_est),
            'total_lots': int(total_lots),
        }
    
    def get_active_days(self) -> Dict:
        """
        Count active trading days with significant activity
        """
        if len(self.df) < 5:
            return {'total': 0, 'buy_days': 0, 'sell_days': 0}
        
        recent = self.df.iloc[-22:]  # ~1 month
        
        # Count days above average volume
        avg_vol = recent['volume'].mean()
        active = recent[recent['volume'] > avg_vol * 0.8]
        
        buy_days = len(active[active['return'] > 0])
        sell_days = len(active[active['return'] < 0])
        
        return {
            'total': len(active),
            'buy_days': buy_days,
            'sell_days': sell_days,
            'concentration': round(len(active) / len(recent) * 100, 0),
        }
    
    def get_calendar_data(self, days: int = 60) -> List[Dict]:
        """
        Generate calendar heatmap data
        Returns daily activity for heatmap visualization
        """
        if len(self.df) < 5:
            return []
        
        recent = self.df.tail(days)
        calendar = []
        
        avg_volume = self.df['volume'].mean()
        
        for idx, row in recent.iterrows():
            date = idx if isinstance(idx, datetime) else pd.to_datetime(idx)
            
            # Calculate activity intensity
            vol_ratio = row['volume'] / avg_volume if avg_volume > 0 else 1
            net_vol = row.get('net_volume', 0)
            
            # Determine activity type
            if row['close'] > row['open']:
                activity_type = 'buy'
                intensity = min(100, vol_ratio * 50)
            else:
                activity_type = 'sell'
                intensity = min(100, vol_ratio * 50)
            
            calendar.append({
                'date': date.strftime('%Y-%m-%d'),
                'type': activity_type,
                'intensity': round(intensity, 0),
                'net_lot': int(net_vol / 100) if not pd.isna(net_vol) else 0,
                'volume': int(row['volume']),
            })
        
        return calendar
    
    def get_full_analysis(self) -> Dict:
        """Get complete broker activity simulation"""
        phase_info = self.detect_phase()
        net_lot = self.get_net_lot_estimation()
        active_days = self.get_active_days()
        
        return {
            'symbol': self.symbol,
            'phase': phase_info['phase'].value,
            'phase_confidence': phase_info['confidence'],
            'phase_reasons': phase_info['reasons'],
            'net_lot': net_lot['net_lot'],
            'buy_est': net_lot['buy_est'],
            'sell_est': net_lot['sell_est'],
            'active_days': active_days['total'],
            'buy_days': active_days['buy_days'],
            'sell_days': active_days['sell_days'],
            'concentration': active_days['concentration'],
        }


def analyze_broker_activity(df: pd.DataFrame, symbol: str = "") -> Dict:
    """Convenience function to analyze broker activity"""
    simulator = BrokerSimulator(df, symbol)
    return simulator.get_full_analysis()


def get_calendar_activity(df: pd.DataFrame, days: int = 60) -> List[Dict]:
    """Convenience function to get calendar data"""
    simulator = BrokerSimulator(df)
    return simulator.get_calendar_data(days)
