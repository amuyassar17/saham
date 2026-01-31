"""
Trading Signal Generator
Generates buy/sell signals based on technical analysis
With market hours filter and global sentiment integration
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from .indicators import TechnicalAnalyzer

import sys
sys.path.append('..')
from config import DAY_TRADING_CONFIG, SWING_TRADING_CONFIG, OVERNIGHT_CONFIG

# Import market hours and global sentiment utilities
try:
    from utils.market_hours import get_market_status, should_generate_signal, is_market_open
    from data.global_markets import calculate_global_sentiment, get_sentiment_adjustment, get_overnight_sentiment
    ENHANCEMENTS_AVAILABLE = True
except ImportError:
    ENHANCEMENTS_AVAILABLE = False


class SignalGenerator:
    """Generate trading signals based on multiple indicators"""
    
    def __init__(self, df: pd.DataFrame, symbol: str = ''):
        """
        Initialize with analyzed DataFrame
        
        Args:
            df: DataFrame with OHLCV and indicator data
            symbol: Stock symbol
        """
        self.df = df.copy()
        self.symbol = symbol
        self.analyzer = TechnicalAnalyzer(df)
        self.analyzer.calculate_all()
        self.df = self.analyzer.df
    
    def generate_signal(self, strategy: str = 'day_trading') -> Dict:
        """
        Generate trading signal for a specific strategy
        
        Args:
            strategy: 'day_trading', 'swing', or 'overnight'
        
        Returns:
            Signal dictionary with recommendation
        """
        if strategy == 'day_trading':
            return self._day_trading_signal()
        elif strategy == 'swing':
            return self._swing_trading_signal()
        elif strategy == 'overnight':
            return self._overnight_signal()
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
    
    def _calculate_signal_strength(self, bullish_signals: List[str], bearish_signals: List[str]) -> Tuple[str, float, List[str]]:
        """
        Calculate overall signal strength
        
        Returns:
            (signal_type, strength, indicators_used)
        """
        bullish_count = len(bullish_signals)
        bearish_count = len(bearish_signals)
        total = bullish_count + bearish_count
        
        if total == 0:
            return 'HOLD', 0, []
        
        if bullish_count > bearish_count:
            signal_type = 'BUY'
            strength = (bullish_count / total) * 100
            indicators = bullish_signals
        elif bearish_count > bullish_count:
            signal_type = 'SELL'
            strength = (bearish_count / total) * 100
            indicators = bearish_signals
        else:
            signal_type = 'HOLD'
            strength = 50
            indicators = bullish_signals + bearish_signals
        
        return signal_type, round(strength, 1), indicators
    
    def _day_trading_signal(self) -> Dict:
        """Generate day trading signal"""
        config = DAY_TRADING_CONFIG
        
        if len(self.df) < 2:
            return self._empty_signal('day_trading')
        
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-2]
        
        bullish_signals = []
        bearish_signals = []
        
        # 1. RSI Analysis
        if pd.notna(latest.get('rsi')):
            rsi = latest['rsi']
            if rsi < 30:
                bullish_signals.append('RSI Oversold (<30)')
            elif rsi < 40:
                bullish_signals.append('RSI Near Oversold (30-40)')
            elif rsi > 70:
                bearish_signals.append('RSI Overbought (>70)')
            elif rsi > 60:
                bearish_signals.append('RSI Near Overbought (60-70)')
        
        # 2. MACD Analysis
        if pd.notna(latest.get('macd')) and pd.notna(latest.get('macd_signal')):
            if latest['macd'] > latest['macd_signal'] and prev['macd'] <= prev['macd_signal']:
                bullish_signals.append('MACD Bullish Crossover')
            elif latest['macd'] < latest['macd_signal'] and prev['macd'] >= prev['macd_signal']:
                bearish_signals.append('MACD Bearish Crossover')
            elif latest['macd_histogram'] > 0 and latest['macd_histogram'] > prev['macd_histogram']:
                bullish_signals.append('MACD Histogram Rising')
            elif latest['macd_histogram'] < 0 and latest['macd_histogram'] < prev['macd_histogram']:
                bearish_signals.append('MACD Histogram Falling')
        
        # 3. Moving Average Analysis
        if pd.notna(latest.get('ema_9')) and pd.notna(latest.get('ema_21')):
            if latest['ema_9'] > latest['ema_21']:
                bullish_signals.append('EMA 9 > EMA 21 (Bullish)')
            else:
                bearish_signals.append('EMA 9 < EMA 21 (Bearish)')
        
        if pd.notna(latest.get('sma_20')):
            if latest['close'] > latest['sma_20']:
                bullish_signals.append('Price Above SMA 20')
            else:
                bearish_signals.append('Price Below SMA 20')
        
        # 4. Bollinger Bands Analysis
        if pd.notna(latest.get('bb_lower')) and pd.notna(latest.get('bb_upper')):
            if latest['close'] <= latest['bb_lower'] * 1.02:
                bullish_signals.append('Near Lower Bollinger Band')
            elif latest['close'] >= latest['bb_upper'] * 0.98:
                bearish_signals.append('Near Upper Bollinger Band')
        
        # 5. Volume Analysis
        if pd.notna(latest.get('volume_ratio')):
            if latest['volume_ratio'] > 1.5:
                if latest['close'] > latest['open']:
                    bullish_signals.append('High Volume Green Candle')
                else:
                    bearish_signals.append('High Volume Red Candle')
        
        # 6. Stochastic Analysis
        if pd.notna(latest.get('stoch_k')) and pd.notna(latest.get('stoch_d')):
            if latest['stoch_k'] < 20 and latest['stoch_k'] > prev['stoch_k']:
                bullish_signals.append('Stochastic Oversold Reversal')
            elif latest['stoch_k'] > 80 and latest['stoch_k'] < prev['stoch_k']:
                bearish_signals.append('Stochastic Overbought Reversal')
        
        # 7. VWAP Analysis (key for intraday trading)
        if pd.notna(latest.get('vwap')):
            vwap = latest['vwap']
            vwap_deviation = latest.get('vwap_deviation', 0)
            
            # Price position relative to VWAP
            if latest['close'] > vwap:
                if vwap_deviation > 2:
                    # Price significantly above VWAP - potential resistance
                    bearish_signals.append(f'Price Extended Above VWAP (+{vwap_deviation:.1f}%)')
                else:
                    bullish_signals.append('Price Above VWAP (Bullish Intraday)')
            else:
                if vwap_deviation < -2:
                    # Price significantly below VWAP - potential support
                    bullish_signals.append(f'Price Pullback to VWAP ({vwap_deviation:.1f}%)')
                else:
                    bearish_signals.append('Price Below VWAP (Bearish Intraday)')
            
            # VWAP bounce detection
            if pd.notna(latest.get('vwap_lower_1')):
                if latest['low'] <= latest['vwap_lower_1'] and latest['close'] > latest['vwap_lower_1']:
                    bullish_signals.append('VWAP Support Bounce')
                elif latest['high'] >= latest['vwap_upper_1'] and latest['close'] < latest['vwap_upper_1']:
                    bearish_signals.append('VWAP Resistance Rejection')
        
        # Calculate overall signal
        signal_type, strength, indicators = self._calculate_signal_strength(bullish_signals, bearish_signals)
        
        # Calculate entry/TP/SL
        entry_tp_sl = self.analyzer.calculate_entry_tp_sl(
            signal_type=signal_type,
            sl_pct=config['stop_loss_pct'],
            tp_pct=config['take_profit_pct'],
            use_atr=True
        )
        
        # Calculate trailing stop levels
        trailing_stop = self._calculate_trailing_stop(
            entry_price=entry_tp_sl.get('entry_price', latest['close']),
            config=config.get('trailing_stop', {})
        )
        
        # Get market status and global sentiment
        market_info = self._get_market_context('day_trading')
        
        # Adjust strength based on global sentiment
        adjusted_strength = strength
        if market_info.get('sentiment_adjustment'):
            adjusted_strength = min(100, max(0, strength + market_info['sentiment_adjustment']))
        
        # Get VWAP data
        vwap_data = {
            'vwap': latest.get('vwap'),
            'vwap_deviation': latest.get('vwap_deviation'),
            'price_vs_vwap': 'above' if latest['close'] > latest.get('vwap', latest['close']) else 'below',
        }
        
        return {
            'symbol': self.symbol,
            'strategy': 'day_trading',
            'signal_type': signal_type,
            'strength': adjusted_strength,
            'original_strength': strength,
            'confidence': min(adjusted_strength + 10, 100) if adjusted_strength > 60 else adjusted_strength,
            'indicators_used': indicators,
            'bullish_signals': bullish_signals,
            'bearish_signals': bearish_signals,
            **entry_tp_sl,
            **trailing_stop,
            'vwap': vwap_data,
            'current_price': latest['close'],
            'volume': latest['volume'],
            'volume_ratio': latest.get('volume_ratio', 1),
            'rsi': latest.get('rsi'),
            'notes': self._generate_notes(signal_type, adjusted_strength, indicators),
            'timestamp': datetime.now(),
            **market_info,
        }
    
    def _swing_trading_signal(self) -> Dict:
        """Generate swing trading signal (3-10 days hold)"""
        config = SWING_TRADING_CONFIG
        
        if len(self.df) < 50:
            return self._empty_signal('swing')
        
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-2]
        
        bullish_signals = []
        bearish_signals = []
        
        # 1. Trend Analysis (SMA 50 vs SMA 200)
        if pd.notna(latest.get('sma_50')) and pd.notna(latest.get('sma_200')):
            if latest['sma_50'] > latest['sma_200']:
                bullish_signals.append('Golden Cross (SMA 50 > SMA 200)')
            else:
                bearish_signals.append('Death Cross (SMA 50 < SMA 200)')
        
        # 2. Price vs Moving Averages
        if pd.notna(latest.get('sma_50')):
            if latest['close'] > latest['sma_50']:
                bullish_signals.append('Price Above SMA 50')
            else:
                bearish_signals.append('Price Below SMA 50')
        
        # 3. RSI Analysis (more conservative for swing)
        if pd.notna(latest.get('rsi')):
            rsi = latest['rsi']
            if 30 < rsi < 50 and latest.get('rsi') > prev.get('rsi', rsi):
                bullish_signals.append('RSI Rising from Oversold Zone')
            elif 50 < rsi < 70 and latest.get('rsi') < prev.get('rsi', rsi):
                bearish_signals.append('RSI Falling from Overbought Zone')
        
        # 4. MACD Trend
        if pd.notna(latest.get('macd_histogram')):
            # Check for histogram trend over last 3 days
            if len(self.df) >= 3:
                hist_trend = self.df['macd_histogram'].tail(3)
                if hist_trend.is_monotonic_increasing:
                    bullish_signals.append('MACD Histogram Trending Up')
                elif hist_trend.is_monotonic_decreasing:
                    bearish_signals.append('MACD Histogram Trending Down')
        
        # 5. Breakout Detection
        if len(self.df) >= 20:
            high_20 = self.df['high'].tail(20).max()
            low_20 = self.df['low'].tail(20).min()
            
            if latest['close'] >= high_20 * 0.98:
                bullish_signals.append('Near 20-Day High (Breakout)')
            elif latest['close'] <= low_20 * 1.02:
                bearish_signals.append('Near 20-Day Low (Breakdown)')
        
        # 6. Volume Confirmation
        if pd.notna(latest.get('volume_ratio')):
            if latest['volume_ratio'] > 1.2 and latest['close'] > latest['open']:
                bullish_signals.append('Above Average Volume (Bullish)')
            elif latest['volume_ratio'] > 1.2 and latest['close'] < latest['open']:
                bearish_signals.append('Above Average Volume (Bearish)')
        
        # Calculate overall signal
        signal_type, strength, indicators = self._calculate_signal_strength(bullish_signals, bearish_signals)
        
        # Calculate entry/TP/SL
        entry_tp_sl = self.analyzer.calculate_entry_tp_sl(
            signal_type=signal_type,
            sl_pct=config['stop_loss_pct'],
            tp_pct=config['take_profit_pct'],
            use_atr=True
        )
        
        # Calculate trailing stop levels for swing
        trailing_stop = self._calculate_trailing_stop(
            entry_price=entry_tp_sl.get('entry_price', latest['close']),
            config=config.get('trailing_stop', {})
        )
        
        # Get market status and global sentiment
        market_info = self._get_market_context('swing')
        
        # Adjust strength based on global sentiment
        adjusted_strength = strength
        if market_info.get('sentiment_adjustment'):
            adjusted_strength = min(100, max(0, strength + market_info['sentiment_adjustment']))
        
        # Get VWAP data
        vwap_data = {
            'vwap': latest.get('vwap'),
            'vwap_deviation': latest.get('vwap_deviation'),
            'price_vs_vwap': 'above' if latest['close'] > latest.get('vwap', latest['close']) else 'below',
        }
        
        return {
            'symbol': self.symbol,
            'strategy': 'swing',
            'signal_type': signal_type,
            'strength': adjusted_strength,
            'original_strength': strength,
            'confidence': min(adjusted_strength + 5, 100) if adjusted_strength > 60 else adjusted_strength,
            'indicators_used': indicators,
            'bullish_signals': bullish_signals,
            'bearish_signals': bearish_signals,
            **entry_tp_sl,
            **trailing_stop,
            'vwap': vwap_data,
            'current_price': latest['close'],
            'volume': latest['volume'],
            'volume_ratio': latest.get('volume_ratio', 1),
            'rsi': latest.get('rsi'),
            'notes': self._generate_notes(signal_type, adjusted_strength, indicators),
            'timestamp': datetime.now(),
            **market_info,
        }
    
    def _overnight_signal(self) -> Dict:
        """Generate overnight trading signal (beli sore, jual pagi)"""
        config = OVERNIGHT_CONFIG
        
        if len(self.df) < 20:
            return self._empty_signal('overnight')
        
        latest = self.df.iloc[-1]
        prev = self.df.iloc[-2]
        
        bullish_signals = []
        bearish_signals = []
        
        # 1. End of day momentum (closing strong)
        if latest['close'] > latest['open']:
            bullish_signals.append('Green Candle (Bullish Close)')
        else:
            bearish_signals.append('Red Candle (Bearish Close)')
        
        # Close position in candle
        candle_range = latest['high'] - latest['low']
        if candle_range > 0:
            close_position = (latest['close'] - latest['low']) / candle_range
            if close_position > 0.7:
                bullish_signals.append('Closing Near High (Strong)')
            elif close_position < 0.3:
                bearish_signals.append('Closing Near Low (Weak)')
        
        # 2. RSI for overnight reversal
        if pd.notna(latest.get('rsi')):
            rsi = latest['rsi']
            if 25 < rsi < 40:
                bullish_signals.append('RSI Oversold Zone - Reversal Candidate')
            elif rsi > 75:
                bearish_signals.append('RSI Overbought - Avoid Entry')
        
        # 3. Volume spike in afternoon
        if pd.notna(latest.get('volume_ratio')):
            if latest['volume_ratio'] > 1.3:
                if latest['close'] > prev['close']:
                    bullish_signals.append('Afternoon Volume Spike (Accumulation)')
                else:
                    bearish_signals.append('Afternoon Volume Spike (Distribution)')
        
        # 4. Support level holding
        if len(self.df) >= 10:
            low_10 = self.df['low'].tail(10).min()
            if latest['low'] > low_10 * 0.98:
                bullish_signals.append('Holding Above 10-Day Support')
        
        # 5. Bollinger Band position
        if pd.notna(latest.get('bb_pct')):
            bb_pct = latest['bb_pct']
            if bb_pct < 0.2:
                bullish_signals.append('Near Lower Bollinger (Oversold)')
            elif bb_pct > 0.8:
                bearish_signals.append('Near Upper Bollinger (Overbought)')
        
        # 6. Intraday recovery (if low was earlier but recovered)
        if latest['close'] > (latest['low'] + latest['high']) / 2:
            bullish_signals.append('Intraday Recovery Pattern')
        
        # For overnight, we prefer BUY signals only
        signal_type, strength, indicators = self._calculate_signal_strength(bullish_signals, bearish_signals)
        
        # Calculate entry/TP/SL
        entry_tp_sl = self.analyzer.calculate_entry_tp_sl(
            signal_type='BUY' if signal_type == 'BUY' else 'HOLD',
            sl_pct=config['stop_loss_pct'],
            tp_pct=config['take_profit_pct'],
            use_atr=True
        )
        
        # Calculate trailing stop levels for overnight
        trailing_stop = self._calculate_trailing_stop(
            entry_price=entry_tp_sl.get('entry_price', latest['close']),
            config=config.get('trailing_stop', {})
        )
        
        # Get market status and global sentiment (especially US markets for overnight)
        market_info = self._get_market_context('overnight')
        
        # Adjust strength based on global sentiment and overnight outlook
        adjusted_strength = strength if signal_type == 'BUY' else 0
        if market_info.get('sentiment_adjustment') and signal_type == 'BUY':
            adjusted_strength = min(100, max(0, strength + market_info['sentiment_adjustment']))
        
        # Get VWAP data
        vwap_data = {
            'vwap': latest.get('vwap'),
            'vwap_deviation': latest.get('vwap_deviation'),
            'price_vs_vwap': 'above' if latest['close'] > latest.get('vwap', latest['close']) else 'below',
        }
        
        return {
            'symbol': self.symbol,
            'strategy': 'overnight',
            'signal_type': signal_type if signal_type == 'BUY' else 'HOLD',
            'strength': adjusted_strength,
            'original_strength': strength if signal_type == 'BUY' else 0,
            'confidence': min(adjusted_strength + 5, 100) if signal_type == 'BUY' and adjusted_strength > 60 else adjusted_strength,
            'indicators_used': indicators,
            'bullish_signals': bullish_signals,
            'bearish_signals': bearish_signals,
            **entry_tp_sl,
            **trailing_stop,
            'vwap': vwap_data,
            'current_price': latest['close'],
            'volume': latest['volume'],
            'volume_ratio': latest.get('volume_ratio', 1),
            'rsi': latest.get('rsi'),
            'notes': self._generate_notes(signal_type, adjusted_strength, indicators),
            'timestamp': datetime.now(),
            **market_info,
        }
    
    def _empty_signal(self, strategy: str) -> Dict:
        """Return empty signal when data is insufficient"""
        return {
            'symbol': self.symbol,
            'strategy': strategy,
            'signal_type': 'HOLD',
            'strength': 0,
            'confidence': 0,
            'indicators_used': [],
            'bullish_signals': [],
            'bearish_signals': [],
            'entry_price': 0,
            'take_profit': 0,
            'stop_loss': 0,
            'risk_reward_ratio': 0,
            'notes': 'Insufficient data for analysis',
            'timestamp': datetime.now(),
        }
    
    def _generate_notes(self, signal_type: str, strength: float, indicators: List[str]) -> str:
        """Generate human-readable notes for the signal"""
        if signal_type == 'HOLD':
            return "Tidak ada sinyal yang jelas. Tunggu konfirmasi lebih lanjut."
        
        strength_desc = "kuat" if strength >= 70 else "sedang" if strength >= 50 else "lemah"
        
        if signal_type == 'BUY':
            note = f"Sinyal BELI {strength_desc} ({strength}%). "
        else:
            note = f"Sinyal JUAL {strength_desc} ({strength}%). "
        
        if indicators:
            note += f"Indikator: {', '.join(indicators[:3])}."
        
        return note
    
    def _calculate_trailing_stop(self, entry_price: float, config: Dict) -> Dict:
        """
        Calculate trailing stop levels
        
        Trailing stop moves up as price increases, but never moves down.
        This helps protect profits while giving the trade room to run.
        
        Args:
            entry_price: Entry price of the trade
            config: Trailing stop configuration dict
        
        Returns:
            Dictionary with trailing stop data
        """
        if not config or not config.get('enabled', False):
            return {
                'trailing_stop_enabled': False,
            }
        
        activation_pct = config.get('activation_pct', 0.02)  # Default 2%
        trail_pct = config.get('trail_pct', 0.015)  # Default 1.5%
        
        # Calculate activation price (when trailing stop becomes active)
        activation_price = entry_price * (1 + activation_pct)
        
        # Initial trailing stop (once activated)
        initial_trail_stop = activation_price * (1 - trail_pct)
        
        # Example trailing stop levels at different profit levels
        trailing_levels = []
        for profit_pct in [0.03, 0.05, 0.08, 0.10, 0.15]:
            if profit_pct >= activation_pct:
                price_at_level = entry_price * (1 + profit_pct)
                trail_stop_at_level = price_at_level * (1 - trail_pct)
                locked_profit_pct = ((trail_stop_at_level - entry_price) / entry_price) * 100
                trailing_levels.append({
                    'profit_pct': profit_pct * 100,
                    'price': round(price_at_level, 0),
                    'trail_stop': round(trail_stop_at_level, 0),
                    'locked_profit_pct': round(locked_profit_pct, 1),
                })
        
        return {
            'trailing_stop_enabled': True,
            'trailing_activation_pct': activation_pct * 100,
            'trailing_trail_pct': trail_pct * 100,
            'trailing_activation_price': round(activation_price, 0),
            'trailing_initial_stop': round(initial_trail_stop, 0),
            'trailing_levels': trailing_levels,
            'trailing_note': f"Trailing stop aktif setelah profit {activation_pct*100}%. Trail: {trail_pct*100}%",
        }
    
    def _get_market_context(self, strategy: str) -> Dict:
        """
        Get market context including market status and global sentiment
        
        Args:
            strategy: Trading strategy
        
        Returns:
            Dictionary with market context data
        """
        context = {
            'market_status': None,
            'is_market_open': None,
            'global_sentiment': None,
            'sentiment_label': None,
            'sentiment_adjustment': 0,
            'risk_level': 'normal',
        }
        
        if not ENHANCEMENTS_AVAILABLE:
            return context
        
        try:
            # Get market status
            market_status = get_market_status()
            context['market_status'] = market_status.get('status_id')
            context['is_market_open'] = market_status.get('is_market_open')
            context['market_message'] = market_status.get('message')
            
            # Get global sentiment
            sentiment = calculate_global_sentiment()
            context['global_sentiment'] = sentiment.get('score')
            context['sentiment_label'] = sentiment.get('label')
            context['sentiment_color'] = sentiment.get('color')
            
            # Get sentiment adjustment for this strategy
            adjustment = get_sentiment_adjustment(strategy)
            context['sentiment_adjustment'] = adjustment.get('strength_adjustment', 0)
            context['risk_level'] = adjustment.get('risk_level', 'normal')
            context['risk_message'] = adjustment.get('risk_message')
            
            # Special handling for overnight strategy
            if strategy == 'overnight':
                overnight = get_overnight_sentiment()
                context['overnight_outlook'] = overnight.get('outlook')
                context['overnight_message'] = overnight.get('message')
                context['overnight_boost'] = overnight.get('signal_boost', 0)
                # Add overnight boost to sentiment adjustment
                context['sentiment_adjustment'] += overnight.get('signal_boost', 0)
            
        except Exception as e:
            print(f"Error getting market context: {e}")
        
        return context


def scan_stocks(
    stocks_data: Dict[str, pd.DataFrame],
    strategy: str = 'day_trading',
    min_strength: float = 60,
    max_results: int = 10
) -> List[Dict]:
    """
    Scan multiple stocks and return top signals
    
    Args:
        stocks_data: Dictionary of symbol -> DataFrame
        strategy: Trading strategy
        min_strength: Minimum signal strength
        max_results: Maximum number of results
    
    Returns:
        List of signals sorted by strength
    """
    signals = []
    
    for symbol, df in stocks_data.items():
        try:
            generator = SignalGenerator(df, symbol)
            signal = generator.generate_signal(strategy)
            
            if signal['signal_type'] == 'BUY' and signal['strength'] >= min_strength:
                signals.append(signal)
        except Exception as e:
            print(f"Error analyzing {symbol}: {e}")
            continue
    
    # Sort by strength descending
    signals.sort(key=lambda x: x['strength'], reverse=True)
    
    return signals[:max_results]
