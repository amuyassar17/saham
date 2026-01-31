"""
Live Stock Data Scraper for IDX (Indonesia Stock Exchange)
Fetches real-time stock prices with proxy support
"""
import requests
import logging
import time
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from cachetools import TTLCache
import json

# Import proxy manager
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))
from utils.proxy_manager import get_proxy_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LiveStockScraper:
    """Scrape live stock data from IDX with proxy support"""
    
    # IDX API endpoints
    BASE_URL = "https://www.idx.co.id"
    ENDPOINTS = {
        'trading_summary': '/primary/TradingSummary/GetTradingSummary',
        'stock_data': '/primary/StockData/GetSecurityStock',
        'stock_price': '/primary/StockData/GetStockPrice',
    }
    
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Accept-Language': 'id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://www.idx.co.id/id/data-pasar/ringkasan-perdagangan/ringkasan-saham',
        'Origin': 'https://www.idx.co.id',
        'Connection': 'keep-alive',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin',
        'X-Requested-With': 'XMLHttpRequest',
        'DNT': '1',
        'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"macOS"',
    }
    
    def __init__(
        self,
        use_proxy: bool = False,
        proxy_file: str = None,
        cache_ttl: int = 60,
        rate_limit: int = 10
    ):
        """
        Initialize Live Stock Scraper
        
        Args:
            use_proxy: Enable proxy usage
            proxy_file: Path to proxy list file
            cache_ttl: Cache time-to-live in seconds
            rate_limit: Maximum requests per minute
        """
        self.use_proxy = use_proxy
        self.cache_ttl = cache_ttl
        self.rate_limit = rate_limit
        
        # Initialize cache
        self.cache = TTLCache(maxsize=1000, ttl=cache_ttl)
        
        # Initialize session for better connection handling
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        
        # Initialize proxy manager if enabled
        self.proxy_manager = None
        if use_proxy:
            self.proxy_manager = get_proxy_manager(proxy_file=proxy_file)
            logger.info("Proxy manager initialized")
        
        # Rate limiting
        self.request_times = []
    
    def _check_rate_limit(self) -> None:
        """Check and enforce rate limiting"""
        now = time.time()
        
        # Remove requests older than 1 minute
        self.request_times = [t for t in self.request_times if now - t < 60]
        
        # Check if we've hit the rate limit
        if len(self.request_times) >= self.rate_limit:
            sleep_time = 60 - (now - self.request_times[0])
            if sleep_time > 0:
                logger.warning(f"Rate limit reached, sleeping for {sleep_time:.2f} seconds")
                time.sleep(sleep_time)
                self.request_times = []
        
        self.request_times.append(now)
    
    def _make_request(
        self,
        endpoint: str,
        params: Dict = None,
        method: str = 'GET'
    ) -> Optional[Dict]:
        """Make HTTP request to IDX API"""
        url = f"{self.BASE_URL}{endpoint}"
        
        # Check rate limit
        self._check_rate_limit()
        
        try:
            if self.use_proxy and self.proxy_manager:
                # Use proxy manager
                response, error = self.proxy_manager.make_request(
                    url=url,
                    method=method,
                    headers=self.HEADERS,
                    params=params,
                    use_proxy=True
                )
                
                if error:
                    logger.error(f"Proxy request failed: {error}")
                    return None
                
            else:
                # Direct request without proxy using session
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    timeout=10
                )
                response.raise_for_status()
            
            # Parse JSON response
            if response and response.status_code == 200:
                return response.json()
            
            return None
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 403:
                logger.warning(f"403 Forbidden - IDX API might be blocking requests. Try using proxy or check headers.")
            logger.error(f"HTTP error: {e}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            return None
    
    def get_live_price(self, symbol: str) -> Optional[Dict]:
        """
        Get live price for a single stock
        
        Args:
            symbol: Stock symbol (e.g., 'BBCA')
        
        Returns:
            Dict with live price data or None
        """
        symbol = symbol.upper().strip()
        
        # Check cache
        cache_key = f"live_price_{symbol}"
        if cache_key in self.cache:
            logger.debug(f"Cache hit for {symbol}")
            return self.cache[cache_key]
        
        logger.info(f"Fetching live price for {symbol}")
        
        # Fetch from IDX API
        params = {
            'code': symbol,
            'length': 1
        }
        
        data = self._make_request(self.ENDPOINTS['stock_price'], params=params)
        
        if not data or 'data' not in data or not data['data']:
            logger.warning(f"No data found for {symbol}")
            return None
        
        try:
            stock_data = data['data'][0]
            
            # Parse the data
            result = {
                'symbol': symbol,
                'name': stock_data.get('Name', ''),
                'last_price': float(stock_data.get('Last', 0)),
                'previous_close': float(stock_data.get('Previous', 0)),
                'open': float(stock_data.get('Open', 0)),
                'high': float(stock_data.get('High', 0)),
                'low': float(stock_data.get('Low', 0)),
                'volume': int(stock_data.get('Volume', 0)),
                'value': float(stock_data.get('Value', 0)),
                'frequency': int(stock_data.get('Frequency', 0)),
                'change': float(stock_data.get('Change', 0)),
                'change_percent': float(stock_data.get('ChangePercent', 0)),
                'bid': float(stock_data.get('Bid', 0)),
                'bid_volume': int(stock_data.get('BidVolume', 0)),
                'ask': float(stock_data.get('Offer', 0)),
                'ask_volume': int(stock_data.get('OfferVolume', 0)),
                'timestamp': datetime.now().isoformat(),
                'source': 'IDX',
                'market_status': self._get_market_status()
            }
            
            # Cache the result
            self.cache[cache_key] = result
            
            return result
            
        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"Error parsing data for {symbol}: {e}")
            return None
    
    def get_live_prices_multiple(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        Get live prices for multiple stocks
        
        Args:
            symbols: List of stock symbols
        
        Returns:
            Dict mapping symbol to price data
        """
        results = {}
        
        for symbol in symbols:
            data = self.get_live_price(symbol)
            if data:
                results[symbol] = data
            
            # Small delay between requests to be respectful
            time.sleep(0.5)
        
        return results
    
    def get_trading_summary(self) -> Optional[Dict]:
        """Get overall market trading summary"""
        cache_key = "trading_summary"
        
        if cache_key in self.cache:
            logger.debug("Cache hit for trading summary")
            return self.cache[cache_key]
        
        logger.info("Fetching trading summary")
        
        data = self._make_request(self.ENDPOINTS['trading_summary'])
        
        if not data:
            return None
        
        try:
            result = {
                'timestamp': datetime.now().isoformat(),
                'total_stocks': data.get('TotalStock', 0),
                'total_volume': data.get('TotalVolume', 0),
                'total_value': data.get('TotalValue', 0),
                'total_frequency': data.get('TotalFrequency', 0),
                'gainers': data.get('Gainers', 0),
                'losers': data.get('Losers', 0),
                'unchanged': data.get('Unchanged', 0),
                'source': 'IDX'
            }
            
            self.cache[cache_key] = result
            return result
            
        except (KeyError, ValueError) as e:
            logger.error(f"Error parsing trading summary: {e}")
            return None
    
    def _get_market_status(self) -> str:
        """Determine current market status"""
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        weekday = now.weekday()
        
        # Weekend
        if weekday >= 5:  # Saturday = 5, Sunday = 6
            return 'closed'
        
        # Convert to minutes since midnight
        current_time = hour * 60 + minute
        
        # IDX trading hours (WIB/GMT+7)
        pre_open_start = 8 * 60 + 45  # 08:45
        session1_start = 9 * 60  # 09:00
        session1_end = 11 * 60 + 30  # 11:30
        session2_start = 13 * 60 + 30  # 13:30
        session2_end = 14 * 60 + 49  # 14:49
        post_close = 15 * 60  # 15:00
        
        if current_time < pre_open_start:
            return 'pre_market'
        elif pre_open_start <= current_time < session1_start:
            return 'pre_open'
        elif session1_start <= current_time < session1_end:
            return 'session_1'
        elif session1_end <= current_time < session2_start:
            return 'break'
        elif session2_start <= current_time < session2_end:
            return 'session_2'
        elif session2_end <= current_time < post_close:
            return 'post_market'
        else:
            return 'closed'
    
    def get_top_gainers_losers(self, limit: int = 10) -> Dict:
        """Get top gainers and losers"""
        cache_key = f"gainers_losers_{limit}"
        
        if cache_key in self.cache:
            logger.debug("Cache hit for gainers/losers")
            return self.cache[cache_key]
        
        logger.info("Fetching top gainers and losers")
        
        # Fetch all stocks
        params = {
            'start': 0,
            'length': 1000,
            'code': '',
            'sector': '',
            'board': ''
        }
        
        data = self._make_request(self.ENDPOINTS['stock_data'], params=params)
        
        if not data or 'data' not in data:
            return {'gainers': [], 'losers': []}
        
        try:
            stocks = []
            for item in data['data']:
                try:
                    change_pct = float(item.get('ChangePercent', 0))
                    stocks.append({
                        'symbol': item.get('Code', ''),
                        'name': item.get('Name', ''),
                        'last_price': float(item.get('Last', 0)),
                        'change': float(item.get('Change', 0)),
                        'change_percent': change_pct,
                        'volume': int(item.get('Volume', 0))
                    })
                except (ValueError, TypeError):
                    continue
            
            # Sort by change percentage
            sorted_stocks = sorted(stocks, key=lambda x: x['change_percent'], reverse=True)
            
            result = {
                'gainers': sorted_stocks[:limit],
                'losers': sorted_stocks[-limit:][::-1],
                'timestamp': datetime.now().isoformat(),
                'source': 'IDX'
            }
            
            self.cache[cache_key] = result
            return result
            
        except Exception as e:
            logger.error(f"Error parsing gainers/losers: {e}")
            return {'gainers': [], 'losers': []}
    
    def clear_cache(self) -> None:
        """Clear all cached data"""
        self.cache.clear()
        logger.info("Cache cleared")
    
    def get_cache_stats(self) -> Dict:
        """Get cache statistics"""
        return {
            'size': len(self.cache),
            'maxsize': self.cache.maxsize,
            'ttl': self.cache_ttl,
            'currsize': self.cache.currsize
        }


# Singleton instance
_live_scraper = None


def get_live_scraper(
    use_proxy: bool = False,
    proxy_file: str = None,
    cache_ttl: int = 60
) -> LiveStockScraper:
    """Get or create live scraper singleton"""
    global _live_scraper
    
    if _live_scraper is None:
        _live_scraper = LiveStockScraper(
            use_proxy=use_proxy,
            proxy_file=proxy_file,
            cache_ttl=cache_ttl
        )
    
    return _live_scraper


# Convenience functions
def get_live_price(symbol: str, use_proxy: bool = False) -> Optional[Dict]:
    """Get live price for a stock"""
    scraper = get_live_scraper(use_proxy=use_proxy)
    return scraper.get_live_price(symbol)


def get_live_prices(symbols: List[str], use_proxy: bool = False) -> Dict[str, Dict]:
    """Get live prices for multiple stocks"""
    scraper = get_live_scraper(use_proxy=use_proxy)
    return scraper.get_live_prices_multiple(symbols)
