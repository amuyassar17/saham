"""
Broker Summary Data Fetcher
Provides broker summary data with links to external sources
Since most broker data sources require login/premium access,
this module provides helpful links and dummy data structure
"""
import logging
from typing import Dict
from datetime import datetime

logger = logging.getLogger(__name__)


def fetch_broker_summary_sync(symbol: str) -> Dict:
    """
    Get broker summary info for a stock.
    Since most broker data sources (Stockbit, RTI) require authentication,
    this returns structure with links to external sources.
    """
    symbol = symbol.upper().strip()
    
    result = {
        'symbol': symbol,
        'timestamp': datetime.now().isoformat(),
        'source': 'External Links',
        'top_buyers': [],
        'top_sellers': [],
        'foreign_flow': {
            'buy_volume': 0,
            'sell_volume': 0,
            'net_volume': 0
        },
        'external_links': {
            'stockbit': f'https://stockbit.com/symbol/{symbol}',
            'rti': f'https://www.rti.co.id/?m_id=1&sub_m=s2&id={symbol}',
            'indopremier': f'https://www.indopremier.com/module/stock/summary.php?code={symbol}',
            'idx': f'https://www.idx.co.id/id/data-pasar/data-saham/ringkasan-perdagangan/'
        },
        'message': 'Untuk data broker summary real-time, silakan kunjungi salah satu sumber berikut:',
        'available': False
    }
    
    logger.info(f"Broker summary requested for {symbol}")
    
    return result


def get_broker_links(symbol: str) -> Dict:
    """Get external links for broker summary"""
    symbol = symbol.upper().strip()
    return {
        'stockbit': f'https://stockbit.com/symbol/{symbol}',
        'rti': f'https://www.rti.co.id/?m_id=1&sub_m=s2&id={symbol}',
        'indopremier': f'https://www.indopremier.com/module/stock/summary.php?code={symbol}'
    }
