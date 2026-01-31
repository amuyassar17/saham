"""
Technical Analysis Indicators Module
Implements all major technical indicators for stock analysis
"""
import pandas as pd
import numpy as np
from typing import Optional, Dict, Tuple
import ta
from ta.trend import SMAIndicator, EMAIndicator, MACD
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import BollingerBands, AverageTrueRange
from ta.volume import OnBalanceVolumeIndicator, VolumeWeightedAveragePrice

import sys
sys.path.append('..')
from config import INDICATORS


class TechnicalAnalyzer:
    """Calculate technical indicators for stock data"""
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize with OHLCV DataFrame
        
        Args:
            df: DataFrame with columns: open, high, low, close, volume
        """
        self.df = df.copy()
        self._validate_columns()
    
    def _validate_columns(self):
        """Ensure required columns exist"""
        required = ['open', 'high', 'low', 'close', 'volume']
        # Lowercase column names
        self.df.columns = [col.lower() for col in self.df.columns]
        
        for col in required:
            if col not in self.df.columns:
                raise ValueError(f"Missing required column: {col}")
    
    def calculate_all(self) -> pd.DataFrame:
        """Calculate all technical indicators"""
        self.calculate_sma()
        self.calculate_ema()
        self.calculate_rsi()
        self.calculate_macd()
        self.calculate_bollinger_bands()
        self.calculate_stochastic()
        self.calculate_atr()
        self.calculate_volume_indicators()
        return self.df
    
    def calculate_sma(self, periods: list = None) -> pd.DataFrame:
        """Calculate Simple Moving Averages"""
        periods = periods or INDICATORS['sma_periods']
        
        for period in periods:
            indicator = SMAIndicator(close=self.df['close'], window=period)
            self.df[f'sma_{period}'] = indicator.sma_indicator()
        
        return self.df
    
    def calculate_ema(self, periods: list = None) -> pd.DataFrame:
        """Calculate Exponential Moving Averages"""
        periods = periods or INDICATORS['ema_periods']
        
        for period in periods:
            indicator = EMAIndicator(close=self.df['close'], window=period)
            self.df[f'ema_{period}'] = indicator.ema_indicator()
        
        return self.df
    
    def calculate_rsi(self, period: int = None) -> pd.DataFrame:
        """Calculate Relative Strength Index"""
        period = period or INDICATORS['rsi_period']
        
        indicator = RSIIndicator(close=self.df['close'], window=period)
        self.df['rsi'] = indicator.rsi()
        
        return self.df
    
    def calculate_macd(self, fast: int = None, slow: int = None, signal: int = None) -> pd.DataFrame:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        config = INDICATORS['macd']
        fast = fast or config['fast']
        slow = slow or config['slow']
        signal = signal or config['signal']
        
        indicator = MACD(
            close=self.df['close'],
            window_fast=fast,
            window_slow=slow,
            window_sign=signal
        )
        
        self.df['macd'] = indicator.macd()
        self.df['macd_signal'] = indicator.macd_signal()
        self.df['macd_histogram'] = indicator.macd_diff()
        
        return self.df
    
    def calculate_bollinger_bands(self, period: int = None, std: int = None) -> pd.DataFrame:
        """Calculate Bollinger Bands"""
        config = INDICATORS['bollinger']
        period = period or config['period']
        std = std or config['std']
        
        indicator = BollingerBands(
            close=self.df['close'],
            window=period,
            window_dev=std
        )
        
        self.df['bb_upper'] = indicator.bollinger_hband()
        self.df['bb_middle'] = indicator.bollinger_mavg()
        self.df['bb_lower'] = indicator.bollinger_lband()
        self.df['bb_width'] = indicator.bollinger_wband()
        self.df['bb_pct'] = indicator.bollinger_pband()  # %B
        
        return self.df
    
    def calculate_stochastic(self, k: int = None, d: int = None, smooth: int = None) -> pd.DataFrame:
        """Calculate Stochastic Oscillator"""
        config = INDICATORS['stochastic']
        k = k or config['k']
        d = d or config['d']
        smooth = smooth or config['smooth']
        
        indicator = StochasticOscillator(
            high=self.df['high'],
            low=self.df['low'],
            close=self.df['close'],
            window=k,
            smooth_window=smooth
        )
        
        self.df['stoch_k'] = indicator.stoch()
        self.df['stoch_d'] = indicator.stoch_signal()
        
        return self.df
    
    def calculate_atr(self, period: int = None) -> pd.DataFrame:
        """Calculate Average True Range"""
        period = period or INDICATORS['atr_period']
        
        indicator = AverageTrueRange(
            high=self.df['high'],
            low=self.df['low'],
            close=self.df['close'],
            window=period
        )
        
        self.df['atr'] = indicator.average_true_range()
        self.df['atr_pct'] = (self.df['atr'] / self.df['close']) * 100  # ATR as percentage
        
        return self.df
    
    def calculate_volume_indicators(self) -> pd.DataFrame:
        """Calculate volume-based indicators including VWAP"""
        # Volume SMA
        period = INDICATORS['volume_sma']
        self.df['volume_sma'] = self.df['volume'].rolling(window=period).mean()
        self.df['volume_ratio'] = self.df['volume'] / self.df['volume_sma']
        
        # On Balance Volume
        obv = OnBalanceVolumeIndicator(close=self.df['close'], volume=self.df['volume'])
        self.df['obv'] = obv.on_balance_volume()
        
        # VWAP (Volume Weighted Average Price)
        self.calculate_vwap()
        
        return self.df
    
    def calculate_vwap(self) -> pd.DataFrame:
        """
        Calculate VWAP - important for intraday trading
        
        VWAP = Cumulative(Typical Price * Volume) / Cumulative(Volume)
        Typical Price = (High + Low + Close) / 3
        
        Usage:
        - Price > VWAP: Bullish bias (buyers in control)
        - Price < VWAP: Bearish bias (sellers in control)
        - Price crossing VWAP: potential reversal signal
        """
        try:
            vwap_indicator = VolumeWeightedAveragePrice(
                high=self.df['high'],
                low=self.df['low'],
                close=self.df['close'],
                volume=self.df['volume']
            )
            self.df['vwap'] = vwap_indicator.volume_weighted_average_price()
        except Exception:
            # Manual calculation as fallback
            typical_price = (self.df['high'] + self.df['low'] + self.df['close']) / 3
            self.df['vwap'] = (typical_price * self.df['volume']).cumsum() / self.df['volume'].cumsum()
        
        # VWAP deviation (how far price is from VWAP as percentage)
        self.df['vwap_deviation'] = ((self.df['close'] - self.df['vwap']) / self.df['vwap']) * 100
        
        # VWAP bands (1 and 2 standard deviations)
        typical_price = (self.df['high'] + self.df['low'] + self.df['close']) / 3
        vwap_std = typical_price.rolling(window=20).std()
        self.df['vwap_upper_1'] = self.df['vwap'] + vwap_std
        self.df['vwap_lower_1'] = self.df['vwap'] - vwap_std
        self.df['vwap_upper_2'] = self.df['vwap'] + (2 * vwap_std)
        self.df['vwap_lower_2'] = self.df['vwap'] - (2 * vwap_std)
        
        return self.df

    
    def get_latest_signals(self) -> Dict:
        """Get the latest indicator values and signals"""
        if len(self.df) == 0:
            return {}
        
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-2] if len(self.df) > 1 else latest
        
        signals = {
            'price': {
                'close': latest['close'],
                'open': latest['open'],
                'high': latest['high'],
                'low': latest['low'],
                'change_pct': ((latest['close'] - prev['close']) / prev['close']) * 100 if prev['close'] > 0 else 0,
            },
            'trend': {
                'sma_20': latest.get('sma_20'),
                'sma_50': latest.get('sma_50'),
                'sma_200': latest.get('sma_200'),
                'ema_9': latest.get('ema_9'),
                'ema_21': latest.get('ema_21'),
                'above_sma_20': latest['close'] > latest.get('sma_20', 0) if latest.get('sma_20') else None,
                'golden_cross': latest.get('sma_50', 0) > latest.get('sma_200', 0) if latest.get('sma_50') and latest.get('sma_200') else None,
            },
            'momentum': {
                'rsi': latest.get('rsi'),
                'rsi_oversold': latest.get('rsi', 50) < 30 if latest.get('rsi') else None,
                'rsi_overbought': latest.get('rsi', 50) > 70 if latest.get('rsi') else None,
                'stoch_k': latest.get('stoch_k'),
                'stoch_d': latest.get('stoch_d'),
            },
            'macd': {
                'macd': latest.get('macd'),
                'signal': latest.get('macd_signal'),
                'histogram': latest.get('macd_histogram'),
                'bullish_cross': (latest.get('macd', 0) > latest.get('macd_signal', 0)) and 
                                 (prev.get('macd', 0) <= prev.get('macd_signal', 0)) if latest.get('macd') else None,
                'bearish_cross': (latest.get('macd', 0) < latest.get('macd_signal', 0)) and 
                                 (prev.get('macd', 0) >= prev.get('macd_signal', 0)) if latest.get('macd') else None,
            },
            'volatility': {
                'bb_upper': latest.get('bb_upper'),
                'bb_middle': latest.get('bb_middle'),
                'bb_lower': latest.get('bb_lower'),
                'bb_pct': latest.get('bb_pct'),
                'atr': latest.get('atr'),
                'atr_pct': latest.get('atr_pct'),
                'near_upper_band': latest['close'] >= latest.get('bb_upper', float('inf')) * 0.98 if latest.get('bb_upper') else None,
                'near_lower_band': latest['close'] <= latest.get('bb_lower', 0) * 1.02 if latest.get('bb_lower') else None,
            },
            'volume': {
                'volume': latest.get('volume'),
                'volume_sma': latest.get('volume_sma'),
                'volume_ratio': latest.get('volume_ratio'),
                'high_volume': latest.get('volume_ratio', 0) > 1.5 if latest.get('volume_ratio') else None,
            },
        }
        
        return signals
    
    def calculate_support_resistance(self, lookback: int = 20) -> Tuple[float, float]:
        """Calculate support and resistance levels"""
        recent = self.df.tail(lookback)
        
        support = recent['low'].min()
        resistance = recent['high'].max()
        
        return support, resistance
    
    def calculate_entry_tp_sl(
        self, 
        signal_type: str = 'BUY',
        sl_pct: float = 0.03,
        tp_pct: float = 0.05,
        use_atr: bool = True
    ) -> Dict:
        """
        Calculate entry price, take profit, and stop loss
        
        Args:
            signal_type: 'BUY' or 'SELL'
            sl_pct: Stop loss percentage (default 3%)
            tp_pct: Take profit percentage (default 5%)
            use_atr: Use ATR for dynamic SL/TP
        
        Returns:
            Dictionary with entry, TP, and SL prices
        """
        if len(self.df) == 0:
            return {}
        
        latest = self.df.iloc[-1]
        entry_price = latest['close']
        
        if use_atr and 'atr' in self.df.columns and pd.notna(latest.get('atr')):
            atr = latest['atr']
            # Use 1.5x ATR for stop loss, 2x ATR for take profit
            sl_amount = atr * 1.5
            tp_amount = atr * 2.5
        else:
            sl_amount = entry_price * sl_pct
            tp_amount = entry_price * tp_pct
        
        if signal_type.upper() == 'BUY':
            stop_loss = entry_price - sl_amount
            take_profit = entry_price + tp_amount
        else:  # SELL
            stop_loss = entry_price + sl_amount
            take_profit = entry_price - tp_amount
        
        # Round to proper tick size (25 for most IDX stocks < 200, 50 for rest)
        def round_price(price):
            if price < 200:
                return round(price)
            elif price < 500:
                return round(price / 2) * 2
            elif price < 2000:
                return round(price / 5) * 5
            elif price < 5000:
                return round(price / 10) * 10
            else:
                return round(price / 25) * 25
        
        return {
            'entry_price': round_price(entry_price),
            'take_profit': round_price(take_profit),
            'stop_loss': round_price(stop_loss),
            'risk_reward_ratio': round(tp_amount / sl_amount, 2) if sl_amount > 0 else 0,
            'sl_pct': round((sl_amount / entry_price) * 100, 2),
            'tp_pct': round((tp_amount / entry_price) * 100, 2),
        }


def analyze_stock(df: pd.DataFrame) -> Dict:
    """
    Convenience function to analyze a stock
    
    Args:
        df: OHLCV DataFrame
    
    Returns:
        Dictionary with all analysis results
    """
    analyzer = TechnicalAnalyzer(df)
    analyzer.calculate_all()
    
    signals = analyzer.get_latest_signals()
    support, resistance = analyzer.calculate_support_resistance()
    entry_tp_sl = analyzer.calculate_entry_tp_sl()
    
    return {
        'signals': signals,
        'support': support,
        'resistance': resistance,
        'entry_tp_sl': entry_tp_sl,
        'df': analyzer.df,
    }
