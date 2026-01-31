"""
Stockbit Broker Summary Scraper with Persistent Session
- User logs in manually the first time
- Session/cookies are saved for future use
- Subsequent scraping uses saved session
"""
import asyncio
import logging
import os
import json
from typing import Dict, Optional
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, Browser, Page, BrowserContext

logger = logging.getLogger(__name__)

# Session storage path
SESSION_DIR = Path(__file__).parent.parent / '.stockbit_session'
SESSION_FILE = SESSION_DIR / 'state.json'


class StockbitScraper:
    """Stockbit scraper with persistent session"""
    
    BASE_URL = "https://stockbit.com"
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._playwright = None
        self._ensure_session_dir()
        
    def _ensure_session_dir(self):
        """Ensure session directory exists"""
        SESSION_DIR.mkdir(exist_ok=True)
        
    def has_session(self) -> bool:
        """Check if we have a saved session"""
        return SESSION_FILE.exists()
        
    async def init_browser(self, headless: bool = True):
        """Initialize browser with saved session if available"""
        if self.browser:
            return
            
        self._playwright = await async_playwright().start()
        self.browser = await self._playwright.chromium.launch(
            headless=headless,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        # Load session if exists
        if self.has_session():
            logger.info("Loading saved session...")
            self.context = await self.browser.new_context(
                storage_state=str(SESSION_FILE),
                viewport={'width': 1280, 'height': 800},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
        else:
            logger.info("No saved session, creating new context")
            self.context = await self.browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
            )
            
        self.page = await self.context.new_page()
        
    async def save_session(self):
        """Save current session to file"""
        if self.context:
            await self.context.storage_state(path=str(SESSION_FILE))
            logger.info("Session saved successfully")
            
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
            self.browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
            
    async def open_login_page(self) -> bool:
        """Open Stockbit login page for manual login"""
        try:
            await self.init_browser(headless=False)  # Visible browser
            
            await self.page.goto(f"{self.BASE_URL}/login", wait_until='domcontentloaded')
            logger.info("Login page opened. Please login manually...")
            
            # Wait for user to login (max 5 minutes)
            # Check every 2 seconds if we're still on login page
            for _ in range(150):  # 150 * 2 = 300 seconds = 5 minutes
                await asyncio.sleep(2)
                
                current_url = self.page.url
                if 'login' not in current_url.lower() and 'stockbit.com' in current_url:
                    logger.info("Login successful!")
                    await self.save_session()
                    return True
                    
            logger.warning("Login timeout")
            return False
            
        except Exception as e:
            logger.error(f"Error opening login page: {e}")
            return False
            
    async def is_logged_in(self) -> bool:
        """Check if we're logged in"""
        try:
            await self.init_browser(headless=True)
            await self.page.goto(self.BASE_URL, wait_until='domcontentloaded')
            await asyncio.sleep(2)
            
            # Check for login indicators
            content = await self.page.content()
            
            # If we see login button, we're not logged in
            if 'login' in self.page.url.lower():
                return False
                
            # Check for user menu or profile elements
            login_btn = await self.page.query_selector('a[href="/login"], button:has-text("Login")')
            if login_btn:
                is_visible = await login_btn.is_visible()
                return not is_visible
                
            return True
            
        except Exception as e:
            logger.error(f"Error checking login status: {e}")
            return False
            
    async def get_broker_summary(self, symbol: str) -> Dict:
        """Get broker summary for a stock"""
        symbol = symbol.upper().strip()
        
        result = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'source': 'Stockbit',
            'top_buyers': [],
            'top_sellers': [],
            'foreign_flow': {
                'buy_volume': 0,
                'sell_volume': 0,
                'net_volume': 0
            },
            'available': False
        }
        
        try:
            if not self.has_session():
                result['error'] = 'Not logged in. Please login first.'
                result['need_login'] = True
                return result
                
            await self.init_browser(headless=True)
            
            # Navigate to broker summary page
            url = f"{self.BASE_URL}/symbol/{symbol}/broker-summary"
            logger.info(f"Fetching: {url}")
            
            await self.page.goto(url, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(3)
            
            # Check if we're redirected to login
            if 'login' in self.page.url.lower():
                result['error'] = 'Session expired. Please login again.'
                result['need_login'] = True
                # Clear old session
                if SESSION_FILE.exists():
                    SESSION_FILE.unlink()
                return result
                
            # Parse broker summary data
            result = await self._parse_broker_summary(symbol)
            result['available'] = True
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting broker summary: {e}")
            import traceback
            logger.error(traceback.format_exc())
            result['error'] = str(e)
            return result
            
    async def _parse_broker_summary(self, symbol: str) -> Dict:
        """Parse broker summary from current page"""
        result = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'source': 'Stockbit',
            'top_buyers': [],
            'top_sellers': [],
            'foreign_flow': {
                'buy_volume': 0,
                'sell_volume': 0,
                'net_volume': 0
            }
        }
        
        try:
            # Wait for tables to load
            await self.page.wait_for_selector('table', timeout=10000)
            
            # Find all tables
            tables = await self.page.query_selector_all('table')
            logger.info(f"Found {len(tables)} tables")
            
            for table_idx, table in enumerate(tables):
                rows = await table.query_selector_all('tbody tr')
                
                for row in rows[:10]:
                    cells = await row.query_selector_all('td')
                    if len(cells) >= 3:
                        try:
                            broker = await cells[0].inner_text()
                            lot_text = await cells[1].inner_text()
                            val_text = await cells[2].inner_text() if len(cells) > 2 else '0'
                            
                            broker_data = {
                                'broker': broker.strip()[:4],
                                'lot': self._parse_number(lot_text),
                                'volume': self._parse_number(lot_text) * 100,
                                'value': self._parse_number(val_text)
                            }
                            
                            # First table usually buyers, second sellers
                            if table_idx == 0:
                                result['top_buyers'].append(broker_data)
                            else:
                                result['top_sellers'].append(broker_data)
                        except:
                            continue
                            
            # Try to get foreign flow
            try:
                foreign_els = await self.page.query_selector_all('[class*="foreign"], [class*="asing"]')
                for el in foreign_els:
                    text = await el.inner_text()
                    import re
                    numbers = re.findall(r'[\d,\.]+', text)
                    if len(numbers) >= 2:
                        result['foreign_flow']['buy_volume'] = self._parse_number(numbers[0])
                        result['foreign_flow']['sell_volume'] = self._parse_number(numbers[1])
                        result['foreign_flow']['net_volume'] = (
                            result['foreign_flow']['buy_volume'] - 
                            result['foreign_flow']['sell_volume']
                        )
                        break
            except:
                pass
                
        except Exception as e:
            logger.error(f"Error parsing broker summary: {e}")
            
        return result
        
    def _parse_number(self, text: str) -> int:
        """Parse number from text"""
        if not text:
            return 0
        import re
        text = text.strip().upper()
        text = re.sub(r'[^\d\.\-KMB]', '', text)
        
        multiplier = 1
        if text.endswith('K'):
            multiplier = 1000
            text = text[:-1]
        elif text.endswith('M'):
            multiplier = 1000000
            text = text[:-1]
        elif text.endswith('B'):
            multiplier = 1000000000
            text = text[:-1]
            
        try:
            return int(float(text) * multiplier)
        except:
            return 0


# Singleton instance
_scraper: Optional[StockbitScraper] = None

def get_scraper() -> StockbitScraper:
    """Get scraper instance"""
    global _scraper
    if _scraper is None:
        _scraper = StockbitScraper()
    return _scraper


def has_stockbit_session() -> bool:
    """Check if Stockbit session exists"""
    return SESSION_FILE.exists()


def clear_stockbit_session():
    """Clear saved Stockbit session"""
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()
        logger.info("Stockbit session cleared")


# Sync wrappers for Flask

def fetch_broker_summary_sync(symbol: str) -> Dict:
    """Sync wrapper to fetch broker summary"""
    scraper = get_scraper()
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(scraper.get_broker_summary(symbol))
    finally:
        loop.close()


def open_stockbit_login_sync() -> bool:
    """Sync wrapper to open Stockbit login"""
    scraper = get_scraper()
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(scraper.open_login_page())
    finally:
        loop.close()
