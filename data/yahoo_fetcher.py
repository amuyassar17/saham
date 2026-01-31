"""
Yahoo Finance Data Fetcher for Indonesian Stocks
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class YahooFetcher:
    """Fetch stock data from Yahoo Finance for Indonesian stocks"""
    
    SUFFIX = '.JK'  # Jakarta Stock Exchange suffix
    
    def __init__(self):
        self.cache = {}
    
    def get_symbol(self, ticker: str) -> str:
        """Add .JK suffix if not present"""
        ticker = ticker.upper().strip()
        if not ticker.endswith(self.SUFFIX):
            return f"{ticker}{self.SUFFIX}"
        return ticker
    
    def fetch_stock_info(self, ticker: str) -> Optional[Dict]:
        """Fetch stock information (name, sector, etc.)"""
        try:
            symbol = self.get_symbol(ticker)
            stock = yf.Ticker(symbol)
            info = stock.info
            
            return {
                'symbol': ticker.replace(self.SUFFIX, ''),
                'name': info.get('longName', info.get('shortName', ticker)),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'market_cap': info.get('marketCap'),
                'shares_outstanding': info.get('sharesOutstanding'),
                'currency': info.get('currency', 'IDR'),
            }
        except Exception as e:
            logger.error(f"Error fetching info for {ticker}: {e}")
            return None
    
    def fetch_historical(
        self, 
        ticker: str, 
        period: str = "1y",
        start: str = None,
        end: str = None,
        interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical OHLCV data
        
        Args:
            ticker: Stock symbol (e.g., 'BBCA' or 'BBCA.JK')
            period: Valid periods: 1d,5d,1mo,3mo,6mo,1y,2y,5y,10y,ytd,max
            start: Start date string (YYYY-MM-DD)
            end: End date string (YYYY-MM-DD)
            interval: Valid intervals: 1m,2m,5m,15m,30m,60m,90m,1h,1d,5d,1wk,1mo,3mo
        
        Returns:
            DataFrame with OHLCV data
        """
        try:
            symbol = self.get_symbol(ticker)
            stock = yf.Ticker(symbol)
            
            if start and end:
                df = stock.history(start=start, end=end, interval=interval)
            else:
                df = stock.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning(f"No data found for {ticker}")
                return None
            
            # Clean column names
            df.columns = [col.lower() for col in df.columns]
            
            # Remove timezone from index
            if df.index.tzinfo is not None:
                df.index = df.index.tz_localize(None)
            
            # Add symbol column
            df['symbol'] = ticker.replace(self.SUFFIX, '').upper()
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching historical data for {ticker}: {e}")
            return None
    
    def fetch_multiple(
        self, 
        tickers: List[str], 
        period: str = "1y",
        interval: str = "1d"
    ) -> Dict[str, pd.DataFrame]:
        """Fetch historical data for multiple stocks"""
        results = {}
        
        for ticker in tickers:
            df = self.fetch_historical(ticker, period=period, interval=interval)
            if df is not None:
                results[ticker.upper().replace(self.SUFFIX, '')] = df
        
        return results
    
    def fetch_realtime(self, ticker: str) -> Optional[Dict]:
        """Fetch current price data"""
        try:
            symbol = self.get_symbol(ticker)
            stock = yf.Ticker(symbol)
            
            # Get today's data
            df = stock.history(period="1d", interval="1m")
            
            if df.empty:
                return None
            
            latest = df.iloc[-1]
            
            return {
                'symbol': ticker.replace(self.SUFFIX, '').upper(),
                'datetime': df.index[-1],
                'open': float(df.iloc[0]['Open']),
                'high': float(df['High'].max()),
                'low': float(df['Low'].min()),
                'close': float(latest['Close']),
                'volume': int(df['Volume'].sum()),
                'change': float(latest['Close'] - df.iloc[0]['Open']),
                'change_pct': float((latest['Close'] - df.iloc[0]['Open']) / df.iloc[0]['Open'] * 100),
            }
            
        except Exception as e:
            logger.error(f"Error fetching realtime data for {ticker}: {e}")
            return None
    
    def get_top_gainers_losers(self, tickers: List[str], top_n: int = 10) -> Dict:
        """Get top gainers and losers from a list of stocks"""
        changes = []
        
        for ticker in tickers:
            data = self.fetch_realtime(ticker)
            if data:
                changes.append(data)
        
        # Sort by change percentage
        sorted_data = sorted(changes, key=lambda x: x['change_pct'], reverse=True)
        
        return {
            'gainers': sorted_data[:top_n],
            'losers': sorted_data[-top_n:][::-1]
        }


# Singleton instance
yahoo_fetcher = YahooFetcher()


# Convenience functions
def fetch_stock(ticker: str, period: str = "1y") -> Optional[pd.DataFrame]:
    """Fetch single stock historical data"""
    return yahoo_fetcher.fetch_historical(ticker, period=period)


def fetch_stocks(tickers: List[str], period: str = "1y") -> Dict[str, pd.DataFrame]:
    """Fetch multiple stocks historical data"""
    return yahoo_fetcher.fetch_multiple(tickers, period=period)


def get_current_price(ticker: str) -> Optional[Dict]:
    """Get current stock price"""
    return yahoo_fetcher.fetch_realtime(ticker)
