"""
Backtest Engine and Signal Performance Tracker
Track and analyze historical trading signal performance
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func

import sys
sys.path.append('..')


def get_db():
    """Get database session"""
    from models import db
    return db


def get_signal_performance_model():
    """Get SignalPerformance model"""
    from models import SignalPerformance
    return SignalPerformance


class BacktestEngine:
    """Run backtests on historical data to calculate strategy performance"""
    
    def __init__(self):
        self.results = []
    
    def run_backtest(
        self,
        strategy: str,
        days: int = 90,
        stocks_data: Dict[str, pd.DataFrame] = None
    ) -> Dict:
        """
        Run backtest for a strategy over historical data
        
        Args:
            strategy: 'day_trading', 'swing', or 'overnight'
            days: Number of days to backtest
            stocks_data: Dictionary of symbol -> DataFrame with OHLCV data
        
        Returns:
            Dictionary with backtest results
        """
        from analysis.signals import SignalGenerator
        
        if not stocks_data:
            return {'error': 'No stock data provided'}
        
        total_trades = 0
        winning_trades = 0
        losing_trades = 0
        total_profit_pct = 0
        max_drawdown = 0
        
        trade_results = []
        
        for symbol, df in stocks_data.items():
            if len(df) < days + 50:  # Need extra data for indicators
                continue
            
            # Simulate trading over the period
            for i in range(50, len(df) - 5):  # Leave room for exit
                try:
                    # Use data up to day i to generate signal
                    hist_data = df.iloc[:i+1].copy()
                    
                    generator = SignalGenerator(hist_data, symbol)
                    signal = generator.generate_signal(strategy)
                    
                    if signal['signal_type'] != 'BUY' or signal['strength'] < 60:
                        continue
                    
                    # Simulate trade
                    entry_price = signal['entry_price']
                    take_profit = signal['take_profit']
                    stop_loss = signal['stop_loss']
                    
                    # Determine holding period based on strategy
                    if strategy == 'day_trading':
                        max_hold = 1
                    elif strategy == 'swing':
                        max_hold = 10
                    else:  # overnight
                        max_hold = 1
                    
                    # Check outcome over holding period
                    result = self._check_trade_outcome(
                        df.iloc[i+1:i+1+max_hold],
                        entry_price,
                        take_profit,
                        stop_loss
                    )
                    
                    if result:
                        total_trades += 1
                        if result['profit_pct'] > 0:
                            winning_trades += 1
                        else:
                            losing_trades += 1
                        total_profit_pct += result['profit_pct']
                        trade_results.append(result)
                        
                except Exception as e:
                    continue
        
        # Calculate metrics
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0
        avg_profit = (total_profit_pct / total_trades) if total_trades > 0 else 0
        
        # Calculate profit factor
        gross_profit = sum(r['profit_pct'] for r in trade_results if r['profit_pct'] > 0)
        gross_loss = abs(sum(r['profit_pct'] for r in trade_results if r['profit_pct'] < 0))
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else 0
        
        return {
            'strategy': strategy,
            'period_days': days,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': round(win_rate, 1),
            'avg_profit_pct': round(avg_profit, 2),
            'total_profit_pct': round(total_profit_pct, 2),
            'profit_factor': round(profit_factor, 2),
            'max_drawdown': round(max_drawdown, 2),
            'timestamp': datetime.now().isoformat(),
        }
    
    def _check_trade_outcome(
        self,
        future_data: pd.DataFrame,
        entry_price: float,
        take_profit: float,
        stop_loss: float
    ) -> Optional[Dict]:
        """Check if trade hit TP, SL, or expired"""
        if len(future_data) == 0:
            return None
        
        for idx, row in future_data.iterrows():
            high = row['high']
            low = row['low']
            close = row['close']
            
            # Check if stop loss hit
            if low <= stop_loss:
                return {
                    'result': 'LOSS',
                    'exit_price': stop_loss,
                    'profit_pct': ((stop_loss - entry_price) / entry_price) * 100,
                }
            
            # Check if take profit hit
            if high >= take_profit:
                return {
                    'result': 'WIN',
                    'exit_price': take_profit,
                    'profit_pct': ((take_profit - entry_price) / entry_price) * 100,
                }
        
        # Expired - use last close
        last_close = future_data.iloc[-1]['close']
        profit_pct = ((last_close - entry_price) / entry_price) * 100
        
        return {
            'result': 'WIN' if profit_pct > 0 else 'LOSS',
            'exit_price': last_close,
            'profit_pct': profit_pct,
        }


class SignalTracker:
    """Track and record signal performance"""
    
    @staticmethod
    def save_signal(
        stock_symbol: str,
        strategy: str,
        signal_type: str,
        entry_price: float,
        take_profit: float,
        stop_loss: float,
        strength: float,
        global_sentiment: float = None,
        market_was_open: bool = True
    ) -> int:
        """
        Save a generated signal to the database
        
        Returns:
            Signal ID
        """
        try:
            db = get_db()
            SignalPerformance = get_signal_performance_model()
            
            signal = SignalPerformance(
                stock_symbol=stock_symbol,
                signal_date=datetime.now(),
                strategy=strategy,
                signal_type=signal_type,
                entry_price=entry_price,
                take_profit=take_profit,
                stop_loss=stop_loss,
                strength=strength,
                result='PENDING',
                global_sentiment=global_sentiment,
                market_was_open=market_was_open,
                created_at=datetime.now(),
            )
            
            db.session.add(signal)
            db.session.commit()
            
            return signal.id
            
        except Exception as e:
            print(f"Error saving signal: {e}")
            return None
    
    @staticmethod
    def update_signal_result(
        signal_id: int,
        exit_price: float,
        result: str,
        profit_pct: float
    ) -> bool:
        """
        Update signal with actual result
        
        Args:
            signal_id: Signal ID
            exit_price: Actual exit price
            result: 'WIN', 'LOSS', or 'EXPIRED'
            profit_pct: Actual profit percentage
        
        Returns:
            True if successful
        """
        try:
            db = get_db()
            SignalPerformance = get_signal_performance_model()
            
            signal = SignalPerformance.query.get(signal_id)
            if signal:
                signal.exit_date = datetime.now()
                signal.exit_price = exit_price
                signal.result = result
                signal.profit_pct = profit_pct
                db.session.commit()
                return True
            return False
            
        except Exception as e:
            print(f"Error updating signal: {e}")
            return False
    
    @staticmethod
    def get_performance_stats(strategy: str = None, days: int = 30) -> Dict:
        """
        Get performance statistics for signals
        
        Args:
            strategy: Optional strategy filter
            days: Number of days to analyze
        
        Returns:
            Dictionary with performance stats
        """
        try:
            db = get_db()
            SignalPerformance = get_signal_performance_model()
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            query = SignalPerformance.query.filter(
                SignalPerformance.signal_date >= cutoff_date,
                SignalPerformance.result.in_(['WIN', 'LOSS'])
            )
            
            if strategy:
                query = query.filter(SignalPerformance.strategy == strategy)
            
            signals = query.all()
            
            if not signals:
                return {
                    'total_signals': 0,
                    'win_rate': 0,
                    'avg_profit': 0,
                    'message': 'Belum ada data performa'
                }
            
            total = len(signals)
            wins = sum(1 for s in signals if s.result == 'WIN')
            losses = total - wins
            
            avg_profit = sum(s.profit_pct or 0 for s in signals) / total
            
            # Calculate by strategy
            strategy_stats = {}
            for strat in ['day_trading', 'swing', 'overnight']:
                strat_signals = [s for s in signals if s.strategy == strat]
                if strat_signals:
                    strat_wins = sum(1 for s in strat_signals if s.result == 'WIN')
                    strategy_stats[strat] = {
                        'total': len(strat_signals),
                        'wins': strat_wins,
                        'losses': len(strat_signals) - strat_wins,
                        'win_rate': round(strat_wins / len(strat_signals) * 100, 1),
                        'avg_profit': round(
                            sum(s.profit_pct or 0 for s in strat_signals) / len(strat_signals), 2
                        ),
                    }
            
            return {
                'total_signals': total,
                'winning_signals': wins,
                'losing_signals': losses,
                'win_rate': round(wins / total * 100, 1),
                'avg_profit_pct': round(avg_profit, 2),
                'period_days': days,
                'by_strategy': strategy_stats,
                'timestamp': datetime.now().isoformat(),
            }
            
        except Exception as e:
            print(f"Error getting performance stats: {e}")
            return {
                'total_signals': 0,
                'win_rate': 0,
                'error': str(e)
            }
    
    @staticmethod
    def get_recent_signals(strategy: str = None, limit: int = 20) -> List[Dict]:
        """Get recent signals with their results"""
        try:
            SignalPerformance = get_signal_performance_model()
            
            query = SignalPerformance.query.order_by(
                SignalPerformance.signal_date.desc()
            )
            
            if strategy:
                query = query.filter(SignalPerformance.strategy == strategy)
            
            signals = query.limit(limit).all()
            
            return [{
                'id': s.id,
                'symbol': s.stock_symbol,
                'strategy': s.strategy,
                'signal_type': s.signal_type,
                'signal_date': s.signal_date.isoformat() if s.signal_date else None,
                'entry_price': s.entry_price,
                'take_profit': s.take_profit,
                'stop_loss': s.stop_loss,
                'strength': s.strength,
                'result': s.result,
                'profit_pct': s.profit_pct,
                'exit_price': s.exit_price,
            } for s in signals]
            
        except Exception as e:
            print(f"Error getting recent signals: {e}")
            return []


def get_strategy_stats(strategy: str = None) -> Dict:
    """Convenience function to get strategy performance stats"""
    return SignalTracker.get_performance_stats(strategy)


def get_win_rate_display(strategy: str) -> Dict:
    """
    Get win rate data formatted for display in UI
    
    Returns dict with:
    - win_rate: float (0-100)
    - total_trades: int
    - display: str (e.g., "75% (30 trades)")
    - color: str (green/yellow/red)
    """
    stats = SignalTracker.get_performance_stats(strategy, days=90)
    
    by_strategy = stats.get('by_strategy', {}).get(strategy, {})
    
    if not by_strategy or by_strategy.get('total', 0) < 5:
        return {
            'win_rate': None,
            'total_trades': by_strategy.get('total', 0),
            'display': 'Data belum cukup',
            'color': 'gray',
            'has_data': False,
        }
    
    win_rate = by_strategy.get('win_rate', 0)
    total = by_strategy.get('total', 0)
    
    if win_rate >= 60:
        color = 'green'
    elif win_rate >= 45:
        color = 'yellow'
    else:
        color = 'red'
    
    return {
        'win_rate': win_rate,
        'total_trades': total,
        'avg_profit': by_strategy.get('avg_profit', 0),
        'display': f"{win_rate}% ({total} trades)",
        'color': color,
        'has_data': True,
    }


# Test function
if __name__ == '__main__':
    print("=== Backtest Engine Test ===\n")
    
    # Test with sample data
    print("1. Get Win Rate Display:")
    for strategy in ['day_trading', 'swing', 'overnight']:
        data = get_win_rate_display(strategy)
        print(f"   {strategy}: {data['display']}")
