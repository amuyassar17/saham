"""
Indonesian Stock Trading System - Configuration
"""
import os
from datetime import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# Database Configuration - Use SQLite as fallback if PostgreSQL not available
DATABASE_URL = os.getenv('DATABASE_URL', f'sqlite:///{BASE_DIR}/db/saham_trading.db')

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')

# Trading Hours (WIB / UTC+7)
MARKET_OPEN = time(9, 0)   # 09:00 WIB
MARKET_CLOSE = time(16, 0)  # 16:00 WIB (actually 15:00 for regular session)
SESSION_1_END = time(11, 30)  # End of session 1
SESSION_2_START = time(13, 30)  # Start of session 2

# Strategy Settings
DAY_TRADING_CONFIG = {
    'max_recommendations': 3,
    'min_volume': 1_000_000,  # Minimum daily volume
    'min_price': 100,  # Minimum stock price
    'max_price': 50_000,  # Maximum stock price
    'stop_loss_pct': 0.03,  # 3% stop loss
    'take_profit_pct': 0.05,  # 5% take profit
    # Trailing stop config
    'trailing_stop': {
        'enabled': True,
        'activation_pct': 0.02,  # Activate after 2% profit
        'trail_pct': 0.015,  # Trail by 1.5%
    }
}

SWING_TRADING_CONFIG = {
    'max_recommendations': 5,
    'holding_days': (3, 10),  # Hold 3-10 days
    'stop_loss_pct': 0.05,  # 5% stop loss
    'take_profit_pct': 0.10,  # 10% take profit
    # Trailing stop config
    'trailing_stop': {
        'enabled': True,
        'activation_pct': 0.05,  # Activate after 5% profit
        'trail_pct': 0.03,  # Trail by 3%
    }
}

OVERNIGHT_CONFIG = {
    'max_recommendations': 3,
    'entry_time': time(15, 0),  # Entry at 15:00
    'exit_time': time(10, 0),  # Exit at 10:00 next day
    'stop_loss_pct': 0.02,  # 2% stop loss
    'take_profit_pct': 0.03,  # 3% take profit
    # Trailing stop for overnight (tighter)
    'trailing_stop': {
        'enabled': True,
        'activation_pct': 0.015,  # Activate after 1.5% profit
        'trail_pct': 0.01,  # Trail by 1%
    }
}

# Technical Analysis Parameters
INDICATORS = {
    'sma_periods': [20, 50, 200],
    'ema_periods': [9, 21, 50],
    'rsi_period': 14,
    'macd': {'fast': 12, 'slow': 26, 'signal': 9},
    'bollinger': {'period': 20, 'std': 2},
    'stochastic': {'k': 14, 'd': 3, 'smooth': 3},
    'atr_period': 14,
    'volume_sma': 20,
}

# Stock Sectors (IDX)
SECTORS = {
    'IDXINFRA': 'Infrastruktur',
    'IDXFINANCE': 'Keuangan',
    'IDXBASIC': 'Industri Dasar',
    'IDXCONSUMER': 'Konsumer',
    'IDXENERGY': 'Energi',
    'IDXHEALTH': 'Kesehatan',
    'IDXINDUSTRY': 'Industri',
    'IDXPROPERT': 'Properti',
    'IDXTECHNO': 'Teknologi',
    'IDXTRANS': 'Transportasi',
}

# Popular Indexes
INDEXES = {
    'LQ45': 'LQ45 - 45 Saham Paling Likuid',
    'IDX30': 'IDX30 - 30 Saham Blue Chip',
    'KOMPAS100': 'Kompas 100',
    'IDXHIDIV20': 'High Dividend 20',
    'ISSI': 'Indeks Saham Syariah Indonesia',
}

# Data Update Intervals (in seconds)
UPDATE_INTERVALS = {
    'realtime': 60,  # 1 minute
    'intraday': 300,  # 5 minutes
    'daily': 3600,  # 1 hour
}

# Flask Configuration
class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'saham-trading-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    
    # Session Configuration
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = 'Lax'
    
    # Flask-Mail Configuration
    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'True').lower() in ('true', '1', 'yes')
    MAIL_USE_SSL = os.getenv('MAIL_USE_SSL', 'False').lower() in ('true', '1', 'yes')
    MAIL_USERNAME = os.getenv('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', MAIL_USERNAME)
    
    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', '')
    GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET', '')
    
    # Proxy Configuration
    PROXY_ENABLED = os.getenv('PROXY_ENABLED', 'false').lower() in ('true', '1', 'yes')
    PROXY_LIST_FILE = os.getenv('PROXY_LIST_FILE', 'proxies.txt')
    PROXY_ROTATION_STRATEGY = os.getenv('PROXY_ROTATION_STRATEGY', 'round_robin')
    PROXY_MAX_RETRIES = int(os.getenv('PROXY_MAX_RETRIES', 3))
    PROXY_TIMEOUT = int(os.getenv('PROXY_TIMEOUT', 10))
    PROXY_SERVICE_URL = os.getenv('PROXY_SERVICE_URL', '')
    PROXY_SERVICE_API_KEY = os.getenv('PROXY_SERVICE_API_KEY', '')
    
    # Scraping Configuration
    SCRAPING_ENABLED = os.getenv('SCRAPING_ENABLED', 'false').lower() == 'true'
    SCRAPING_CACHE_TTL = int(os.getenv('SCRAPING_CACHE_TTL', '60'))
    SCRAPING_RATE_LIMIT = int(os.getenv('SCRAPING_RATE_LIMIT', '10'))
    
    # OpenRouter AI Configuration
    OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
    OPENROUTER_DEFAULT_MODEL = os.getenv('OPENROUTER_DEFAULT_MODEL', 'google/gemini-flash-1.5:free')
    OPENROUTER_SITE_URL = os.getenv('OPENROUTER_SITE_URL', 'http://localhost:5000')
    OPENROUTER_APP_NAME = os.getenv('OPENROUTER_APP_NAME', 'IDX Trading System')
    
    # Pakasir Payment Gateway
    PAKASIR_API_KEY = os.getenv('PAKASIR_API_KEY')
    PAKASIR_SLUG = os.getenv('PAKASIR_SLUG')
    PAKASIR_WEBHOOK_SECRET = os.getenv('PAKASIR_WEBHOOK_SECRET')
