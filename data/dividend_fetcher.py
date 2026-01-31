"""
Dividend Data Fetcher - Yahoo Finance Integration
Fetch and analyze historical dividend data for Indonesian stocks
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import numpy as np


class DividendFetcher:
    """Fetch and analyze dividend data from Yahoo Finance"""
    
    def __init__(self):
        """Initialize dividend fetcher"""
        pass
    
    def get_dividend_history(self, symbol: str, period: str = '5y') -> Dict[str, Any]:
        """
        Get historical dividend data for a stock
        
        Args:
            symbol: Stock symbol (e.g., 'BBCA')
            period: Time period ('1y', '3y', '5y', '10y', 'max')
        
        Returns:
            Dictionary with dividend history and metrics
        """
        try:
            # Add .JK suffix for Indonesian stocks
            ticker_symbol = f"{symbol}.JK" if not symbol.endswith('.JK') else symbol
            
            # Fetch stock data
            stock = yf.Ticker(ticker_symbol)
            
            # Get dividends
            dividends = stock.dividends
            
            if dividends is None or len(dividends) == 0:
                return {
                    'symbol': symbol,
                    'has_dividends': False,
                    'message': 'Saham ini tidak membagikan dividen atau data tidak tersedia'
                }
            
            # Get stock info for current price
            info = stock.info
            current_price = info.get('currentPrice') or info.get('regularMarketPrice', 0)
            
            # Convert to list of dicts
            dividend_list = []
            for date, amount in dividends.items():
                # Calculate yield at that time (approximate)
                dividend_yield = (amount / current_price * 100) if current_price > 0 else 0
                
                dividend_list.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'amount': float(amount),
                    'yield': round(dividend_yield, 2)
                })
            
            # Sort by date descending
            dividend_list.sort(key=lambda x: x['date'], reverse=True)
            
            # Calculate metrics
            metrics = self._calculate_metrics(dividend_list, current_price)
            
            return {
                'symbol': symbol,
                'has_dividends': True,
                'current_price': current_price,
                'dividends': dividend_list,
                'metrics': metrics,
                'fetched_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'symbol': symbol,
                'has_dividends': False,
                'error': str(e),
                'message': f'Gagal mengambil data dividen: {str(e)}'
            }
    
    def _calculate_metrics(self, dividends: List[Dict], current_price: float) -> Dict[str, Any]:
        """Calculate dividend metrics"""
        
        if not dividends or len(dividends) == 0:
            return {}
        
        # Get amounts
        amounts = [d['amount'] for d in dividends]
        
        # Total dividends
        total_paid = sum(amounts)
        
        # Average dividend
        avg_dividend = np.mean(amounts)
        
        # Latest dividend
        latest_dividend = dividends[0]['amount']
        
        # Calculate yield
        current_yield = (latest_dividend / current_price * 100) if current_price > 0 else 0
        avg_yield = (avg_dividend / current_price * 100) if current_price > 0 else 0
        
        # Calculate growth rate (CAGR)
        growth_rate = self._calculate_growth_rate(dividends)
        
        # Determine consistency
        consistency = self._determine_consistency(dividends)
        
        # Determine payout frequency
        frequency = self._determine_frequency(dividends)
        
        return {
            'total_dividends': round(total_paid, 2),
            'avg_dividend': round(avg_dividend, 2),
            'latest_dividend': round(latest_dividend, 2),
            'current_yield': round(current_yield, 2),
            'avg_yield': round(avg_yield, 2),
            'growth_rate': round(growth_rate, 2),
            'consistency': consistency,
            'payout_frequency': frequency,
            'dividend_count': len(dividends),
            'years_of_data': self._calculate_years(dividends)
        }
    
    def _calculate_growth_rate(self, dividends: List[Dict]) -> float:
        """Calculate dividend growth rate (CAGR)"""
        
        if len(dividends) < 2:
            return 0.0
        
        try:
            # Get oldest and newest dividends
            oldest = dividends[-1]['amount']
            newest = dividends[0]['amount']
            
            # Calculate years between
            oldest_date = datetime.strptime(dividends[-1]['date'], '%Y-%m-%d')
            newest_date = datetime.strptime(dividends[0]['date'], '%Y-%m-%d')
            years = (newest_date - oldest_date).days / 365.25
            
            if years <= 0 or oldest <= 0:
                return 0.0
            
            # CAGR formula: (Ending Value / Beginning Value)^(1/years) - 1
            cagr = (pow(newest / oldest, 1 / years) - 1) * 100
            
            return cagr
            
        except Exception:
            return 0.0
    
    def _determine_consistency(self, dividends: List[Dict]) -> str:
        """Determine dividend payment consistency"""
        
        if len(dividends) < 3:
            return 'LOW'
        
        # Check if dividends are paid regularly
        amounts = [d['amount'] for d in dividends]
        
        # Calculate coefficient of variation
        mean = np.mean(amounts)
        std = np.std(amounts)
        
        if mean == 0:
            return 'LOW'
        
        cv = (std / mean) * 100
        
        # Classify consistency
        if cv < 15:
            return 'HIGH'
        elif cv < 30:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _determine_frequency(self, dividends: List[Dict]) -> str:
        """Determine dividend payout frequency"""
        
        if len(dividends) < 2:
            return 'Unknown'
        
        # Calculate average days between dividends
        dates = [datetime.strptime(d['date'], '%Y-%m-%d') for d in dividends]
        dates.sort()
        
        intervals = []
        for i in range(1, len(dates)):
            days = (dates[i] - dates[i-1]).days
            intervals.append(days)
        
        avg_interval = np.mean(intervals)
        
        # Classify frequency
        if avg_interval < 100:
            return 'Quarterly'
        elif avg_interval < 200:
            return 'Semi-Annual'
        elif avg_interval < 400:
            return 'Annual'
        else:
            return 'Irregular'
    
    def _calculate_years(self, dividends: List[Dict]) -> float:
        """Calculate years of dividend data"""
        
        if len(dividends) < 2:
            return 0.0
        
        try:
            oldest_date = datetime.strptime(dividends[-1]['date'], '%Y-%m-%d')
            newest_date = datetime.strptime(dividends[0]['date'], '%Y-%m-%d')
            years = (newest_date - oldest_date).days / 365.25
            return round(years, 1)
        except Exception:
            return 0.0
    
    def get_dividend_summary(self, symbol: str) -> Dict[str, Any]:
        """
        Get a quick summary of dividend information
        
        Args:
            symbol: Stock symbol
        
        Returns:
            Summary dictionary
        """
        data = self.get_dividend_history(symbol, period='5y')
        
        if not data.get('has_dividends'):
            return data
        
        metrics = data.get('metrics', {})
        
        return {
            'symbol': symbol,
            'has_dividends': True,
            'current_yield': metrics.get('current_yield', 0),
            'growth_rate': metrics.get('growth_rate', 0),
            'consistency': metrics.get('consistency', 'UNKNOWN'),
            'frequency': metrics.get('payout_frequency', 'Unknown'),
            'latest_dividend': metrics.get('latest_dividend', 0),
            'years_of_data': metrics.get('years_of_data', 0)
        }
    
    def compare_dividends(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """
        Compare dividend metrics across multiple stocks
        
        Args:
            symbols: List of stock symbols
        
        Returns:
            List of dividend summaries for comparison
        """
        results = []
        
        for symbol in symbols:
            summary = self.get_dividend_summary(symbol)
            results.append(summary)
        
        # Sort by current yield descending
        results.sort(key=lambda x: x.get('current_yield', 0), reverse=True)
        
        return results


# Global instance
_dividend_fetcher = None

def get_dividend_fetcher() -> DividendFetcher:
    """Get or create global dividend fetcher instance"""
    global _dividend_fetcher
    if _dividend_fetcher is None:
        _dividend_fetcher = DividendFetcher()
    return _dividend_fetcher
