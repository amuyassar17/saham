"""
Stock Summary Data Fetcher using Yahoo Finance
Provides real-time stock data without login required
"""
import logging
from typing import Dict, Optional
from datetime import datetime
import yfinance as yf

logger = logging.getLogger(__name__)


def get_stock_summary(symbol: str) -> Dict:
    """
    Get stock summary data from Yahoo Finance
    
    Returns:
        Dict with price, volume, change, high/low, and other info
    """
    symbol = symbol.upper().strip()
    # Add .JK suffix for Indonesian stocks if not present
    ticker_symbol = f"{symbol}.JK" if not symbol.endswith('.JK') else symbol
    
    result = {
        'symbol': symbol,
        'ticker': ticker_symbol,
        'timestamp': datetime.now().isoformat(),
        'source': 'Yahoo Finance',
        'available': False,
        'price': None,
        'change': None,
        'change_percent': None,
        'volume': None,
        'avg_volume': None,
        'high': None,
        'low': None,
        'open': None,
        'prev_close': None,
        'market_cap': None,
        'pe_ratio': None,
        'week_52_high': None,
        'week_52_low': None,
        'name': None
    }
    
    try:
        logger.info(f"Fetching stock summary for {ticker_symbol}")
        
        ticker = yf.Ticker(ticker_symbol)
        
        # Get fast info
        info = ticker.fast_info
        
        if info is None:
            result['error'] = f'No data found for {symbol}'
            return result
            
        # Get current price and change
        result['price'] = getattr(info, 'last_price', None)
        result['prev_close'] = getattr(info, 'previous_close', None)
        
        if result['price'] and result['prev_close']:
            result['change'] = result['price'] - result['prev_close']
            result['change_percent'] = (result['change'] / result['prev_close']) * 100
            
        # Get volume
        result['volume'] = getattr(info, 'last_volume', None)
        result['avg_volume'] = getattr(info, 'three_month_average_volume', None)
        
        # Get high/low
        result['high'] = getattr(info, 'day_high', None)
        result['low'] = getattr(info, 'day_low', None)
        result['open'] = getattr(info, 'open', None)
        
        # Get 52-week range
        result['week_52_high'] = getattr(info, 'year_high', None)
        result['week_52_low'] = getattr(info, 'year_low', None)
        
        # Get market cap
        result['market_cap'] = getattr(info, 'market_cap', None)
        
        # Try to get additional info
        try:
            full_info = ticker.info
            result['name'] = full_info.get('longName') or full_info.get('shortName') or symbol
            result['pe_ratio'] = full_info.get('trailingPE')
            result['sector'] = full_info.get('sector')
            result['industry'] = full_info.get('industry')
        except:
            result['name'] = symbol
            
        # Get today's OHLCV for charting
        try:
            hist = ticker.history(period='5d', interval='1h')
            if not hist.empty:
                result['chart_data'] = []
                for idx, row in hist.tail(24).iterrows():  # Last 24 data points
                    result['chart_data'].append({
                        'time': idx.strftime('%H:%M'),
                        'price': round(row['Close'], 2) if row['Close'] else None
                    })
        except:
            pass
            
        result['available'] = True
        logger.info(f"Successfully fetched data for {symbol}")
        
    except Exception as e:
        logger.error(f"Error fetching stock summary for {symbol}: {e}")
        result['error'] = str(e)
        
    return result


def search_stocks(query: str, limit: int = 10) -> list:
    """Search for stocks by name or symbol"""
    # This is a simple implementation - in production you'd use a proper search
    query = query.upper().strip()
    
    # For now, just return the query as a suggestion
    return [{'symbol': query, 'name': query}]
