"""
Proxy Manager for Stock Scraping
Handles proxy rotation, health checking, and retry logic
"""
import requests
import time
import random
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import threading
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProxyManager:
    """Manage proxy rotation and health checking"""
    
    def __init__(
        self, 
        proxy_file: str = None,
        rotation_strategy: str = 'round_robin',
        max_retries: int = 3,
        timeout: int = 10,
        health_check_interval: int = 300
    ):
        """
        Initialize Proxy Manager
        
        Args:
            proxy_file: Path to file containing proxy list
            rotation_strategy: 'round_robin', 'random', or 'least_used'
            max_retries: Maximum retry attempts per request
            timeout: Request timeout in seconds
            health_check_interval: Health check interval in seconds
        """
        self.proxy_file = proxy_file
        self.rotation_strategy = rotation_strategy
        self.max_retries = max_retries
        self.timeout = timeout
        self.health_check_interval = health_check_interval
        
        # Proxy pool
        self.proxies: List[Dict] = []
        self.current_index = 0
        
        # Proxy statistics
        self.stats = defaultdict(lambda: {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'last_used': None,
            'avg_response_time': 0,
            'blacklisted': False,
            'blacklist_until': None
        })
        
        # Thread lock for thread-safe operations
        self.lock = threading.Lock()
        
        # Load proxies
        if proxy_file:
            self.load_proxies_from_file(proxy_file)
        
        # Start health check thread
        self._start_health_check_thread()
    
    def load_proxies_from_file(self, filepath: str) -> None:
        """Load proxies from file"""
        try:
            path = Path(filepath)
            if not path.exists():
                logger.warning(f"Proxy file not found: {filepath}")
                return
            
            with open(filepath, 'r') as f:
                lines = f.readlines()
            
            for line in lines:
                line = line.strip()
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                
                proxy = self._parse_proxy_line(line)
                if proxy:
                    self.proxies.append(proxy)
            
            logger.info(f"Loaded {len(self.proxies)} proxies from {filepath}")
            
        except Exception as e:
            logger.error(f"Error loading proxies: {e}")
    
    def _parse_proxy_line(self, line: str) -> Optional[Dict]:
        """Parse proxy line and return proxy dict"""
        try:
            # Format: protocol://[username:password@]ip:port
            # Or simple: ip:port (defaults to http)
            
            if '://' in line:
                # Full format with protocol
                parts = line.split('://', 1)
                protocol = parts[0]
                rest = parts[1]
            else:
                # Simple format, default to http
                protocol = 'http'
                rest = line
            
            # Check for authentication
            if '@' in rest:
                auth, address = rest.split('@', 1)
                username, password = auth.split(':', 1)
                proxy_url = f"{protocol}://{username}:{password}@{address}"
            else:
                proxy_url = f"{protocol}://{rest}"
            
            return {
                'http': proxy_url,
                'https': proxy_url,
                'url': proxy_url
            }
            
        except Exception as e:
            logger.error(f"Error parsing proxy line '{line}': {e}")
            return None
    
    def add_proxy(self, proxy_url: str) -> None:
        """Add a single proxy to the pool"""
        proxy = self._parse_proxy_line(proxy_url)
        if proxy:
            with self.lock:
                self.proxies.append(proxy)
                logger.info(f"Added proxy: {proxy_url}")
    
    def get_next_proxy(self) -> Optional[Dict]:
        """Get next proxy based on rotation strategy"""
        if not self.proxies:
            return None
        
        with self.lock:
            # Filter out blacklisted proxies
            available_proxies = [
                (i, p) for i, p in enumerate(self.proxies)
                if not self._is_blacklisted(p['url'])
            ]
            
            if not available_proxies:
                logger.warning("No available proxies (all blacklisted)")
                return None
            
            if self.rotation_strategy == 'round_robin':
                # Round robin
                proxy = available_proxies[self.current_index % len(available_proxies)][1]
                self.current_index += 1
                
            elif self.rotation_strategy == 'random':
                # Random selection
                proxy = random.choice(available_proxies)[1]
                
            elif self.rotation_strategy == 'least_used':
                # Select least used proxy
                proxy = min(
                    available_proxies,
                    key=lambda x: self.stats[x[1]['url']]['total_requests']
                )[1]
            else:
                # Default to round robin
                proxy = available_proxies[self.current_index % len(available_proxies)][1]
                self.current_index += 1
            
            return proxy
    
    def _is_blacklisted(self, proxy_url: str) -> bool:
        """Check if proxy is blacklisted"""
        stats = self.stats[proxy_url]
        
        if not stats['blacklisted']:
            return False
        
        # Check if blacklist period has expired
        if stats['blacklist_until'] and datetime.now() > stats['blacklist_until']:
            stats['blacklisted'] = False
            stats['blacklist_until'] = None
            logger.info(f"Proxy {proxy_url} removed from blacklist")
            return False
        
        return True
    
    def blacklist_proxy(self, proxy_url: str, duration_minutes: int = 30) -> None:
        """Blacklist a proxy for a certain duration"""
        with self.lock:
            self.stats[proxy_url]['blacklisted'] = True
            self.stats[proxy_url]['blacklist_until'] = datetime.now() + timedelta(minutes=duration_minutes)
            logger.warning(f"Blacklisted proxy {proxy_url} for {duration_minutes} minutes")
    
    def record_request(self, proxy_url: str, success: bool, response_time: float = 0) -> None:
        """Record request statistics"""
        with self.lock:
            stats = self.stats[proxy_url]
            stats['total_requests'] += 1
            stats['last_used'] = datetime.now()
            
            if success:
                stats['successful_requests'] += 1
                # Update average response time
                total_time = stats['avg_response_time'] * (stats['successful_requests'] - 1)
                stats['avg_response_time'] = (total_time + response_time) / stats['successful_requests']
            else:
                stats['failed_requests'] += 1
                
                # Blacklist if failure rate is too high
                if stats['total_requests'] >= 5:
                    failure_rate = stats['failed_requests'] / stats['total_requests']
                    if failure_rate > 0.7:  # 70% failure rate
                        self.blacklist_proxy(proxy_url, duration_minutes=60)
    
    def make_request(
        self, 
        url: str, 
        method: str = 'GET',
        headers: Dict = None,
        params: Dict = None,
        data: Dict = None,
        json: Dict = None,
        use_proxy: bool = True
    ) -> Tuple[Optional[requests.Response], Optional[str]]:
        """
        Make HTTP request with proxy rotation and retry logic
        
        Returns:
            Tuple of (response, error_message)
        """
        last_error = None
        
        for attempt in range(self.max_retries):
            proxy = None
            proxy_url = None
            
            if use_proxy and self.proxies:
                proxy = self.get_next_proxy()
                if proxy:
                    proxy_url = proxy['url']
                    logger.debug(f"Attempt {attempt + 1}: Using proxy {proxy_url}")
            
            try:
                start_time = time.time()
                
                response = requests.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    data=data,
                    json=json,
                    proxies=proxy if proxy else None,
                    timeout=self.timeout
                )
                
                response_time = time.time() - start_time
                
                # Record success
                if proxy_url:
                    self.record_request(proxy_url, success=True, response_time=response_time)
                
                response.raise_for_status()
                return response, None
                
            except requests.exceptions.ProxyError as e:
                last_error = f"Proxy error: {str(e)}"
                logger.warning(f"{last_error} (attempt {attempt + 1}/{self.max_retries})")
                
                if proxy_url:
                    self.record_request(proxy_url, success=False)
                    self.blacklist_proxy(proxy_url, duration_minutes=30)
                
            except requests.exceptions.Timeout as e:
                last_error = f"Timeout: {str(e)}"
                logger.warning(f"{last_error} (attempt {attempt + 1}/{self.max_retries})")
                
                if proxy_url:
                    self.record_request(proxy_url, success=False)
                
            except requests.exceptions.RequestException as e:
                last_error = f"Request error: {str(e)}"
                logger.warning(f"{last_error} (attempt {attempt + 1}/{self.max_retries})")
                
                if proxy_url:
                    self.record_request(proxy_url, success=False)
            
            # Wait before retry
            if attempt < self.max_retries - 1:
                time.sleep(1 * (attempt + 1))  # Exponential backoff
        
        return None, last_error
    
    def check_proxy_health(self, proxy: Dict, test_url: str = 'https://www.google.com') -> bool:
        """Check if a proxy is working"""
        try:
            response = requests.get(
                test_url,
                proxies=proxy,
                timeout=self.timeout
            )
            return response.status_code == 200
        except:
            return False
    
    def _start_health_check_thread(self) -> None:
        """Start background thread for periodic health checks"""
        def health_check_worker():
            while True:
                time.sleep(self.health_check_interval)
                self._run_health_check()
        
        thread = threading.Thread(target=health_check_worker, daemon=True)
        thread.start()
        logger.info("Started proxy health check thread")
    
    def _run_health_check(self) -> None:
        """Run health check on all proxies"""
        if not self.proxies:
            return
        
        logger.info("Running proxy health check...")
        
        for proxy in self.proxies:
            proxy_url = proxy['url']
            
            # Skip recently blacklisted proxies
            if self._is_blacklisted(proxy_url):
                continue
            
            is_healthy = self.check_proxy_health(proxy)
            
            if not is_healthy:
                logger.warning(f"Proxy {proxy_url} failed health check")
                self.blacklist_proxy(proxy_url, duration_minutes=15)
            else:
                logger.debug(f"Proxy {proxy_url} is healthy")
    
    def get_stats(self) -> Dict:
        """Get proxy statistics"""
        with self.lock:
            return {
                'total_proxies': len(self.proxies),
                'active_proxies': len([
                    p for p in self.proxies 
                    if not self._is_blacklisted(p['url'])
                ]),
                'blacklisted_proxies': len([
                    p for p in self.proxies 
                    if self._is_blacklisted(p['url'])
                ]),
                'rotation_strategy': self.rotation_strategy,
                'proxy_details': dict(self.stats)
            }


# Singleton instance
_proxy_manager = None


def get_proxy_manager(
    proxy_file: str = None,
    rotation_strategy: str = 'round_robin',
    max_retries: int = 3,
    timeout: int = 10
) -> ProxyManager:
    """Get or create proxy manager singleton"""
    global _proxy_manager
    
    if _proxy_manager is None:
        _proxy_manager = ProxyManager(
            proxy_file=proxy_file,
            rotation_strategy=rotation_strategy,
            max_retries=max_retries,
            timeout=timeout
        )
    
    return _proxy_manager
