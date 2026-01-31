"""
Stock Screener Module
Screens stocks based on various criteria and trading strategies
"""
import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from .indicators import TechnicalAnalyzer
from .signals import SignalGenerator

import sys
sys.path.append('..')
from config import DAY_TRADING_CONFIG, SWING_TRADING_CONFIG, OVERNIGHT_CONFIG


class StockScreener:
    """Screen stocks based on technical and fundamental criteria"""
    
    def __init__(self):
        self.results = []
    
    def screen_for_day_trading(
        self, 
        stocks_data: Dict[str, pd.DataFrame],
        max_results: int = 3
    ) -> List[Dict]:
        """
        Screen stocks for day trading opportunities
        
        Criteria:
        - High volume (>1M or above average)
        - Volatile enough (ATR > 1.5%)
        - RSI not extreme
        - Clear trend on short timeframe
        """
        config = DAY_TRADING_CONFIG
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 20:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                
                # Filter criteria
                volume_ok = latest.get('volume', 0) >= config['min_volume']
                price_ok = config['min_price'] <= latest['close'] <= config['max_price']
                
                # Volatility check (ATR should be tradeable)
                atr_pct = latest.get('atr_pct', 0)
                volatility_ok = 1.5 <= atr_pct <= 5.0  # 1.5% - 5% daily range
                
                # Volume confirmation
                volume_ratio = latest.get('volume_ratio', 0)
                volume_spike = volume_ratio >= 1.2
                
                if volume_ok and price_ok and volatility_ok:
                    # Generate signal
                    generator = SignalGenerator(df, symbol)
                    signal = generator.generate_signal('day_trading')
                    
                    if signal['signal_type'] == 'BUY' and signal['strength'] >= 50:
                        signal['volume_spike'] = volume_spike
                        signal['atr_pct'] = atr_pct
                        candidates.append(signal)
                        
            except Exception as e:
                print(f"Error screening {symbol}: {e}")
                continue
        
        # Sort by strength and return top 3
        candidates.sort(key=lambda x: (x['strength'], x.get('volume_ratio', 0)), reverse=True)
        return candidates[:max_results]
    
    def screen_for_swing_trading(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        max_results: int = 5
    ) -> List[Dict]:
        """
        Screen stocks for swing trading (3-10 days)
        
        Criteria:
        - Uptrend on daily chart
        - Pullback to support (SMA 20 or 50)
        - RSI in buy zone (30-50 and rising)
        - MACD histogram positive or turning
        """
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 50:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                
                # Trend check - price above SMA 50
                if pd.isna(latest.get('sma_50')):
                    continue
                
                uptrend = latest['close'] > latest['sma_50']
                
                # Pullback check - price near SMA 20 (within 2%)
                if pd.isna(latest.get('sma_20')):
                    continue
                
                pullback_zone = abs(latest['close'] - latest['sma_20']) / latest['sma_20'] < 0.03
                
                # RSI in buying zone
                rsi_ok = 30 <= latest.get('rsi', 50) <= 55
                
                if uptrend and (pullback_zone or rsi_ok):
                    generator = SignalGenerator(df, symbol)
                    signal = generator.generate_signal('swing')
                    
                    if signal['signal_type'] == 'BUY' and signal['strength'] >= 55:
                        signal['in_uptrend'] = uptrend
                        signal['at_support'] = pullback_zone
                        candidates.append(signal)
                        
            except Exception as e:
                print(f"Error screening {symbol}: {e}")
                continue
        
        candidates.sort(key=lambda x: x['strength'], reverse=True)
        return candidates[:max_results]
    
    def screen_for_overnight(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        max_results: int = 3
    ) -> List[Dict]:
        """
        Screen stocks for overnight trading (buy sore, sell pagi)
        
        Criteria:
        - Green candle or strong recovery
        - RSI oversold recovering
        - Volume spike in afternoon
        - Support holding
        """
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 20:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                
                # Green candle
                green_candle = latest['close'] > latest['open']
                
                # Strong close (in upper half of candle range)
                candle_range = latest['high'] - latest['low']
                if candle_range > 0:
                    close_position = (latest['close'] - latest['low']) / candle_range
                    strong_close = close_position > 0.5
                else:
                    strong_close = False
                
                # RSI check
                rsi = latest.get('rsi', 50)
                rsi_ok = 25 <= rsi <= 45
                
                # Volume confirmation
                volume_ratio = latest.get('volume_ratio', 0)
                volume_ok = volume_ratio >= 1.0
                
                if (green_candle or strong_close) and (rsi_ok or volume_ok):
                    generator = SignalGenerator(df, symbol)
                    signal = generator.generate_signal('overnight')
                    
                    if signal['signal_type'] == 'BUY' and signal['strength'] >= 55:
                        signal['green_candle'] = green_candle
                        signal['strong_close'] = strong_close
                        candidates.append(signal)
                        
            except Exception as e:
                print(f"Error screening {symbol}: {e}")
                continue
        
        candidates.sort(key=lambda x: x['strength'], reverse=True)
        return candidates[:max_results]
    
    def screen_for_aggressive_overnight(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        max_results: int = 10
    ) -> List[Dict]:
        """
        Screen stocks for AGGRESSIVE overnight trading - includes top gainers
        
        Criteria:
        - Strong momentum today (>5% gain)
        - High volume confirmation
        - RSI momentum (not extreme >85)
        - Strong close at high
        
        WARNING: Higher risk, includes momentum stocks
        """
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 20:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                prev = analyzer.df.iloc[-2]
                
                # Calculate daily change
                if prev['close'] > 0:
                    daily_change = ((latest['close'] - prev['close']) / prev['close']) * 100
                else:
                    daily_change = 0
                
                # Strong green candle
                green_candle = latest['close'] > latest['open']
                
                # Close position in candle
                candle_range = latest['high'] - latest['low']
                if candle_range > 0:
                    close_position = (latest['close'] - latest['low']) / candle_range
                    strong_close = close_position > 0.7
                else:
                    strong_close = False
                
                # RSI - allow higher RSI for momentum
                rsi = latest.get('rsi', 50)
                rsi_ok = rsi <= 85
                
                # Volume confirmation
                volume_ratio = latest.get('volume_ratio', 0)
                volume_ok = volume_ratio >= 1.5
                
                # 5-day momentum
                if len(df) >= 5:
                    price_5d_ago = df.iloc[-5]['close']
                    momentum_5d = ((latest['close'] - price_5d_ago) / price_5d_ago) * 100 if price_5d_ago > 0 else 0
                else:
                    momentum_5d = 0
                
                # Entry conditions
                is_top_gainer = daily_change >= 5 and volume_ok
                is_momentum = momentum_5d >= 10 and daily_change > 0 and volume_ok
                
                if (is_top_gainer or is_momentum) and green_candle and rsi_ok:
                    entry = latest['close']
                    atr_pct = latest.get('atr_pct', 3.0)
                    stop_loss = entry * (1 - max(0.03, atr_pct/100 * 0.5))
                    take_profit = entry * 1.05
                    
                    score = 50
                    signals = []
                    
                    if daily_change >= 15:
                        score += 25
                        signals.append(f'🔥 Super Gainer +{daily_change:.1f}%')
                    elif daily_change >= 10:
                        score += 20
                        signals.append(f'🚀 Strong Gainer +{daily_change:.1f}%')
                    elif daily_change >= 5:
                        score += 15
                        signals.append(f'📈 Gainer +{daily_change:.1f}%')
                    
                    if volume_ratio >= 3:
                        score += 15
                        signals.append(f'Mega Vol {volume_ratio:.1f}x')
                    elif volume_ratio >= 2:
                        score += 10
                        signals.append(f'High Vol {volume_ratio:.1f}x')
                    
                    if momentum_5d >= 20:
                        score += 15
                        signals.append(f'5D +{momentum_5d:.1f}%')
                    
                    if strong_close:
                        score += 10
                        signals.append('Strong Close')
                    
                    generator = SignalGenerator(df, symbol)
                    signal = generator.generate_signal('overnight')
                    
                    candidates.append({
                        **signal,
                        'mode': 'aggressive',
                        'score': score,
                        'daily_change': round(daily_change, 2),
                        'momentum_5d': round(momentum_5d, 2),
                        'volume_ratio': round(volume_ratio, 2),
                        'strong_close': strong_close,
                        'is_top_gainer': is_top_gainer,
                        'signals': signals,
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'risk_note': '⚡ Aggressive - Higher risk',
                    })
                    
            except Exception as e:
                continue
        
        candidates.sort(key=lambda x: x['daily_change'], reverse=True)
        return candidates[:max_results]
    
    def screen_breakout(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        days: int = 20,
        max_results: int = 10
    ) -> List[Dict]:
        """Find stocks breaking out of consolidation"""
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < days:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                historical = analyzer.df.tail(days)
                
                # Previous resistance
                prev_high = historical['high'][:-1].max()
                
                # Breakout confirmation
                is_breakout = latest['close'] > prev_high
                
                # Volume confirmation
                volume_ratio = latest.get('volume_ratio', 0)
                volume_confirmed = volume_ratio >= 1.5
                
                if is_breakout and volume_confirmed:
                    entry = latest['close']
                    stop_loss = prev_high * 0.98  # Just below breakout level
                    take_profit = entry + (entry - stop_loss) * 2  # 2:1 RR
                    
                    candidates.append({
                        'symbol': symbol,
                        'strategy': 'breakout',
                        'signal_type': 'BUY',
                        'strength': 80 if volume_ratio > 2 else 70,
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'breakout_level': prev_high,
                        'volume_ratio': volume_ratio,
                        'notes': f"Breakout dari resistance {days} hari dengan volume {volume_ratio:.1f}x rata-rata",
                        'timestamp': datetime.now(),
                    })
                    
            except Exception as e:
                print(f"Error screening {symbol}: {e}")
                continue
        
        candidates.sort(key=lambda x: x['strength'], reverse=True)
        return candidates[:max_results]
    
    def screen_oversold_bounce(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        max_results: int = 10
    ) -> List[Dict]:
        """Find oversold stocks showing signs of reversal"""
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 20:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                prev = analyzer.df.iloc[-2]
                
                # RSI oversold and turning
                rsi = latest.get('rsi', 50)
                prev_rsi = prev.get('rsi', 50)
                rsi_reversal = rsi < 35 and rsi > prev_rsi
                
                # Near Bollinger lower band
                bb_pct = latest.get('bb_pct', 0.5)
                near_lower_bb = bb_pct < 0.2
                
                # Green candle after red candles
                green_candle = latest['close'] > latest['open']
                prev_red = prev['close'] < prev['open']
                
                if (rsi_reversal or near_lower_bb) and green_candle:
                    generator = SignalGenerator(df, symbol)
                    signal = generator.generate_signal('day_trading')
                    
                    signal['strategy'] = 'oversold_bounce'
                    signal['rsi_reversal'] = rsi_reversal
                    signal['near_lower_bb'] = near_lower_bb
                    
                    if signal['strength'] >= 50:
                        candidates.append(signal)
                    
            except Exception as e:
                print(f"Error screening {symbol}: {e}")
                continue
        
        candidates.sort(key=lambda x: x['strength'], reverse=True)
        return candidates[:max_results]
    
    def get_top_gainers_losers(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        top_n: int = 10
    ) -> Dict[str, List[Dict]]:
        """Get top gainers and losers"""
        changes = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 2:
                    continue
                
                latest = df.iloc[-1]
                prev = df.iloc[-2]
                
                change_pct = ((latest['close'] - prev['close']) / prev['close']) * 100
                
                changes.append({
                    'symbol': symbol,
                    'close': latest['close'],
                    'change_pct': round(change_pct, 2),
                    'volume': latest['volume'],
                })
                
            except Exception as e:
                continue
        
        sorted_data = sorted(changes, key=lambda x: x['change_pct'], reverse=True)
        
        return {
            'gainers': sorted_data[:top_n],
            'losers': sorted_data[-top_n:][::-1],
        }
    
    def get_high_volume_stocks(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        min_ratio: float = 2.0,
        max_results: int = 10
    ) -> List[Dict]:
        """Find stocks with unusual volume"""
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 20:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_volume_indicators()
                
                latest = analyzer.df.iloc[-1]
                
                volume_ratio = latest.get('volume_ratio', 0)
                
                if volume_ratio >= min_ratio:
                    change_pct = ((latest['close'] - latest['open']) / latest['open']) * 100
                    
                    candidates.append({
                        'symbol': symbol,
                        'close': latest['close'],
                        'volume': latest['volume'],
                        'volume_ratio': round(volume_ratio, 2),
                        'change_pct': round(change_pct, 2),
                        'direction': 'UP' if change_pct > 0 else 'DOWN',
                    })
                    
            except Exception as e:
                continue
        
        candidates.sort(key=lambda x: x['volume_ratio'], reverse=True)
        return candidates[:max_results]
    
    def screen_for_gorengan(
        self,
        stocks_data: Dict[str, pd.DataFrame],
        max_results: int = 10
    ) -> List[Dict]:
        """
        Screen for 'gorengan' stocks - high volatility penny stocks with potential big moves
        
        Criteria:
        - Low price (< Rp500) - penny stocks
        - Very high volatility (ATR > 5%)
        - Massive volume spike (> 3x average)
        - Recent big price movement
        - Near resistance breakout or reversing from bottom
        
        WARNING: High risk, high reward stocks
        """
        candidates = []
        
        for symbol, df in stocks_data.items():
            try:
                if len(df) < 20:
                    continue
                
                analyzer = TechnicalAnalyzer(df)
                analyzer.calculate_all()
                
                latest = analyzer.df.iloc[-1]
                prev = analyzer.df.iloc[-2]
                
                # === GORENGAN CRITERIA ===
                
                # 1. Low price (penny stock) - Rp50 to Rp500
                price = latest['close']
                is_penny = 50 <= price <= 500
                
                # 2. Also consider mid-range gorengan (Rp500-2000)
                is_mid_gorengan = 500 < price <= 2000
                
                # 3. Very high volatility (ATR > 5%)
                atr_pct = latest.get('atr_pct', 0)
                high_volatility = atr_pct >= 5.0
                extreme_volatility = atr_pct >= 8.0
                
                # 4. Massive volume spike (> 3x average for gorengan)
                volume_ratio = latest.get('volume_ratio', 0)
                volume_spike = volume_ratio >= 3.0
                mega_volume = volume_ratio >= 5.0
                
                # 5. Recent price movement (today's change)
                if prev['close'] > 0:
                    daily_change = ((price - prev['close']) / prev['close']) * 100
                else:
                    daily_change = 0
                
                big_move = abs(daily_change) >= 5.0  # Moving at least 5%
                
                # 6. 5-day momentum
                if len(df) >= 5:
                    price_5d_ago = df.iloc[-5]['close']
                    momentum_5d = ((price - price_5d_ago) / price_5d_ago) * 100 if price_5d_ago > 0 else 0
                else:
                    momentum_5d = 0
                
                # 7. RSI conditions (oversold bouncing or momentum)
                rsi = latest.get('rsi', 50)
                rsi_oversold_bounce = 25 <= rsi <= 45 and rsi > prev.get('rsi', rsi)
                rsi_momentum = 55 <= rsi <= 75
                
                # 8. Breaking out of recent high
                if len(df) >= 10:
                    high_10d = df['high'].tail(10).max()
                    breakout = price >= high_10d * 0.98
                else:
                    breakout = False
                
                # === SCORING ===
                score = 0
                signals = []
                
                # Price tier scoring
                if is_penny:
                    score += 20
                    signals.append('Saham Penny (< Rp500)')
                elif is_mid_gorengan:
                    score += 10
                    signals.append('Mid-range Gorengan (Rp500-2000)')
                else:
                    continue  # Skip if not in gorengan price range
                
                # Volatility scoring
                if extreme_volatility:
                    score += 25
                    signals.append(f'Extreme Volatility ({atr_pct:.1f}%)')
                elif high_volatility:
                    score += 15
                    signals.append(f'High Volatility ({atr_pct:.1f}%)')
                else:
                    continue  # Skip low volatility stocks
                
                # Volume scoring
                if mega_volume:
                    score += 30
                    signals.append(f'Mega Volume ({volume_ratio:.1f}x)')
                elif volume_spike:
                    score += 20
                    signals.append(f'Volume Spike ({volume_ratio:.1f}x)')
                else:
                    continue  # Skip if no volume spike
                
                # Price movement scoring
                if big_move and daily_change > 0:
                    score += 15
                    signals.append(f'Naik {daily_change:.1f}% hari ini')
                elif big_move and daily_change < 0:
                    score += 5
                    signals.append(f'Turun {abs(daily_change):.1f}% - potensi reversal')
                
                # Momentum scoring
                if momentum_5d >= 20:
                    score += 15
                    signals.append(f'Momentum 5 hari: +{momentum_5d:.1f}%')
                elif momentum_5d >= 10:
                    score += 10
                    signals.append(f'Momentum 5 hari: +{momentum_5d:.1f}%')
                
                # RSI scoring
                if rsi_oversold_bounce:
                    score += 10
                    signals.append('RSI Oversold Bounce')
                elif rsi_momentum:
                    score += 5
                    signals.append('RSI Momentum')
                
                # Breakout scoring
                if breakout:
                    score += 15
                    signals.append('Breakout 10D High')
                
                # Only include if score is high enough
                if score >= 50:
                    # Calculate TP/SL for gorengan (higher risk tolerance)
                    entry = price
                    stop_loss = entry * 0.93  # 7% stop loss
                    take_profit_1 = entry * 1.10  # 10% TP
                    take_profit_2 = entry * 1.20  # 20% TP (aggressive)
                    
                    candidates.append({
                        'symbol': symbol,
                        'strategy': 'gorengan',
                        'signal_type': 'BUY',
                        'score': score,
                        'strength': min(score, 100),
                        'price': price,
                        'entry_price': entry,
                        'stop_loss': stop_loss,
                        'take_profit_1': take_profit_1,
                        'take_profit_2': take_profit_2,
                        'atr_pct': round(atr_pct, 2),
                        'volume_ratio': round(volume_ratio, 2),
                        'daily_change': round(daily_change, 2),
                        'momentum_5d': round(momentum_5d, 2),
                        'rsi': round(rsi, 1) if rsi else None,
                        'signals': signals,
                        'risk_level': 'EXTREME' if extreme_volatility and mega_volume else 'HIGH',
                        'notes': f"⚠️ Saham gorengan - Risiko tinggi! {', '.join(signals[:3])}",
                        'timestamp': datetime.now(),
                    })
                    
            except Exception as e:
                print(f"Error screening gorengan {symbol}: {e}")
                continue
        
        # Sort by score descending
        candidates.sort(key=lambda x: x['score'], reverse=True)
        return candidates[:max_results]


# Convenience functions
def get_day_trading_picks(stocks_data: Dict[str, pd.DataFrame]) -> List[Dict]:
    """Get top 3 day trading recommendations"""
    screener = StockScreener()
    return screener.screen_for_day_trading(stocks_data, max_results=3)


def get_swing_trading_picks(stocks_data: Dict[str, pd.DataFrame]) -> List[Dict]:
    """Get top 5 swing trading recommendations"""
    screener = StockScreener()
    return screener.screen_for_swing_trading(stocks_data, max_results=5)


def get_overnight_picks(stocks_data: Dict[str, pd.DataFrame]) -> List[Dict]:
    """Get top 3 overnight trading recommendations"""
    screener = StockScreener()
    return screener.screen_for_overnight(stocks_data, max_results=3)


def get_gorengan_picks(stocks_data: Dict[str, pd.DataFrame]) -> List[Dict]:
    """Get top 10 gorengan (penny stock) recommendations - HIGH RISK"""
    screener = StockScreener()
    return screener.screen_for_gorengan(stocks_data, max_results=10)
