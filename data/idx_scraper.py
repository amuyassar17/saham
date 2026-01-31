"""
IDX (Indonesia Stock Exchange) Scraper
Fetches stock list, sectors, and index compositions
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
from typing import List, Dict, Optional
import logging
import json
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IDXScraper:
    """Scrape stock data from IDX.co.id"""
    
    BASE_URL = "https://www.idx.co.id"
    
    HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'en-US,en;q=0.9,id;q=0.8',
    }
    
    # Sector mapping
    SECTORS = {
        'A': 'Pertanian',
        'B': 'Pertambangan',
        'C': 'Industri Dasar & Kimia',
        'D': 'Aneka Industri',
        'E': 'Industri Barang Konsumsi',
        'F': 'Properti & Real Estate',
        'G': 'Infrastruktur, Utilitas & Transportasi',
        'H': 'Keuangan',
        'I': 'Perdagangan, Jasa & Investasi',
        # New IDX-IC Classification
        'IDXENERGY': 'Energi',
        'IDXBASIC': 'Bahan Baku',
        'IDXINDUST': 'Perindustrian',
        'IDXNONCYC': 'Barang Konsumen Primer',
        'IDXCYCLIC': 'Barang Konsumen Non-Primer',
        'IDXHEALTH': 'Kesehatan',
        'IDXFINANCE': 'Keuangan',
        'IDXPROPERT': 'Properti & Real Estat',
        'IDXTECHNO': 'Teknologi',
        'IDXINFRA': 'Infrastruktur',
        'IDXTRANS': 'Transportasi & Logistik',
    }
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
    
    def get_stock_list(self) -> List[Dict]:
        """Get list of all stocks from IDX API"""
        try:
            # IDX API endpoint for stock list
            url = f"{self.BASE_URL}/primary/StockData/GetSecurityStock"
            params = {
                'start': 0,
                'length': 1000,  # Get all stocks
                'code': '',
                'sector': '',
                'board': '',
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            stocks = []
            
            for item in data.get('data', []):
                stocks.append({
                    'symbol': item.get('Code', '').strip(),
                    'name': item.get('Name', '').strip(),
                    'listing_date': item.get('ListingDate'),
                    'shares': item.get('ListedShares'),
                    'board': item.get('Board'),
                })
            
            logger.info(f"Fetched {len(stocks)} stocks from IDX")
            return stocks
            
        except Exception as e:
            logger.error(f"Error fetching stock list: {e}")
            return self._get_fallback_stock_list()
    
    def _get_fallback_stock_list(self) -> List[Dict]:
        """Fallback to hardcoded popular stocks if API fails"""
        # Popular Indonesian stocks
        popular_stocks = [
            # Banking
            {'symbol': 'BBCA', 'name': 'Bank Central Asia Tbk', 'sector': 'Keuangan'},
            {'symbol': 'BBRI', 'name': 'Bank Rakyat Indonesia Tbk', 'sector': 'Keuangan'},
            {'symbol': 'BMRI', 'name': 'Bank Mandiri Tbk', 'sector': 'Keuangan'},
            {'symbol': 'BBNI', 'name': 'Bank Negara Indonesia Tbk', 'sector': 'Keuangan'},
            {'symbol': 'BRIS', 'name': 'Bank Syariah Indonesia Tbk', 'sector': 'Keuangan'},
            
            # Telco
            {'symbol': 'TLKM', 'name': 'Telkom Indonesia Tbk', 'sector': 'Infrastruktur'},
            {'symbol': 'EXCL', 'name': 'XL Axiata Tbk', 'sector': 'Infrastruktur'},
            {'symbol': 'ISAT', 'name': 'Indosat Tbk', 'sector': 'Infrastruktur'},
            
            # Consumer
            {'symbol': 'UNVR', 'name': 'Unilever Indonesia Tbk', 'sector': 'Konsumer'},
            {'symbol': 'ICBP', 'name': 'Indofood CBP Sukses Makmur Tbk', 'sector': 'Konsumer'},
            {'symbol': 'INDF', 'name': 'Indofood Sukses Makmur Tbk', 'sector': 'Konsumer'},
            {'symbol': 'MYOR', 'name': 'Mayora Indah Tbk', 'sector': 'Konsumer'},
            
            # Mining & Energy
            {'symbol': 'ADRO', 'name': 'Adaro Energy Indonesia Tbk', 'sector': 'Energi'},
            {'symbol': 'PTBA', 'name': 'Bukit Asam Tbk', 'sector': 'Energi'},
            {'symbol': 'ITMG', 'name': 'Indo Tambangraya Megah Tbk', 'sector': 'Energi'},
            {'symbol': 'ANTM', 'name': 'Aneka Tambang Tbk', 'sector': 'Bahan Baku'},
            {'symbol': 'INCO', 'name': 'Vale Indonesia Tbk', 'sector': 'Bahan Baku'},
            {'symbol': 'MEDC', 'name': 'Medco Energi Internasional Tbk', 'sector': 'Energi'},
            
            # Automotive
            {'symbol': 'ASII', 'name': 'Astra International Tbk', 'sector': 'Perindustrian'},
            {'symbol': 'AUTO', 'name': 'Astra Otoparts Tbk', 'sector': 'Perindustrian'},
            
            # Property
            {'symbol': 'BSDE', 'name': 'Bumi Serpong Damai Tbk', 'sector': 'Properti'},
            {'symbol': 'CTRA', 'name': 'Ciputra Development Tbk', 'sector': 'Properti'},
            {'symbol': 'SMRA', 'name': 'Summarecon Agung Tbk', 'sector': 'Properti'},
            
            # Technology
            {'symbol': 'GOTO', 'name': 'GoTo Gojek Tokopedia Tbk', 'sector': 'Teknologi'},
            {'symbol': 'BUKA', 'name': 'Bukalapak.com Tbk', 'sector': 'Teknologi'},
            {'symbol': 'EMTK', 'name': 'Elang Mahkota Teknologi Tbk', 'sector': 'Teknologi'},
            
            # Cement & Construction
            {'symbol': 'SMGR', 'name': 'Semen Indonesia Tbk', 'sector': 'Bahan Baku'},
            {'symbol': 'INTP', 'name': 'Indocement Tunggal Prakarsa Tbk', 'sector': 'Bahan Baku'},
            {'symbol': 'WIKA', 'name': 'Wijaya Karya Tbk', 'sector': 'Infrastruktur'},
            {'symbol': 'WSKT', 'name': 'Waskita Karya Tbk', 'sector': 'Infrastruktur'},
            
            # Healthcare
            {'symbol': 'KLBF', 'name': 'Kalbe Farma Tbk', 'sector': 'Kesehatan'},
            {'symbol': 'SIDO', 'name': 'Industri Jamu dan Farmasi Sido Muncul Tbk', 'sector': 'Kesehatan'},
            
            # Retail
            {'symbol': 'ACES', 'name': 'Ace Hardware Indonesia Tbk', 'sector': 'Perdagangan'},
            {'symbol': 'MAPI', 'name': 'Mitra Adiperkasa Tbk', 'sector': 'Perdagangan'},
            {'symbol': 'ERAA', 'name': 'Erajaya Swasembada Tbk', 'sector': 'Perdagangan'},
            
            # Others
            {'symbol': 'PGAS', 'name': 'Perusahaan Gas Negara Tbk', 'sector': 'Infrastruktur'},
            {'symbol': 'AKRA', 'name': 'AKR Corporindo Tbk', 'sector': 'Perdagangan'},
            {'symbol': 'TOWR', 'name': 'Sarana Menara Nusantara Tbk', 'sector': 'Infrastruktur'},
            {'symbol': 'TBIG', 'name': 'Tower Bersama Infrastructure Tbk', 'sector': 'Infrastruktur'},
        ]
        
        return popular_stocks
    
    def get_index_composition(self, index_name: str = 'LQ45') -> List[str]:
        """Get stocks in a specific index"""
        index_stocks = {
            'LQ45': [
                'ACES', 'ADRO', 'AKRA', 'AMRT', 'ANTM', 'ASII', 'BBCA', 'BBNI', 
                'BBRI', 'BBTN', 'BFIN', 'BMRI', 'BRPT', 'BUKA', 'CPIN', 'EMTK',
                'EXCL', 'GGRM', 'GOTO', 'HMSP', 'ICBP', 'INCO', 'INDF', 'INKP',
                'ISAT', 'ITMG', 'KLBF', 'MAPI', 'MDKA', 'MEDC', 'MIKA', 'MYOR',
                'PGAS', 'PTBA', 'SIDO', 'SMGR', 'SRTG', 'TBIG', 'TINS', 'TKIM',
                'TLKM', 'TOWR', 'UNTR', 'UNVR', 'WIKA'
            ],
            'IDX30': [
                'ADRO', 'AMRT', 'ASII', 'BBCA', 'BBNI', 'BBRI', 'BMRI', 'BRPT',
                'CPIN', 'EMTK', 'GOTO', 'ICBP', 'INCO', 'INDF', 'ITMG', 'KLBF',
                'MAPI', 'MDKA', 'MEDC', 'MYOR', 'PGAS', 'PTBA', 'SMGR', 'TBIG',
                'TLKM', 'TOWR', 'UNTR', 'UNVR'
            ],
            'IDXHIDIV20': [
                'ADRO', 'ANTM', 'ASII', 'BBCA', 'BBNI', 'BBRI', 'BMRI', 'BRIS',
                'CPIN', 'INDF', 'ITMG', 'KLBF', 'MYOR', 'PGAS', 'PTBA', 'SMGR',
                'TLKM', 'TOWR', 'UNTR', 'UNVR'
            ],
        }
        
        return index_stocks.get(index_name.upper(), [])
    
    def get_sectors_list(self) -> Dict[str, str]:
        """Get available sectors"""
        return self.SECTORS
    
    def get_stocks_by_sector(self, sector: str) -> List[Dict]:
        """Get all stocks in a specific sector"""
        stocks = self._get_fallback_stock_list()
        return [s for s in stocks if s.get('sector', '').lower() == sector.lower()]


# Singleton instance
idx_scraper = IDXScraper()


# Convenience functions
def get_all_stocks() -> List[Dict]:
    """Get list of all stocks"""
    return idx_scraper.get_stock_list()


def get_lq45_stocks() -> List[str]:
    """Get LQ45 stock symbols"""
    return idx_scraper.get_index_composition('LQ45')


def get_idx30_stocks() -> List[str]:
    """Get IDX30 stock symbols"""
    return idx_scraper.get_index_composition('IDX30')
