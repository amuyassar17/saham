"""
Gorengan (Penny Stock) Advanced Analyzer Module
Comprehensive analysis for high-volatility penny stocks

Features:
1. Pump & Dump Pattern Detection
2. Gorengan Risk Score
3. Optimal Entry Timing
4. Unusual Activity Alerts
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum


class PumpPhase(Enum):
    """Phases in a pump & dump cycle"""
    ACCUMULATION = "accumulation"  # Quiet before the storm
    EARLY_PUMP = "early_pump"      # Starting to move, best entry
    MID_PUMP = "mid_pump"          # Momentum strong, risky entry
    LATE_PUMP = "late_pump"        # Near top, avoid entry
    DISTRIBUTION = "distribution"  # Smart money selling
    DUMP = "dump"                  # Crash phase


class RiskLevel(Enum):
    """Risk levels for gorengan stocks"""
    LOW = "low"           # Unusual for gorengan
    MODERATE = "moderate" # Manageable risk
    HIGH = "high"         # Standard gorengan risk
    EXTREME = "extreme"   # Very dangerous
    CRITICAL = "critical" # Don't touch


@dataclass
class GorenganAnalysis:
    """Complete gorengan analysis result"""
    symbol: str
    is_gorengan: bool
    gorengan_score: int  # 0-100, higher = more gorengan-like
    risk_score: int      # 0-100, higher = more risky
    risk_level: RiskLevel
    pump_phase: Optional[PumpPhase]
    entry_timing: str    # "optimal", "acceptable", "risky", "avoid"
    signals: List[str]
    warnings: List[str]
    metrics: Dict


class GorenganAnalyzer:
    """
    Advanced analyzer for gorengan (penny) stocks
    
    Detects:
    - Pump & dump patterns
    - Risk levels
    - Optimal entry timing
    - Unusual activity
    """
    
    def __init__(self, df: pd.DataFrame, symbol: str = ""):
        """
        Initialize with OHLCV DataFrame
        
        Args:
            df: DataFrame with open, high, low, close, volume columns
            symbol: Stock symbol
        """
        self.df = df.copy()
        self.symbol = symbol
        self.df.columns = [col.lower() for col in self.df.columns]
        
        # Pre-calculate metrics
        self._calculate_metrics()
    
    def _calculate_metrics(self):
        """Calculate all necessary metrics"""
        # Volume metrics
        self.df['volume_sma_5'] = self.df['volume'].rolling(5).mean()
        self.df['volume_sma_20'] = self.df['volume'].rolling(20).mean()
        self.df['volume_ratio'] = self.df['volume'] / self.df['volume_sma_20']
        self.df['volume_ratio_5d'] = self.df['volume'] / self.df['volume_sma_5']
        
        # Price change metrics
        self.df['daily_change'] = self.df['close'].pct_change() * 100
        self.df['change_3d'] = self.df['close'].pct_change(3) * 100
        self.df['change_5d'] = self.df['close'].pct_change(5) * 100
        self.df['change_10d'] = self.df['close'].pct_change(10) * 100
        
        # Volatility metrics
        self.df['daily_range'] = ((self.df['high'] - self.df['low']) / self.df['low']) * 100
        self.df['atr_5'] = self.df['daily_range'].rolling(5).mean()
        self.df['atr_20'] = self.df['daily_range'].rolling(20).mean()
        
        # Position in range
        self.df['range_position'] = (self.df['close'] - self.df['low']) / (self.df['high'] - self.df['low'] + 0.0001)
        
        # RSI
        delta = self.df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / (loss + 0.0001)
        self.df['rsi'] = 100 - (100 / (1 + rs))
        
        # Momentum
        self.df['momentum_3d'] = self.df['close'] / self.df['close'].shift(3) - 1
        self.df['momentum_5d'] = self.df['close'] / self.df['close'].shift(5) - 1
    
    def analyze(self) -> GorenganAnalysis:
        """
        Perform complete gorengan analysis
        
        Returns:
            GorenganAnalysis object with all metrics
        """
        if len(self.df) < 20:
            return self._empty_analysis()
        
        latest = self.df.iloc[-1]
        
        # Calculate scores
        gorengan_score = self._calculate_gorengan_score()
        risk_score, risk_level = self._calculate_risk_score()
        pump_phase = self._detect_pump_phase()
        entry_timing = self._determine_entry_timing(pump_phase, risk_score)
        signals, warnings = self._generate_signals_warnings(pump_phase, risk_score)
        
        metrics = self._compile_metrics()
        
        return GorenganAnalysis(
            symbol=self.symbol,
            is_gorengan=gorengan_score >= 50,
            gorengan_score=gorengan_score,
            risk_score=risk_score,
            risk_level=risk_level,
            pump_phase=pump_phase,
            entry_timing=entry_timing,
            signals=signals,
            warnings=warnings,
            metrics=metrics
        )
    
    def _calculate_gorengan_score(self) -> int:
        """
        Calculate how 'gorengan' a stock is (0-100)
        
        Criteria:
        - Low price (penny stock)
        - High volatility
        - Volume spikes
        - Price momentum
        """
        score = 0
        latest = self.df.iloc[-1]
        price = latest['close']
        
        # 1. Price tier (max 25 points)
        if price <= 100:
            score += 25
        elif price <= 200:
            score += 20
        elif price <= 500:
            score += 15
        elif price <= 1000:
            score += 10
        elif price <= 2000:
            score += 5
        
        # 2. Volatility (max 25 points)
        atr_pct = latest.get('atr_5', 0)
        if atr_pct >= 10:
            score += 25
        elif atr_pct >= 7:
            score += 20
        elif atr_pct >= 5:
            score += 15
        elif atr_pct >= 3:
            score += 10
        
        # 3. Volume spike (max 25 points)
        vol_ratio = latest.get('volume_ratio', 1)
        if vol_ratio >= 5:
            score += 25
        elif vol_ratio >= 3:
            score += 20
        elif vol_ratio >= 2:
            score += 15
        elif vol_ratio >= 1.5:
            score += 10
        
        # 4. Recent price movement (max 25 points)
        change_5d = latest.get('change_5d', 0)
        if abs(change_5d) >= 30:
            score += 25
        elif abs(change_5d) >= 20:
            score += 20
        elif abs(change_5d) >= 10:
            score += 15
        elif abs(change_5d) >= 5:
            score += 10
        
        return min(100, score)
    
    def _calculate_risk_score(self) -> Tuple[int, RiskLevel]:
        """
        Calculate risk score (0-100) and risk level
        
        Risk factors:
        - Already pumped significantly
        - Very low liquidity
        - Extreme volatility
        - Near resistance
        - Late in pump cycle
        """
        score = 0
        latest = self.df.iloc[-1]
        
        # 1. Already pumped risk (0-30)
        change_5d = latest.get('change_5d', 0)
        if change_5d >= 50:
            score += 30
        elif change_5d >= 30:
            score += 25
        elif change_5d >= 20:
            score += 20
        elif change_5d >= 10:
            score += 15
        elif change_5d >= 5:
            score += 10
        
        # 2. Volatility risk (0-25)
        atr_pct = latest.get('atr_5', 0)
        if atr_pct >= 15:
            score += 25
        elif atr_pct >= 10:
            score += 20
        elif atr_pct >= 7:
            score += 15
        elif atr_pct >= 5:
            score += 10
        
        # 3. Volume anomaly risk (0-20)
        vol_ratio = latest.get('volume_ratio', 1)
        if vol_ratio >= 10:
            score += 20  # Extreme volume could mean distribution
        elif vol_ratio >= 5:
            score += 15
        elif vol_ratio >= 3:
            score += 10
        
        # 4. RSI overbought risk (0-15)
        rsi = latest.get('rsi', 50)
        if rsi >= 80:
            score += 15
        elif rsi >= 70:
            score += 10
        elif rsi >= 60:
            score += 5
        
        # 5. Position in range risk (0-10)
        range_pos = latest.get('range_position', 0.5)
        if range_pos >= 0.9:  # Near high of the day
            score += 10
        elif range_pos >= 0.7:
            score += 5
        
        score = min(100, score)
        
        # Determine risk level
        if score >= 80:
            level = RiskLevel.CRITICAL
        elif score >= 60:
            level = RiskLevel.EXTREME
        elif score >= 40:
            level = RiskLevel.HIGH
        elif score >= 20:
            level = RiskLevel.MODERATE
        else:
            level = RiskLevel.LOW
        
        return score, level
    
    def _detect_pump_phase(self) -> Optional[PumpPhase]:
        """
        Detect current phase in pump & dump cycle
        
        Phases:
        1. Accumulation - Low volume, sideways price
        2. Early Pump - Volume starting to increase, price moving up
        3. Mid Pump - Strong momentum, high volume
        4. Late Pump - Extreme volume, parabolic move
        5. Distribution - High volume but price stalling
        6. Dump - Price falling sharply
        """
        if len(self.df) < 10:
            return None
        
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-2]
        
        vol_ratio = latest.get('volume_ratio', 1)
        vol_ratio_prev = prev.get('volume_ratio', 1)
        change_today = latest.get('daily_change', 0)
        change_3d = latest.get('change_3d', 0)
        change_5d = latest.get('change_5d', 0)
        rsi = latest.get('rsi', 50)
        range_pos = latest.get('range_position', 0.5)
        
        # DUMP phase - price dropping with volume
        if change_today < -5 and vol_ratio > 2:
            return PumpPhase.DUMP
        
        if change_3d < -10:
            return PumpPhase.DUMP
        
        # DISTRIBUTION phase - high volume but price stalling/dropping
        if vol_ratio > 3 and -3 < change_today < 3 and change_5d > 15:
            return PumpPhase.DISTRIBUTION
        
        if vol_ratio > 4 and change_today < 0 and change_5d > 10:
            return PumpPhase.DISTRIBUTION
        
        # LATE PUMP - extreme gains, very high RSI
        if change_5d > 40 and rsi > 75:
            return PumpPhase.LATE_PUMP
        
        if change_today > 15 and vol_ratio > 5 and rsi > 70:
            return PumpPhase.LATE_PUMP
        
        # MID PUMP - strong momentum
        if change_5d > 20 and vol_ratio > 2 and 50 < rsi < 75:
            return PumpPhase.MID_PUMP
        
        if change_today > 5 and vol_ratio > 3 and rsi > 55:
            return PumpPhase.MID_PUMP
        
        # EARLY PUMP - starting to move
        if 5 < change_5d < 20 and vol_ratio > 1.5 and rsi < 60:
            return PumpPhase.EARLY_PUMP
        
        if change_today > 3 and vol_ratio > 2 and rsi < 55:
            return PumpPhase.EARLY_PUMP
        
        # ACCUMULATION - quiet period
        if abs(change_5d) < 5 and vol_ratio < 1.5:
            return PumpPhase.ACCUMULATION
        
        return None
    
    def _determine_entry_timing(self, pump_phase: Optional[PumpPhase], risk_score: int) -> str:
        """
        Determine if now is a good time to enter
        
        Returns: "optimal", "acceptable", "risky", "avoid"
        """
        if pump_phase is None:
            return "uncertain"
        
        # Critical risk - always avoid
        if risk_score >= 80:
            return "avoid"
        
        phase_timing = {
            PumpPhase.ACCUMULATION: "wait",      # Not moving yet
            PumpPhase.EARLY_PUMP: "optimal",     # Best entry
            PumpPhase.MID_PUMP: "acceptable",    # Can enter but risky
            PumpPhase.LATE_PUMP: "risky",        # High risk entry
            PumpPhase.DISTRIBUTION: "avoid",     # Don't enter
            PumpPhase.DUMP: "avoid",             # Definitely don't enter
        }
        
        timing = phase_timing.get(pump_phase, "uncertain")
        
        # Adjust based on risk score
        if timing == "optimal" and risk_score > 50:
            timing = "acceptable"
        elif timing == "acceptable" and risk_score > 60:
            timing = "risky"
        
        return timing
    
    def _generate_signals_warnings(self, pump_phase: Optional[PumpPhase], risk_score: int) -> Tuple[List[str], List[str]]:
        """Generate trading signals and warnings"""
        signals = []
        warnings = []
        
        latest = self.df.iloc[-1]
        
        # Volume signals
        vol_ratio = latest.get('volume_ratio', 1)
        if vol_ratio >= 5:
            signals.append(f"🔥 Mega Volume Spike ({vol_ratio:.1f}x)")
        elif vol_ratio >= 3:
            signals.append(f"📈 High Volume ({vol_ratio:.1f}x)")
        elif vol_ratio >= 2:
            signals.append(f"📊 Above Average Volume ({vol_ratio:.1f}x)")
        
        # Price momentum signals
        change_5d = latest.get('change_5d', 0)
        if change_5d >= 30:
            signals.append(f"🚀 Strong 5D Momentum (+{change_5d:.1f}%)")
        elif change_5d >= 15:
            signals.append(f"💪 Good 5D Momentum (+{change_5d:.1f}%)")
        elif change_5d >= 5:
            signals.append(f"📈 Positive 5D Move (+{change_5d:.1f}%)")
        
        # Phase signals
        if pump_phase == PumpPhase.EARLY_PUMP:
            signals.append("🎯 Early Pump Phase - Good Entry")
        elif pump_phase == PumpPhase.MID_PUMP:
            signals.append("⚡ Mid Pump Phase - Momentum Strong")
        
        # Warnings
        if pump_phase == PumpPhase.LATE_PUMP:
            warnings.append("⚠️ Late Pump - High Risk Entry!")
        elif pump_phase == PumpPhase.DISTRIBUTION:
            warnings.append("🚨 Distribution Phase - Smart Money Exiting!")
        elif pump_phase == PumpPhase.DUMP:
            warnings.append("❌ DUMP in Progress - DO NOT BUY!")
        
        if risk_score >= 80:
            warnings.append("💀 CRITICAL RISK - Avoid This Stock!")
        elif risk_score >= 60:
            warnings.append("⚠️ Extreme Risk - Very Careful!")
        elif risk_score >= 40:
            warnings.append("⚡ High Risk - Use Tight Stop Loss")
        
        rsi = latest.get('rsi', 50)
        if rsi >= 80:
            warnings.append(f"📛 RSI Overbought ({rsi:.0f})")
        elif rsi >= 70:
            warnings.append(f"⚠️ RSI Getting High ({rsi:.0f})")
        
        if change_5d >= 40:
            warnings.append("🔺 Already up 40%+ - Late Entry Risk")
        
        return signals, warnings
    
    def _compile_metrics(self) -> Dict:
        """Compile all metrics into a dictionary"""
        latest = self.df.iloc[-1]
        
        return {
            'price': float(latest['close']),
            'daily_change': round(float(latest.get('daily_change', 0)), 2),
            'change_3d': round(float(latest.get('change_3d', 0)), 2),
            'change_5d': round(float(latest.get('change_5d', 0)), 2),
            'change_10d': round(float(latest.get('change_10d', 0)), 2),
            'volume_ratio': round(float(latest.get('volume_ratio', 1)), 2),
            'volume_ratio_5d': round(float(latest.get('volume_ratio_5d', 1)), 2),
            'atr_5': round(float(latest.get('atr_5', 0)), 2),
            'atr_20': round(float(latest.get('atr_20', 0)), 2),
            'rsi': round(float(latest.get('rsi', 50)), 1),
            'range_position': round(float(latest.get('range_position', 0.5)), 2),
        }
    
    def _empty_analysis(self) -> GorenganAnalysis:
        """Return empty analysis when data is insufficient"""
        return GorenganAnalysis(
            symbol=self.symbol,
            is_gorengan=False,
            gorengan_score=0,
            risk_score=0,
            risk_level=RiskLevel.LOW,
            pump_phase=None,
            entry_timing="unknown",
            signals=[],
            warnings=["Insufficient data for analysis"],
            metrics={}
        )
    
    def detect_unusual_activity(self) -> Dict:
        """
        Detect unusual activity that might indicate a stock is becoming gorengan
        
        Returns:
            Dict with unusual activity indicators
        """
        if len(self.df) < 20:
            return {'has_unusual_activity': False}
        
        latest = self.df.iloc[-1]
        prev_5d = self.df.iloc[-6:-1]
        
        unusual_signals = []
        unusual_score = 0
        
        # 1. Volume spike vs last 5 days
        avg_vol_5d = prev_5d['volume'].mean()
        today_vol = latest['volume']
        if avg_vol_5d > 0:
            vol_spike = today_vol / avg_vol_5d
            if vol_spike >= 5:
                unusual_signals.append(f"Volume {vol_spike:.1f}x dari 5 hari terakhir")
                unusual_score += 30
            elif vol_spike >= 3:
                unusual_signals.append(f"Volume {vol_spike:.1f}x dari 5 hari terakhir")
                unusual_score += 20
            elif vol_spike >= 2:
                unusual_signals.append(f"Volume {vol_spike:.1f}x dari 5 hari terakhir")
                unusual_score += 10
        
        # 2. Consecutive up days with volume
        up_days = 0
        for i in range(-1, -6, -1):
            if i < -len(self.df):
                break
            if self.df.iloc[i]['close'] > self.df.iloc[i-1]['close']:
                up_days += 1
            else:
                break
        
        if up_days >= 4:
            unusual_signals.append(f"{up_days} hari naik berturut-turut")
            unusual_score += 20
        elif up_days >= 3:
            unusual_signals.append(f"{up_days} hari naik berturut-turut")
            unusual_score += 10
        
        # 3. Breaking out of range
        high_20d = self.df['high'].tail(20).max()
        low_20d = self.df['low'].tail(20).min()
        range_pct = (high_20d - low_20d) / low_20d * 100
        
        if latest['close'] >= high_20d * 0.98:
            unusual_signals.append("Breakout dari high 20 hari")
            unusual_score += 15
        
        # 4. Gap up
        if len(self.df) >= 2:
            prev_close = self.df.iloc[-2]['close']
            gap_pct = (latest['open'] - prev_close) / prev_close * 100
            if gap_pct >= 5:
                unusual_signals.append(f"Gap up {gap_pct:.1f}%")
                unusual_score += 15
            elif gap_pct >= 3:
                unusual_signals.append(f"Gap up {gap_pct:.1f}%")
                unusual_score += 10
        
        # 5. Intraday volatility spike
        today_range = (latest['high'] - latest['low']) / latest['low'] * 100
        avg_range = self.df['daily_range'].tail(20).mean()
        if avg_range > 0 and today_range >= avg_range * 2:
            unusual_signals.append(f"Volatilitas intraday tinggi ({today_range:.1f}%)")
            unusual_score += 10
        
        return {
            'has_unusual_activity': unusual_score >= 30,
            'unusual_score': min(100, unusual_score),
            'signals': unusual_signals,
            'recommendation': self._get_unusual_recommendation(unusual_score)
        }
    
    def _get_unusual_recommendation(self, score: int) -> str:
        """Get recommendation based on unusual activity score"""
        if score >= 70:
            return "🔥 ALERT: Aktivitas sangat tidak biasa - Monitor ketat!"
        elif score >= 50:
            return "⚠️ Aktivitas tidak biasa terdeteksi - Masuk watchlist"
        elif score >= 30:
            return "👀 Ada tanda-tanda pergerakan - Perhatikan"
        else:
            return "Normal - Tidak ada aktivitas mencurigakan"
    
    def get_entry_recommendation(self) -> Dict:
        """
        Get detailed entry recommendation
        
        Returns:
            Dict with entry levels and timing
        """
        if len(self.df) < 10:
            return {'valid': False, 'reason': 'Insufficient data'}
        
        latest = self.df.iloc[-1]
        analysis = self.analyze()
        
        if analysis.entry_timing == "avoid":
            return {
                'valid': False,
                'reason': 'Timing tidak tepat - Hindari entry',
                'phase': analysis.pump_phase.value if analysis.pump_phase else None,
                'risk_level': analysis.risk_level.value,
            }
        
        # Calculate entry levels
        current_price = latest['close']
        atr = latest.get('atr_5', current_price * 0.05)
        atr_value = current_price * atr / 100
        
        if analysis.entry_timing == "optimal":
            # Optimal entry - can be aggressive
            entry_zone_low = current_price * 0.98
            entry_zone_high = current_price * 1.02
            stop_loss = current_price * 0.93  # 7% SL
            take_profit_1 = current_price * 1.10  # 10% TP
            take_profit_2 = current_price * 1.20  # 20% TP
            take_profit_3 = current_price * 1.30  # 30% TP
        elif analysis.entry_timing == "acceptable":
            # Acceptable entry - be more careful
            entry_zone_low = current_price * 0.97
            entry_zone_high = current_price * 1.01
            stop_loss = current_price * 0.95  # 5% SL
            take_profit_1 = current_price * 1.08  # 8% TP
            take_profit_2 = current_price * 1.15  # 15% TP
            take_profit_3 = current_price * 1.25  # 25% TP
        else:
            # Risky entry - tight stops
            entry_zone_low = current_price * 0.96
            entry_zone_high = current_price
            stop_loss = current_price * 0.96  # 4% SL
            take_profit_1 = current_price * 1.05  # 5% TP
            take_profit_2 = current_price * 1.10  # 10% TP
            take_profit_3 = current_price * 1.15  # 15% TP
        
        return {
            'valid': True,
            'timing': analysis.entry_timing,
            'phase': analysis.pump_phase.value if analysis.pump_phase else None,
            'risk_level': analysis.risk_level.value,
            'risk_score': analysis.risk_score,
            'current_price': round(current_price, 0),
            'entry_zone': {
                'low': round(entry_zone_low, 0),
                'high': round(entry_zone_high, 0),
            },
            'stop_loss': round(stop_loss, 0),
            'take_profit': {
                'tp1': round(take_profit_1, 0),
                'tp2': round(take_profit_2, 0),
                'tp3': round(take_profit_3, 0),
            },
            'position_sizing': self._suggest_position_size(analysis.risk_score),
        }
    
    def _suggest_position_size(self, risk_score: int) -> str:
        """Suggest position size based on risk"""
        if risk_score >= 70:
            return "Max 3% portfolio"
        elif risk_score >= 50:
            return "Max 5% portfolio"
        elif risk_score >= 30:
            return "Max 7% portfolio"
        else:
            return "Max 10% portfolio"


def analyze_gorengan(df: pd.DataFrame, symbol: str = "") -> Dict:
    """
    Convenience function to analyze a gorengan stock
    
    Args:
        df: OHLCV DataFrame
        symbol: Stock symbol
    
    Returns:
        Complete analysis as dictionary
    """
    analyzer = GorenganAnalyzer(df, symbol)
    analysis = analyzer.analyze()
    unusual = analyzer.detect_unusual_activity()
    entry_rec = analyzer.get_entry_recommendation()
    
    return {
        'symbol': symbol,
        'analysis': {
            'is_gorengan': analysis.is_gorengan,
            'gorengan_score': analysis.gorengan_score,
            'risk_score': analysis.risk_score,
            'risk_level': analysis.risk_level.value,
            'pump_phase': analysis.pump_phase.value if analysis.pump_phase else None,
            'entry_timing': analysis.entry_timing,
            'signals': analysis.signals,
            'warnings': analysis.warnings,
            'metrics': analysis.metrics,
        },
        'unusual_activity': unusual,
        'entry_recommendation': entry_rec,
        'timestamp': datetime.now().isoformat(),
    }
