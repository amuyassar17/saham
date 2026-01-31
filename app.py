"""
Indonesian Stock Trading System - Flask Application
"""
from flask import Flask, render_template, jsonify, request, redirect, url_for
from flask.json.provider import DefaultJSONProvider
from flask_migrate import Migrate
from flask_login import LoginManager, login_required, current_user
from flask_mail import Mail
from authlib.integrations.flask_client import OAuth
from datetime import datetime, timedelta
import os
import sys
import numpy as np
import pandas as pd

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from models import db, bcrypt, User, Stock, StockPrice, TradingSignal, StockIndex, Watchlist, Portfolio, Transaction
from data.yahoo_fetcher import yahoo_fetcher, fetch_stocks
from data.idx_scraper import idx_scraper, get_lq45_stocks, get_idx30_stocks
from data.live_scraper import get_live_scraper, get_live_price, get_live_prices
from analysis.indicators import TechnicalAnalyzer
from analysis.signals import SignalGenerator
from analysis.screener import StockScreener
from analysis.fundamentals import FundamentalAnalyzer, get_fundamental_analysis, screen_by_fundamentals

# Initialize extensions
login_manager = LoginManager()
mail = Mail()
oauth = OAuth()


def get_all_stocks_from_db(limit=None):
    """Get all stock symbols from database for screening"""
    query = Stock.query.filter_by(is_active=True).order_by(Stock.symbol)
    if limit:
        query = query.limit(limit)
    return [s.symbol for s in query.all()]


def get_stocks_by_sector_from_db(sector_name, limit=None):
    """Get stock symbols from a specific sector"""
    query = Stock.query.filter_by(sector=sector_name, is_active=True).order_by(Stock.symbol)
    if limit:
        query = query.limit(limit)
    return [s.symbol for s in query.all()]


class NumpyJSONProvider(DefaultJSONProvider):
    """Custom JSON provider that handles numpy types"""
    
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, np.bool_):
            return bool(obj)
        return super().default(obj)


def sanitize_for_json(obj):
    """Recursively convert numpy types to Python native types and handle NaN/Inf"""
    import math
    
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        val = float(obj)
        # Handle NaN and Infinity - not valid in JSON
        if math.isnan(val) or math.isinf(val):
            return None
        return val
    elif isinstance(obj, float):
        # Handle Python float NaN and Infinity
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return [sanitize_for_json(x) for x in obj.tolist()]
    elif isinstance(obj, datetime):
        return obj.isoformat()
    return obj


def create_app():
    """Application factory"""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.json_provider_class = NumpyJSONProvider
    app.json = NumpyJSONProvider(app)
    
    # Initialize extensions
    db.init_app(app)
    bcrypt.init_app(app)
    migrate = Migrate(app, db)
    
    # Flask-Login setup
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Silakan login untuk mengakses halaman ini'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    @login_manager.unauthorized_handler
    def unauthorized():
        """Return JSON for API requests, redirect for web requests"""
        if request.path.startswith('/api/'):
            from flask import jsonify
            return jsonify({'error': 'Unauthorized - Please login first'}), 401
        return redirect(url_for('auth.login', next=request.url))
    
    # Flask-Mail setup
    mail.init_app(app)
    
    # OAuth setup (Google)
    oauth.init_app(app)
    oauth.register(
        name='google',
        client_id=app.config.get('GOOGLE_CLIENT_ID'),
        client_secret=app.config.get('GOOGLE_CLIENT_SECRET'),
        server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
        client_kwargs={'scope': 'openid email profile'},
    )
    
    # Register auth blueprint
    from auth import auth_bp
    app.register_blueprint(auth_bp)
    
    # Create tables
    with app.app_context():
        db.create_all()
    
    return app


app = create_app()


# ============================================
# API Routes
# ============================================

@app.route('/api/market-status')
def api_market_status():
    """Get current market status"""
    from datetime import datetime, time
    import pytz
    
    # Jakarta timezone (WIB = UTC+7)
    try:
        jakarta_tz = pytz.timezone('Asia/Jakarta')
        now = datetime.now(jakarta_tz)
    except:
        # Fallback if pytz not available
        from datetime import timedelta
        now = datetime.utcnow() + timedelta(hours=7)
    
    current_time = now.time()
    weekday = now.weekday()  # 0=Monday, 6=Sunday
    
    # Market hours
    market_open = time(9, 0)
    market_close = time(16, 0)  # Actually closes 15:00 regular, 16:00 pre-closing
    pre_open = time(8, 45)
    
    # Weekend check
    if weekday >= 5:  # Saturday or Sunday
        status = 'closed'
        message = 'Pasar tutup (Weekend)'
        next_open = 'Senin 09:00 WIB'
    elif current_time < pre_open:
        status = 'pre-market'
        message = f'Pasar belum buka. Buka pukul 09:00 WIB'
        next_open = '09:00 WIB'
    elif current_time >= pre_open and current_time < market_open:
        status = 'pre-open'
        message = 'Pre-opening session'
        next_open = '09:00 WIB'
    elif current_time >= market_open and current_time < market_close:
        status = 'open'
        message = 'Pasar sedang buka'
        next_open = None
    else:
        status = 'closed'
        message = 'Pasar sudah tutup hari ini'
        next_open = 'Besok 09:00 WIB'
    
    return jsonify({
        'status': status,
        'message': message,
        'next_open': next_open,
        'current_time': now.strftime('%H:%M WIB'),
        'is_trading_hours': status == 'open'
    })


# ============================================
# Live Stock Data API (IDX with Proxy Support)
# ============================================

@app.route('/api/live/price/<symbol>')
def api_live_price(symbol):
    """Get live price for a single stock from IDX"""
    try:
        use_proxy = Config.PROXY_ENABLED
        scraper = get_live_scraper(
            use_proxy=use_proxy,
            proxy_file=Config.PROXY_LIST_FILE,
            cache_ttl=Config.SCRAPING_CACHE_TTL
        )
        
        data = scraper.get_live_price(symbol.upper())
        
        if data is None:
            # Fallback to Yahoo Finance
            yahoo_data = yahoo_fetcher.fetch_realtime(symbol)
            if yahoo_data:
                yahoo_data['source'] = 'Yahoo Finance (Fallback)'
                return jsonify(sanitize_for_json(yahoo_data))
            return jsonify({'error': 'Stock not found'}), 404
        
        return jsonify(sanitize_for_json(data))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/live/multiple')
def api_live_multiple():
    """Get live prices for multiple stocks"""
    try:
        # Get symbols from query param (comma-separated)
        symbols_str = request.args.get('symbols', '')
        if not symbols_str:
            return jsonify({'error': 'No symbols provided'}), 400
        
        symbols = [s.strip().upper() for s in symbols_str.split(',')]
        
        use_proxy = Config.PROXY_ENABLED
        scraper = get_live_scraper(
            use_proxy=use_proxy,
            proxy_file=Config.PROXY_LIST_FILE,
            cache_ttl=Config.SCRAPING_CACHE_TTL
        )
        
        data = scraper.get_live_prices_multiple(symbols)
        
        return jsonify(sanitize_for_json({
            'stocks': data,
            'total': len(data),
            'requested': len(symbols),
            'timestamp': datetime.now().isoformat()
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/live/trading-summary')
def api_live_trading_summary():
    """Get overall market trading summary from IDX"""
    try:
        use_proxy = Config.PROXY_ENABLED
        scraper = get_live_scraper(
            use_proxy=use_proxy,
            proxy_file=Config.PROXY_LIST_FILE,
            cache_ttl=Config.SCRAPING_CACHE_TTL
        )
        
        data = scraper.get_trading_summary()
        
        if data is None:
            return jsonify({'error': 'Unable to fetch trading summary'}), 500
        
        return jsonify(sanitize_for_json(data))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/live/gainers-losers')
def api_live_gainers_losers():
    """Get top gainers and losers from IDX live data"""
    try:
        limit = int(request.args.get('limit', 10))
        
        use_proxy = Config.PROXY_ENABLED
        scraper = get_live_scraper(
            use_proxy=use_proxy,
            proxy_file=Config.PROXY_LIST_FILE,
            cache_ttl=Config.SCRAPING_CACHE_TTL
        )
        
        data = scraper.get_top_gainers_losers(limit=limit)
        
        return jsonify(sanitize_for_json(data))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/proxy/status')
def api_proxy_status():
    """Get proxy pool status and statistics"""
    try:
        if not Config.PROXY_ENABLED:
            return jsonify({
                'enabled': False,
                'message': 'Proxy is disabled'
            })
        
        from utils.proxy_manager import get_proxy_manager
        
        proxy_manager = get_proxy_manager(
            proxy_file=Config.PROXY_LIST_FILE,
            rotation_strategy=Config.PROXY_ROTATION_STRATEGY,
            max_retries=Config.PROXY_MAX_RETRIES,
            timeout=Config.PROXY_TIMEOUT
        )
        
        stats = proxy_manager.get_stats()
        
        return jsonify(sanitize_for_json({
            'enabled': True,
            **stats,
            'timestamp': datetime.now().isoformat()
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scraper/cache/clear', methods=['POST'])
def api_clear_cache():
    """Clear scraper cache"""
    try:
        scraper = get_live_scraper()
        scraper.clear_cache()
        
        return jsonify({
            'success': True,
            'message': 'Cache cleared successfully'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scraper/cache/stats')
def api_cache_stats():
    """Get cache statistics"""
    try:
        scraper = get_live_scraper()
        stats = scraper.get_cache_stats()
        
        return jsonify(sanitize_for_json(stats))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Stock Summary API (Yahoo Finance - No Login Required)
# ============================================

@app.route('/api/stock-summary/<symbol>')
@login_required
def api_stock_summary(symbol):
    """Get stock summary from Yahoo Finance"""
    try:
        from data.stock_summary import get_stock_summary
        data = get_stock_summary(symbol.upper())
        return jsonify(sanitize_for_json(data))
    except Exception as e:
        return jsonify({'error': str(e), 'symbol': symbol}), 500

@app.route('/api/stocks')
def api_stocks():
    """Get list of all stocks from database"""
    stocks = Stock.query.filter_by(is_active=True).order_by(Stock.symbol).all()
    stock_list = [{'symbol': s.symbol, 'name': s.name, 'sector': s.sector} for s in stocks]
    return jsonify(sanitize_for_json({'stocks': stock_list, 'total': len(stock_list)}))


@app.route('/api/stocks/search')
def api_stocks_search():
    """Search stocks for autocomplete"""
    query = request.args.get('q', '').upper()
    if len(query) < 1:
        return jsonify({'stocks': []})
    
    stocks = Stock.query.filter(
        db.or_(
            Stock.symbol.contains(query),
            Stock.name.ilike(f'%{query}%')
        ),
        Stock.is_active == True
    ).limit(10).all()
    
    stock_list = [{'symbol': s.symbol, 'name': s.name, 'sector': s.sector} for s in stocks]
    return jsonify(sanitize_for_json({'stocks': stock_list}))


@app.route('/api/stocks/<symbol>')
def api_stock_detail(symbol):
    """Get stock details with latest price and indicators"""
    try:
        # Get period from query params (default 1mo)
        period = request.args.get('period', '1mo')
        valid_periods = ['5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', 'max']
        if period not in valid_periods:
            period = '1mo'
        
        # Fetch historical data
        df = yahoo_fetcher.fetch_historical(symbol, period=period)
        
        if df is None or df.empty:
            return jsonify({'error': 'Stock not found'}), 404
        
        # Calculate indicators
        analyzer = TechnicalAnalyzer(df)
        analyzer.calculate_all()
        
        # Get signals
        latest = analyzer.df.iloc[-1]
        signals = analyzer.get_latest_signals()
        
        # Get entry/TP/SL
        entry_tp_sl = analyzer.calculate_entry_tp_sl()
        
        # Add VWAP data
        entry_tp_sl['vwap'] = {
            'vwap': float(latest.get('vwap', 0)) if pd.notna(latest.get('vwap')) else None,
            'vwap_deviation': float(latest.get('vwap_deviation', 0)) if pd.notna(latest.get('vwap_deviation')) else None,
            'price_vs_vwap': 'above' if latest['close'] > latest.get('vwap', latest['close']) else 'below',
        }
        
        # Add trailing stop data
        from config import DAY_TRADING_CONFIG
        trailing_config = DAY_TRADING_CONFIG.get('trailing_stop', {})
        if trailing_config.get('enabled'):
            entry_price = entry_tp_sl.get('entry_price', latest['close'])
            activation_pct = trailing_config.get('activation_pct', 0.02)
            trail_pct = trailing_config.get('trail_pct', 0.015)
            
            entry_tp_sl['trailing_stop_enabled'] = True
            entry_tp_sl['trailing_activation_pct'] = activation_pct * 100
            entry_tp_sl['trailing_trail_pct'] = trail_pct * 100
            entry_tp_sl['trailing_activation_price'] = round(entry_price * (1 + activation_pct), 0)
            
            # Calculate trailing levels
            trailing_levels = []
            for profit_pct in [0.03, 0.05, 0.08, 0.10, 0.15]:
                if profit_pct >= activation_pct:
                    price_at_level = entry_price * (1 + profit_pct)
                    trail_stop = price_at_level * (1 - trail_pct)
                    locked_profit = ((trail_stop - entry_price) / entry_price) * 100
                    trailing_levels.append({
                        'profit_pct': profit_pct * 100,
                        'trail_stop': round(trail_stop, 0),
                        'locked_profit_pct': round(locked_profit, 1),
                    })
            entry_tp_sl['trailing_levels'] = trailing_levels
        
        # Return more historical data based on period
        hist_count = {
            '5d': 5,
            '1mo': 30,
            '3mo': 90,
            '6mo': 180,
            '1y': 252,
            '2y': 504,
        }.get(period, 30)
        
        return jsonify(sanitize_for_json({
            'symbol': symbol.upper(),
            'period': period,
            'price': {
                'open': float(latest['open']),
                'high': float(latest['high']),
                'low': float(latest['low']),
                'close': float(latest['close']),
                'volume': int(latest['volume']),
            },
            'signals': signals,
            'entry_tp_sl': entry_tp_sl,
            'historical': analyzer.df.tail(hist_count).to_dict(orient='records'),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/recommendations/day-trading')
def api_day_trading():
    """Get day trading recommendations (top 3) - screens ALL stocks with live data"""
    try:
        # Get ALL stocks from database for comprehensive screening
        symbols = get_all_stocks_from_db()  # All 764+ stocks
        
        # Fetch LIVE data from Yahoo Finance
        stocks_data = fetch_stocks(symbols, period='1mo')
        
        # Screen for day trading
        screener = StockScreener()
        recommendations = screener.screen_for_day_trading(stocks_data, max_results=3)
        
        return jsonify(sanitize_for_json({
            'strategy': 'day_trading',
            'recommendations': recommendations,
            'total': len(recommendations),
            'stocks_scanned': len(symbols),
            'generated_at': datetime.now().isoformat(),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/recommendations/swing')
def api_swing_trading():
    """Get swing trading recommendations from all stocks"""
    try:
        lq45 = get_lq45_stocks()
        all_stocks = get_all_stocks_from_db(limit=200)
        symbols = list(dict.fromkeys(lq45 + all_stocks))
        stocks_data = fetch_stocks(symbols, period='3mo')
        
        screener = StockScreener()
        recommendations = screener.screen_for_swing_trading(stocks_data, max_results=5)
        
        return jsonify(sanitize_for_json({
            'strategy': 'swing',
            'recommendations': recommendations,
            'total': len(recommendations),
            'generated_at': datetime.now().isoformat(),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/recommendations/overnight')
def api_overnight():
    """Get overnight trading recommendations - supports safe and aggressive modes"""
    try:
        from analysis.gorengan_analyzer import GorenganAnalyzer
        
        mode = request.args.get('mode', 'all')  # 'safe', 'aggressive', or 'all'
        
        # Get ALL stocks from database
        symbols = get_all_stocks_from_db()
        
        # Fetch LIVE data from Yahoo Finance
        stocks_data = fetch_stocks(symbols, period='1mo')
        
        screener = StockScreener()
        
        # Get safe overnight (conservative)
        safe_recommendations = []
        if mode in ['safe', 'all']:
            safe_recs = screener.screen_for_overnight(stocks_data, max_results=10)
            for rec in safe_recs:
                rec['mode'] = 'safe'
                rec['mode_label'] = '🛡️ Safe'
            safe_recommendations = safe_recs
        
        # Get aggressive overnight (top gainers)
        aggressive_recommendations = []
        if mode in ['aggressive', 'all']:
            aggressive_recs = screener.screen_for_aggressive_overnight(stocks_data, max_results=10)
            aggressive_recommendations = aggressive_recs
        
        # Enhance with gorengan analysis
        all_recommendations = safe_recommendations + aggressive_recommendations
        enhanced = []
        
        for rec in all_recommendations:
            symbol = rec['symbol']
            if symbol in stocks_data and not stocks_data[symbol].empty:
                try:
                    analyzer = GorenganAnalyzer(stocks_data[symbol], symbol)
                    analysis = analyzer.analyze()
                    rec['is_gorengan'] = analysis.is_gorengan
                    rec['gorengan_score'] = analysis.gorengan_score
                    rec['risk_level'] = analysis.risk_level.value
                    rec['pump_phase'] = analysis.pump_phase.value if analysis.pump_phase else None
                except Exception:
                    rec['is_gorengan'] = False
            enhanced.append(rec)
        
        return jsonify(sanitize_for_json({
            'strategy': 'overnight',
            'mode': mode,
            'safe_recommendations': [r for r in enhanced if r.get('mode') == 'safe'],
            'aggressive_recommendations': [r for r in enhanced if r.get('mode') == 'aggressive'],
            'recommendations': enhanced,
            'safe_count': len(safe_recommendations),
            'aggressive_count': len(aggressive_recommendations),
            'total': len(enhanced),
            'stocks_scanned': len(symbols),
            'generated_at': datetime.now().isoformat(),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/screener/breakout')
def api_breakout():
    """Get breakout stocks from all stocks"""
    try:
        lq45 = get_lq45_stocks()
        all_stocks = get_all_stocks_from_db(limit=200)
        symbols = list(dict.fromkeys(lq45 + all_stocks))
        stocks_data = fetch_stocks(symbols, period='1mo')
        
        screener = StockScreener()
        breakouts = screener.screen_breakout(stocks_data, max_results=10)
        
        return jsonify(sanitize_for_json({
            'type': 'breakout',
            'stocks': breakouts,
            'total': len(breakouts),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/screener/oversold')
def api_oversold():
    """Get oversold bounce candidates from all stocks"""
    try:
        lq45 = get_lq45_stocks()
        all_stocks = get_all_stocks_from_db(limit=200)
        symbols = list(dict.fromkeys(lq45 + all_stocks))
        stocks_data = fetch_stocks(symbols, period='1mo')
        
        screener = StockScreener()
        oversold = screener.screen_oversold_bounce(stocks_data, max_results=10)
        
        return jsonify(sanitize_for_json({
            'type': 'oversold_bounce',
            'stocks': oversold,
            'total': len(oversold),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/screener/volume')
def api_high_volume():
    """Get high volume stocks from all stocks"""
    try:
        lq45 = get_lq45_stocks()
        all_stocks = get_all_stocks_from_db(limit=200)
        symbols = list(dict.fromkeys(lq45 + all_stocks))
        stocks_data = fetch_stocks(symbols, period='5d')
        
        screener = StockScreener()
        high_volume = screener.get_high_volume_stocks(stocks_data, min_ratio=1.5, max_results=10)
        
        return jsonify(sanitize_for_json({
            'type': 'high_volume',
            'stocks': high_volume,
            'total': len(high_volume),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/screener/gorengan')
def api_gorengan():
    """
    Screen for 'gorengan' stocks - high volatility penny stocks
    Enhanced with pump detection, risk scoring, and entry timing
    WARNING: High risk, high reward stocks
    """
    try:
        from analysis.gorengan_analyzer import GorenganAnalyzer, analyze_gorengan
        
        # Get ALL stocks - gorengan bisa dari mana saja
        symbols = get_all_stocks_from_db()
        stocks_data = fetch_stocks(symbols, period='1mo')
        
        screener = StockScreener()
        gorengan_list = screener.screen_for_gorengan(stocks_data, max_results=15)
        
        # Enhance each gorengan with advanced analysis
        enhanced_gorengan = []
        for g in gorengan_list:
            symbol = g['symbol']
            if symbol in stocks_data and not stocks_data[symbol].empty:
                try:
                    analysis = analyze_gorengan(stocks_data[symbol], symbol)
                    g['advanced_analysis'] = {
                        'gorengan_score': analysis['analysis']['gorengan_score'],
                        'risk_score': analysis['analysis']['risk_score'],
                        'risk_level': analysis['analysis']['risk_level'],
                        'pump_phase': analysis['analysis']['pump_phase'],
                        'entry_timing': analysis['analysis']['entry_timing'],
                        'signals': analysis['analysis']['signals'][:3],  # Top 3 signals
                        'warnings': analysis['analysis']['warnings'][:2],  # Top 2 warnings
                    }
                    g['entry_recommendation'] = analysis['entry_recommendation']
                    g['unusual_activity'] = analysis['unusual_activity']
                except Exception:
                    g['advanced_analysis'] = None
            enhanced_gorengan.append(g)
        
        return jsonify(sanitize_for_json({
            'type': 'gorengan',
            'warning': '⚠️ PERINGATAN: Saham gorengan sangat berisiko! Hanya untuk trader berpengalaman.',
            'stocks': enhanced_gorengan,
            'total': len(enhanced_gorengan),
            'criteria': {
                'price_range': 'Rp50 - Rp2,000',
                'volatility': 'ATR > 5%',
                'volume_spike': '> 3x rata-rata',
            },
            'phases': {
                'accumulation': 'Fase tenang sebelum pump',
                'early_pump': 'Mulai bergerak - Entry terbaik',
                'mid_pump': 'Momentum kuat - Entry berisiko',
                'late_pump': 'Mendekati puncak - Hindari entry',
                'distribution': 'Smart money keluar - Jangan beli',
                'dump': 'Harga jatuh - Jangan sentuh'
            },
            'generated_at': datetime.now().isoformat(),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/gorengan/analysis/<symbol>')
def api_gorengan_analysis(symbol):
    """
    Get detailed gorengan analysis for a specific symbol
    """
    try:
        from analysis.gorengan_analyzer import analyze_gorengan
        
        df = yahoo_fetcher.get_stock_data(f"{symbol}.JK", period='3mo')
        if df is None or df.empty:
            return jsonify({'error': f'No data available for {symbol}'}), 404
        
        analysis = analyze_gorengan(df, symbol.upper())
        
        return jsonify(sanitize_for_json(analysis))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/gorengan/unusual-activity')
def api_unusual_activity():
    """
    Scan for stocks showing unusual activity that might become gorengan
    """
    try:
        from analysis.gorengan_analyzer import GorenganAnalyzer
        
        # Get all stocks
        symbols = get_all_stocks_from_db(limit=300)
        stocks_data = fetch_stocks(symbols, period='1mo')
        
        unusual_stocks = []
        
        for symbol, df in stocks_data.items():
            if df is None or df.empty or len(df) < 20:
                continue
            
            try:
                analyzer = GorenganAnalyzer(df, symbol)
                unusual = analyzer.detect_unusual_activity()
                
                if unusual.get('has_unusual_activity'):
                    latest = df.iloc[-1]
                    unusual_stocks.append({
                        'symbol': symbol,
                        'price': float(latest['close']),
                        'unusual_score': unusual['unusual_score'],
                        'signals': unusual['signals'],
                        'recommendation': unusual['recommendation'],
                    })
            except Exception:
                continue
        
        # Sort by unusual score
        unusual_stocks.sort(key=lambda x: x['unusual_score'], reverse=True)
        
        return jsonify(sanitize_for_json({
            'title': 'Unusual Activity Scanner',
            'description': 'Saham yang menunjukkan aktivitas tidak biasa',
            'stocks': unusual_stocks[:15],
            'total': len(unusual_stocks),
            'generated_at': datetime.now().isoformat(),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/market/gainers-losers')
def api_gainers_losers():
    """Get top gainers and losers from all stocks"""
    try:
        lq45 = get_lq45_stocks()
        all_stocks = get_all_stocks_from_db(limit=200)
        symbols = list(dict.fromkeys(lq45 + all_stocks))
        stocks_data = fetch_stocks(symbols, period='5d')
        
        screener = StockScreener()
        result = screener.get_top_gainers_losers(stocks_data, top_n=10)
        
        return jsonify(sanitize_for_json(result))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/indexes')
def api_indexes():
    """Get available indexes"""
    from config import INDEXES
    return jsonify(INDEXES)


@app.route('/api/sectors')
def api_sectors():
    """Get available sectors from database"""
    sectors = db.session.query(Stock.sector).distinct().order_by(Stock.sector).all()
    sector_list = {s[0]: s[0] for s in sectors if s[0]}
    return jsonify(sector_list)


@app.route('/api/sector/<sector_name>/stocks')
def api_sector_stocks(sector_name):
    """Get stocks in a sector from database"""
    stocks = Stock.query.filter_by(sector=sector_name, is_active=True).order_by(Stock.symbol).all()
    stock_list = [{'symbol': s.symbol, 'name': s.name, 'sector': s.sector} for s in stocks]
    return jsonify(sanitize_for_json({'sector': sector_name, 'stocks': stock_list, 'total': len(stock_list)}))


@app.route('/api/index/<index_name>/stocks')
def api_index_stocks(index_name):
    """Get stocks in an index from database"""
    index_entries = StockIndex.query.filter_by(index_name=index_name.upper(), is_current=True).all()
    stock_ids = [e.stock_id for e in index_entries]
    stocks = Stock.query.filter(Stock.id.in_(stock_ids)).order_by(Stock.symbol).all()
    stock_list = [{'symbol': s.symbol, 'name': s.name, 'sector': s.sector} for s in stocks]
    return jsonify(sanitize_for_json({'index': index_name, 'stocks': stock_list, 'total': len(stock_list)}))


@app.route('/api/fundamentals/<symbol>')
def api_fundamentals(symbol):
    """Get fundamental analysis for a stock"""
    try:
        analysis = get_fundamental_analysis(symbol)
        return jsonify(sanitize_for_json(analysis))
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/screener/value')
def api_value_stocks():
    """Screen for value stocks based on fundamentals"""
    try:
        # Get criteria from query params
        max_pe = float(request.args.get('max_pe', 15))
        max_pb = float(request.args.get('max_pb', 1.5))
        min_roe = float(request.args.get('min_roe', 10))
        min_dividend = float(request.args.get('min_dividend', 2))
        max_debt = float(request.args.get('max_debt', 100))
        
        criteria = {
            'max_pe': max_pe,
            'max_pb': max_pb,
            'min_roe': min_roe,
            'min_dividend_yield': min_dividend,
            'max_debt_to_equity': max_debt,
        }
        
        # Get all stocks from database
        symbols = get_all_stocks_from_db(limit=100)  # Limit for performance
        
        # Screen by fundamentals
        results = screen_by_fundamentals(symbols, criteria)
        
        return jsonify(sanitize_for_json({
            'type': 'value_stocks',
            'criteria': criteria,
            'stocks': results[:20],  # Top 20
            'total': len(results),
            'stocks_scanned': len(symbols),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/screener/dividend')
def api_dividend_stocks():
    """Screen for high dividend yield stocks"""
    try:
        min_yield = float(request.args.get('min_yield', 3))
        
        # Get all stocks from database
        symbols = get_all_stocks_from_db(limit=100)
        
        criteria = {
            'min_dividend_yield': min_yield,
        }
        
        results = screen_by_fundamentals(symbols, criteria)
        
        return jsonify(sanitize_for_json({
            'type': 'dividend_stocks',
            'min_yield': min_yield,
            'stocks': results[:20],
            'total': len(results),
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Enhanced Market Status & Global Markets API
# ============================================

@app.route('/api/market/status/detailed')
def api_market_status_detailed():
    """Get detailed market status with trading hours"""
    try:
        from utils.market_hours import get_market_status, get_session_info, should_generate_signal
        
        status = get_market_status()
        sessions = get_session_info()
        should_signal, signal_reason = should_generate_signal()
        
        return jsonify(sanitize_for_json({
            **status,
            'sessions': sessions,
            'should_generate_signal': should_signal,
            'signal_reason': signal_reason,
        }))
        
    except ImportError:
        return jsonify({'error': 'Market hours module not available'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/market/global')
def api_global_markets():
    """Get global market indices data"""
    try:
        from data.global_markets import get_global_indices, calculate_global_sentiment
        
        indices = get_global_indices()
        sentiment = calculate_global_sentiment()
        
        return jsonify(sanitize_for_json({
            'indices': indices,
            'sentiment': sentiment,
            'timestamp': datetime.now().isoformat(),
        }))
        
    except ImportError:
        return jsonify({'error': 'Global markets module not available'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/market/sentiment')
def api_global_sentiment():
    """Get global market sentiment score"""
    try:
        from data.global_markets import calculate_global_sentiment, get_sentiment_adjustment
        
        sentiment = calculate_global_sentiment()
        
        # Get adjustments for each strategy
        adjustments = {
            'day_trading': get_sentiment_adjustment('day_trading'),
            'swing': get_sentiment_adjustment('swing'),
            'overnight': get_sentiment_adjustment('overnight'),
        }
        
        return jsonify(sanitize_for_json({
            'sentiment': sentiment,
            'strategy_adjustments': adjustments,
        }))
        
    except ImportError:
        return jsonify({'error': 'Global markets module not available'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/market/overnight-outlook')
def api_overnight_outlook():
    """Get overnight trading outlook based on US markets"""
    try:
        from data.global_markets import get_overnight_sentiment
        
        outlook = get_overnight_sentiment()
        
        return jsonify(sanitize_for_json(outlook))
        
    except ImportError:
        return jsonify({'error': 'Global markets module not available'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Performance & Backtest API
# ============================================

@app.route('/api/performance/stats')
def api_performance_stats():
    """Get signal performance statistics"""
    try:
        from analysis.backtest import get_strategy_stats, get_win_rate_display
        
        # Get overall stats
        overall = get_strategy_stats()
        
        # Get display data for each strategy
        strategies = {
            'day_trading': get_win_rate_display('day_trading'),
            'swing': get_win_rate_display('swing'),
            'overnight': get_win_rate_display('overnight'),
        }
        
        return jsonify(sanitize_for_json({
            'overall': overall,
            'by_strategy': strategies,
            'timestamp': datetime.now().isoformat(),
        }))
        
    except ImportError:
        return jsonify({'error': 'Backtest module not available', 'message': 'Run migrations first'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/performance/history')
def api_signal_history():
    """Get recent signal history with results"""
    try:
        from analysis.backtest import SignalTracker
        
        strategy = request.args.get('strategy')
        limit = int(request.args.get('limit', 20))
        
        signals = SignalTracker.get_recent_signals(strategy=strategy, limit=limit)
        
        return jsonify(sanitize_for_json({
            'signals': signals,
            'total': len(signals),
            'strategy_filter': strategy,
        }))
        
    except ImportError:
        return jsonify({'error': 'Backtest module not available'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Watchlist API
# ============================================

@app.route('/api/watchlist')
@login_required
def api_get_watchlist():
    """Get user's watchlist with real-time prices"""
    watchlist = Watchlist.query.filter_by(user_id=current_user.id).all()
    
    result = []
    for item in watchlist:
        # Get current price
        try:
            df = yahoo_fetcher.fetch_historical(item.stock.symbol, period='5d')
            if df is not None and not df.empty:
                latest = df.iloc[-1]
                current_price = float(latest['close'])
                prev_close = float(df.iloc[-2]['close']) if len(df) > 1 else current_price
                change = current_price - prev_close
                change_pct = (change / prev_close * 100) if prev_close else 0
            else:
                current_price = 0
                change = 0
                change_pct = 0
        except:
            current_price = 0
            change = 0
            change_pct = 0
        
        result.append({
            'id': item.id,
            'symbol': item.stock.symbol,
            'name': item.stock.name,
            'notes': item.notes,
            'target_buy': item.target_buy,
            'target_sell': item.target_sell,
            'current_price': current_price,
            'change': change,
            'change_pct': change_pct,
            'created_at': item.created_at.isoformat() if item.created_at else None,
        })
    
    return jsonify(sanitize_for_json({'watchlist': result, 'total': len(result)}))


@app.route('/api/watchlist', methods=['POST'])
@login_required
def api_add_watchlist():
    """Add stock to watchlist"""
    data = request.get_json()
    symbol = data.get('symbol', '').upper()
    
    stock = Stock.query.filter_by(symbol=symbol).first()
    if not stock:
        return jsonify({'error': 'Saham tidak ditemukan'}), 404
    
    # Check if already in watchlist
    existing = Watchlist.query.filter_by(user_id=current_user.id, stock_id=stock.id).first()
    if existing:
        return jsonify({'error': 'Saham sudah ada di watchlist'}), 400
    
    watchlist = Watchlist(
        user_id=current_user.id,
        stock_id=stock.id,
        notes=data.get('notes', ''),
        target_buy=data.get('target_buy'),
        target_sell=data.get('target_sell'),
    )
    db.session.add(watchlist)
    db.session.commit()
    
    return jsonify({'success': True, 'id': watchlist.id, 'message': f'{symbol} ditambahkan ke watchlist'})


@app.route('/api/watchlist/<int:id>', methods=['PUT'])
@login_required
def api_update_watchlist(id):
    """Update watchlist item"""
    item = Watchlist.query.filter_by(id=id, user_id=current_user.id).first()
    if not item:
        return jsonify({'error': 'Item tidak ditemukan'}), 404
    
    data = request.get_json()
    if 'notes' in data:
        item.notes = data['notes']
    if 'target_buy' in data:
        item.target_buy = data['target_buy']
    if 'target_sell' in data:
        item.target_sell = data['target_sell']
    
    db.session.commit()
    return jsonify({'success': True, 'message': 'Watchlist diupdate'})


@app.route('/api/watchlist/<int:id>', methods=['DELETE'])
@login_required
def api_delete_watchlist(id):
    """Remove stock from watchlist"""
    item = Watchlist.query.filter_by(id=id, user_id=current_user.id).first()
    if not item:
        return jsonify({'error': 'Item tidak ditemukan'}), 404
    
    symbol = item.stock.symbol
    db.session.delete(item)
    db.session.commit()
    
    return jsonify({'success': True, 'message': f'{symbol} dihapus dari watchlist'})


# ============================================
# Portfolio API
# ============================================

@app.route('/api/portfolio')
@login_required
def api_get_portfolio():
    """Get user's portfolio with real-time values"""
    portfolios = Portfolio.query.filter_by(user_id=current_user.id).filter(Portfolio.total_shares > 0).all()
    
    result = []
    total_invested = 0
    total_current_value = 0
    total_unrealized_pnl = 0
    
    for p in portfolios:
        # Get current price
        try:
            df = yahoo_fetcher.fetch_historical(p.stock.symbol, period='5d')
            if df is not None and not df.empty:
                current_price = float(df.iloc[-1]['close'])
            else:
                current_price = p.avg_buy_price
        except:
            current_price = p.avg_buy_price
        
        current_value = p.total_shares * current_price
        unrealized_pnl = current_value - p.total_invested
        unrealized_pnl_pct = (unrealized_pnl / p.total_invested * 100) if p.total_invested else 0
        
        total_invested += p.total_invested
        total_current_value += current_value
        total_unrealized_pnl += unrealized_pnl
        
        result.append({
            'id': p.id,
            'symbol': p.stock.symbol,
            'name': p.stock.name,
            'total_shares': p.total_shares,
            'total_lots': p.total_shares // 100,
            'avg_buy_price': p.avg_buy_price,
            'total_invested': p.total_invested,
            'current_price': current_price,
            'current_value': current_value,
            'unrealized_pnl': unrealized_pnl,
            'unrealized_pnl_pct': unrealized_pnl_pct,
            'realized_pnl': p.realized_pnl,
        })
    
    return jsonify(sanitize_for_json({
        'portfolio': result,
        'summary': {
            'total_invested': total_invested,
            'total_current_value': total_current_value,
            'total_unrealized_pnl': total_unrealized_pnl,
            'total_unrealized_pnl_pct': (total_unrealized_pnl / total_invested * 100) if total_invested else 0,
        }
    }))


@app.route('/api/portfolio/transaction', methods=['POST'])
@login_required
def api_add_transaction():
    """Add buy/sell transaction"""
    data = request.get_json()
    
    symbol = data.get('symbol', '').upper()
    tx_type = data.get('type', '').upper()  # BUY or SELL
    lots = int(data.get('lots', 0))
    price = float(data.get('price', 0))
    broker_fee = float(data.get('broker_fee', 0))
    notes = data.get('notes', '')
    
    if tx_type not in ['BUY', 'SELL']:
        return jsonify({'error': 'Tipe transaksi harus BUY atau SELL'}), 400
    
    if lots <= 0 or price <= 0:
        return jsonify({'error': 'Lot dan harga harus > 0'}), 400
    
    stock = Stock.query.filter_by(symbol=symbol).first()
    if not stock:
        return jsonify({'error': 'Saham tidak ditemukan'}), 404
    
    shares = lots * 100
    total_amount = shares * price
    
    # Get or create portfolio
    portfolio = Portfolio.query.filter_by(user_id=current_user.id, stock_id=stock.id).first()
    if not portfolio:
        portfolio = Portfolio(user_id=current_user.id, stock_id=stock.id)
        db.session.add(portfolio)
        db.session.flush()
    
    if tx_type == 'BUY':
        # Update average price and total
        new_total_shares = portfolio.total_shares + shares
        new_total_invested = portfolio.total_invested + total_amount + broker_fee
        portfolio.avg_buy_price = new_total_invested / new_total_shares if new_total_shares > 0 else 0
        portfolio.total_shares = new_total_shares
        portfolio.total_invested = new_total_invested
    else:  # SELL
        if shares > portfolio.total_shares:
            return jsonify({'error': f'Tidak cukup saham. Anda memiliki {portfolio.total_shares // 100} lot'}), 400
        
        # Calculate realized P&L
        cost_basis = portfolio.avg_buy_price * shares
        proceeds = total_amount - broker_fee
        realized = proceeds - cost_basis
        
        portfolio.realized_pnl += realized
        portfolio.total_shares -= shares
        portfolio.total_invested -= cost_basis
    
    # Create transaction record
    tx = Transaction(
        user_id=current_user.id,
        portfolio_id=portfolio.id,
        stock_id=stock.id,
        transaction_type=tx_type,
        shares=shares,
        price=price,
        total_amount=total_amount,
        broker_fee=broker_fee,
        notes=notes,
    )
    db.session.add(tx)
    db.session.commit()
    
    return jsonify({
        'success': True, 
        'message': f'{tx_type} {lots} lot {symbol} @ Rp {price:,.0f}',
        'transaction_id': tx.id
    })


@app.route('/api/portfolio/transactions')
@login_required
def api_get_transactions():
    """Get transaction history"""
    transactions = Transaction.query.filter_by(user_id=current_user.id).order_by(Transaction.transaction_date.desc()).limit(50).all()
    
    result = []
    for tx in transactions:
        result.append({
            'id': tx.id,
            'symbol': tx.stock.symbol,
            'type': tx.transaction_type,
            'lots': tx.shares // 100,
            'shares': tx.shares,
            'price': tx.price,
            'total_amount': tx.total_amount,
            'broker_fee': tx.broker_fee,
            'notes': tx.notes,
            'date': tx.transaction_date.isoformat() if tx.transaction_date else None,
        })
    
    return jsonify(sanitize_for_json({'transactions': result}))


@app.route('/api/portfolio/growth')
@login_required
def api_portfolio_growth():
    """Get portfolio value history for growth chart"""
    from datetime import timedelta
    
    # Get date range - last 30 days
    days = int(request.args.get('days', 30))
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    # Get all user transactions
    transactions = Transaction.query.filter_by(user_id=current_user.id)\
        .order_by(Transaction.transaction_date.asc()).all()
    
    if not transactions:
        return jsonify({'growth': [], 'message': 'No transactions found'})
    
    # Get unique symbols from portfolio
    portfolios = Portfolio.query.filter_by(user_id=current_user.id)\
        .filter(Portfolio.total_shares > 0).all()
    
    symbols = list(set([p.stock.symbol for p in portfolios]))
    
    # Fetch historical prices for all symbols
    prices_data = {}
    for symbol in symbols:
        try:
            df = yahoo_fetcher.fetch_historical(symbol, period=f'{days}d')
            if df is not None and not df.empty:
                prices_data[symbol] = df['close'].to_dict()
        except:
            pass
    
    # Calculate portfolio value for each day
    growth = []
    current_date = start_date
    
    while current_date <= end_date:
        date_str = current_date.strftime('%Y-%m-%d')
        total_value = 0
        total_invested = 0
        
        for p in portfolios:
            symbol = p.stock.symbol
            if symbol in prices_data:
                # Find closest price to this date
                price = None
                for d, pr in prices_data[symbol].items():
                    if str(d)[:10] <= date_str:
                        price = pr
                
                if price:
                    total_value += p.total_shares * price
                    total_invested += p.total_invested
        
        if total_value > 0:
            pnl_pct = ((total_value - total_invested) / total_invested * 100) if total_invested > 0 else 0
            growth.append({
                'date': date_str,
                'value': round(total_value, 0),
                'invested': round(total_invested, 0),
                'pnl_pct': round(pnl_pct, 2)
            })
        
        current_date += timedelta(days=1)
    
    return jsonify(sanitize_for_json({
        'growth': growth,
        'total_days': len(growth)
    }))


@app.route('/api/portfolio/export')
@login_required
def api_portfolio_export():
    """Export portfolio to CSV"""
    import csv
    from io import StringIO
    
    format_type = request.args.get('format', 'csv')
    
    # Get portfolio data
    portfolios = Portfolio.query.filter_by(user_id=current_user.id)\
        .filter(Portfolio.total_shares > 0).all()
    
    # Create CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Symbol', 'Name', 'Shares', 'Lots', 'Avg Buy Price', 
        'Total Invested', 'Current Price', 'Current Value', 
        'Unrealized P/L', 'P/L %'
    ])
    
    total_invested = 0
    total_value = 0
    
    for p in portfolios:
        # Get current price
        try:
            df = yahoo_fetcher.fetch_historical(p.stock.symbol, period='5d')
            current_price = float(df.iloc[-1]['close']) if df is not None and not df.empty else p.avg_buy_price
        except:
            current_price = p.avg_buy_price
        
        current_value = p.total_shares * current_price
        unrealized_pnl = current_value - p.total_invested
        pnl_pct = (unrealized_pnl / p.total_invested * 100) if p.total_invested else 0
        
        total_invested += p.total_invested
        total_value += current_value
        
        writer.writerow([
            p.stock.symbol,
            p.stock.name,
            p.total_shares,
            p.total_shares // 100,
            round(p.avg_buy_price, 0),
            round(p.total_invested, 0),
            round(current_price, 0),
            round(current_value, 0),
            round(unrealized_pnl, 0),
            f'{pnl_pct:.2f}%'
        ])
    
    # Summary row
    total_pnl = total_value - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested else 0
    writer.writerow([])
    writer.writerow(['TOTAL', '', '', '', '', round(total_invested, 0), '', round(total_value, 0), round(total_pnl, 0), f'{total_pnl_pct:.2f}%'])
    
    # Get transactions
    writer.writerow([])
    writer.writerow(['=== TRANSACTION HISTORY ==='])
    writer.writerow(['Date', 'Symbol', 'Type', 'Lots', 'Shares', 'Price', 'Total', 'Fee', 'Notes'])
    
    transactions = Transaction.query.filter_by(user_id=current_user.id)\
        .order_by(Transaction.transaction_date.desc()).all()
    
    for tx in transactions:
        writer.writerow([
            tx.transaction_date.strftime('%Y-%m-%d %H:%M') if tx.transaction_date else '',
            tx.stock.symbol,
            tx.transaction_type,
            tx.shares // 100,
            tx.shares,
            round(tx.price, 0),
            round(tx.total_amount, 0),
            round(tx.broker_fee, 0),
            tx.notes or ''
        ])
    
    output.seek(0)
    
    from flask import Response
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename=portfolio_{datetime.now().strftime("%Y%m%d")}.csv'
        }
    )


# ============================================
# Broker Activity (Simulated)
# ============================================

@app.route('/api/broker-activity')
@login_required
def api_broker_activity():
    """Get simulated broker activity for all stocks"""
    from analysis.broker_simulator import BrokerSimulator
    
    # Get stocks to analyze
    symbols = get_all_stocks_from_db(limit=100)  # Limit for performance
    stocks_data = fetch_stocks(symbols, period='2mo')
    
    results = []
    
    for symbol, df in stocks_data.items():
        if df is None or len(df) < 20:
            continue
        
        try:
            simulator = BrokerSimulator(df, symbol)
            analysis = simulator.get_full_analysis()
            
            # Get stock name
            stock = Stock.query.filter_by(symbol=symbol).first()
            analysis['name'] = stock.name if stock else symbol
            
            results.append(analysis)
        except Exception as e:
            continue
    
    # Sort by absolute net_lot (biggest movers first)
    results.sort(key=lambda x: abs(x.get('net_lot', 0)), reverse=True)
    
    # Separate by phase
    accumulation = [r for r in results if r['phase'] == 'accumulation']
    distribution = [r for r in results if r['phase'] == 'distribution']
    mixed = [r for r in results if r['phase'] == 'mixed']
    
    return jsonify(sanitize_for_json({
        'stocks': results[:50],  # Top 50
        'accumulation_count': len(accumulation),
        'distribution_count': len(distribution),
        'mixed_count': len(mixed),
        'total_analyzed': len(results),
        'generated_at': datetime.now().isoformat(),
    }))


@app.route('/api/broker-activity/<symbol>')
@login_required
def api_broker_activity_symbol(symbol):
    """Get broker activity for specific symbol"""
    from analysis.broker_simulator import BrokerSimulator
    
    symbol = symbol.upper()
    df = yahoo_fetcher.fetch_historical(symbol, period='3mo')
    
    if df is None or len(df) < 20:
        return jsonify({'error': 'Not enough data'}), 400
    
    simulator = BrokerSimulator(df, symbol)
    analysis = simulator.get_full_analysis()
    calendar = simulator.get_calendar_data(60)
    
    # Get stock name
    stock = Stock.query.filter_by(symbol=symbol).first()
    analysis['name'] = stock.name if stock else symbol
    analysis['calendar'] = calendar
    
    return jsonify(sanitize_for_json(analysis))


@app.route('/api/broker-activity/calendar')
@login_required
def api_broker_calendar():
    """Get calendar heatmap data for portfolio stocks or specific symbols"""
    from analysis.broker_simulator import BrokerSimulator
    
    symbols_param = request.args.get('symbols', '')
    days = int(request.args.get('days', 60))
    
    if symbols_param:
        symbols = [s.strip().upper() for s in symbols_param.split(',')]
    else:
        # Get top movers from all stocks
        symbols = get_all_stocks_from_db(limit=20)
    
    calendar_data = {}
    summary = {'total_buy': 0, 'total_sell': 0}
    
    for symbol in symbols[:10]:  # Limit to 10 symbols
        df = yahoo_fetcher.fetch_historical(symbol, period='3mo')
        if df is None or len(df) < 20:
            continue
        
        try:
            simulator = BrokerSimulator(df, symbol)
            cal = simulator.get_calendar_data(days)
            calendar_data[symbol] = cal
            
            # Aggregate
            for day in cal:
                if day['type'] == 'buy':
                    summary['total_buy'] += abs(day['net_lot'])
                else:
                    summary['total_sell'] += abs(day['net_lot'])
        except:
            continue
    
    return jsonify(sanitize_for_json({
        'calendar': calendar_data,
        'summary': summary,
        'symbols': list(calendar_data.keys()),
    }))


# ============================================
# Web Routes
# ============================================

@app.route('/')
@login_required
def index():
    """Dashboard home page"""
    return render_template('index.html')


@app.route('/day-trading')
@login_required
def day_trading():
    """Day trading recommendations page"""
    return render_template('day_trading.html')


@app.route('/swing-trading')
@login_required
def swing_trading():
    """Swing trading recommendations page"""
    return render_template('swing_trading.html')


@app.route('/overnight')
@login_required
def overnight():
    """Overnight trading recommendations page"""
    return render_template('overnight.html')


@app.route('/gorengan')
@login_required
def gorengan():
    """Gorengan (penny stocks) screener page"""
    return render_template('gorengan.html')


@app.route('/screener')
@login_required
def screener():
    """Stock screener page"""
    return render_template('screener.html')


@app.route('/stock/<symbol>')
@login_required
def stock_detail(symbol):
    """Stock detail page"""
    return render_template('stock_detail.html', symbol=symbol.upper())


@app.route('/sectors')
@login_required
def sectors():
    """Sectors page"""
    return render_template('sectors.html')


@app.route('/calculator')
@login_required
def calculator():
    """Stock calculator page"""
    return render_template('calculator.html')


@app.route('/watchlist')
@login_required
def watchlist():
    """User watchlist page"""
    return render_template('watchlist.html')


@app.route('/portfolio')
@login_required
def portfolio():
    """User portfolio page"""
    return render_template('portfolio.html')


@app.route('/broker-activity')
@login_required
def broker_activity():
    """Broker activity simulation page"""
    return render_template('broker_activity.html')


@app.route('/stock-summary')
@login_required
def stock_summary():
    """Stock summary page - Yahoo Finance data"""
    return render_template('stock_summary.html')


# ============================================
# Education Routes
# ============================================

@app.route('/education')
def education():
    """Education hub page"""
    return render_template('education/index.html')


@app.route('/education/glossary')
def education_glossary():
    """Trading glossary page"""
    return render_template('education/glossary.html')


@app.route('/education/library')
def education_library():
    """Digital library page with books and resources"""
    return render_template('education/library.html')


@app.route('/education/tutorials')
def education_tutorials():
    """Tutorials list page"""
    return render_template('education/tutorials.html')


@app.route('/education/tutorials/<tutorial_id>')
def education_tutorial_detail(tutorial_id):
    """Tutorial detail page"""
    import json
    try:
        with open('static/data/tutorials.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        tutorial = next((t for t in data['tutorials'] if t['id'] == tutorial_id), None)
        if not tutorial:
            return render_template('404.html'), 404
        return render_template('education/tutorial_detail.html', tutorial=tutorial)
    except Exception as e:
        return render_template('404.html'), 404


@app.route('/education/videos')
def education_videos():
    """Video education page"""
    return render_template('education/videos.html')


@app.route('/api/education/videos')
def api_education_videos():
    """API endpoint to fetch YouTube education videos"""
    from services.youtube_service import get_youtube_service
    
    category = request.args.get('category', 'all')
    
    youtube = get_youtube_service()
    if not youtube:
        # Fallback to static data if no API key
        try:
            with open('static/data/videos.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            videos = data.get('videos', [])
            if category != 'all':
                videos = [v for v in videos if v.get('category') == category]
            return jsonify({'videos': videos, 'source': 'static'})
        except:
            return jsonify({'videos': [], 'source': 'error'})
    
    try:
        videos = youtube.get_education_videos(category=category, max_per_query=5)
        return jsonify({'videos': videos, 'source': 'youtube'})
    except Exception as e:
        # Fallback to static data on error
        try:
            with open('static/data/videos.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
            return jsonify({'videos': data.get('videos', []), 'source': 'static', 'error': str(e)})
        except:
            return jsonify({'videos': [], 'source': 'error'})


@app.route('/education/tips')
def education_tips():
    """Trading tips page"""
    return render_template('education/tips.html')


@app.route('/education/quiz')
def education_quiz():
    """Interactive quiz page"""
    return render_template('education/quiz.html')


# ============================================
# AI Recommendations
# ============================================

@app.route('/ai-recommendations')
@login_required
def ai_recommendations():
    """AI-powered stock recommendations page"""
    return render_template('ai_recommendations.html')


@app.route('/api/ai/models')
def api_ai_models():
    """Get available AI models"""
    try:
        from services.ai_service import get_ai_analyzer
        analyzer = get_ai_analyzer()
        models = analyzer.get_available_models()
        return jsonify(sanitize_for_json({
            'models': models,
            'default_model': analyzer.default_model
        }))
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ai/recommendation/<symbol>')
@login_required
def api_ai_recommendation(symbol):
    """Get AI recommendation for a stock"""
    try:
        from services.ai_service import get_ai_analyzer
        from analysis.indicators import TechnicalAnalyzer
        
        # Get model from query params
        model = request.args.get('model', None)
        
        # Fetch stock data
        df = yahoo_fetcher.fetch_historical(symbol.upper(), period='1mo')
        if df is None or df.empty:
            return jsonify({'error': f'Data untuk {symbol} tidak ditemukan'}), 404
        
        # Calculate indicators
        analyzer_tech = TechnicalAnalyzer(df)
        analyzer_tech.calculate_all()
        
        # Get latest data
        latest = analyzer_tech.df.iloc[-1]
        
        # Prepare stock data
        stock_data = {
            'close': float(latest['close']),
            'open': float(latest['open']),
            'high': float(latest['high']),
            'low': float(latest['low']),
            'volume': int(latest['volume'])
        }
        
        # Prepare indicators
        indicators = {
            'rsi': float(latest.get('rsi', 0)) if pd.notna(latest.get('rsi')) else None,
            'macd': float(latest.get('macd', 0)) if pd.notna(latest.get('macd')) else None,
            'macd_signal': float(latest.get('macd_signal', 0)) if pd.notna(latest.get('macd_signal')) else None,
            'sma_20': float(latest.get('sma_20', 0)) if pd.notna(latest.get('sma_20')) else None,
            'sma_50': float(latest.get('sma_50', 0)) if pd.notna(latest.get('sma_50')) else None,
            'bb_upper': float(latest.get('bb_upper', 0)) if pd.notna(latest.get('bb_upper')) else None,
            'bb_lower': float(latest.get('bb_lower', 0)) if pd.notna(latest.get('bb_lower')) else None,
        }
        
        # Get AI analysis
        ai_analyzer = get_ai_analyzer()
        analysis = ai_analyzer.analyze_stock(symbol.upper(), stock_data, indicators, model)
        
        return jsonify(sanitize_for_json(analysis))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ai/market-sentiment')
@login_required
def api_ai_market_sentiment():
    """Get AI market sentiment analysis"""
    try:
        from services.ai_service import get_ai_analyzer
        
        # Get model from query params
        model = request.args.get('model', None)
        
        # Get top stocks (LQ45)
        top_stocks = get_lq45_stocks()[:10]
        
        # Get AI sentiment
        ai_analyzer = get_ai_analyzer()
        sentiment = ai_analyzer.get_market_sentiment(top_stocks, model)
        
        return jsonify(sanitize_for_json(sentiment))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Dividend Analysis
# ============================================

@app.route('/dividend-analysis')
@login_required
def dividend_analysis():
    """Dividend analysis page"""
    return render_template('dividend_analysis.html')


@app.route('/api/dividend/history/<symbol>')
@login_required
def api_dividend_history(symbol):
    """Get historical dividend data"""
    try:
        from data.dividend_fetcher import get_dividend_fetcher
        
        period = request.args.get('period', '5y')
        
        fetcher = get_dividend_fetcher()
        data = fetcher.get_dividend_history(symbol.upper(), period=period)
        
        return jsonify(sanitize_for_json(data))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/dividend/analysis/<symbol>')
@login_required
def api_dividend_analysis(symbol):
    """Get AI-powered dividend analysis"""
    try:
        from data.dividend_fetcher import get_dividend_fetcher
        from services.ai_service import get_ai_analyzer
        
        # Get model from query params
        model = request.args.get('model', None)
        
        # Get dividend data
        fetcher = get_dividend_fetcher()
        dividend_data = fetcher.get_dividend_history(symbol.upper(), period='5y')
        
        if not dividend_data.get('has_dividends'):
            return jsonify({
                'error': True,
                'message': dividend_data.get('message', 'Tidak ada data dividen')
            }), 404
        
        # Get AI analysis
        ai_analyzer = get_ai_analyzer()
        analysis = ai_analyzer.analyze_dividend_investment(symbol.upper(), dividend_data, model)
        
        return jsonify(sanitize_for_json(analysis))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/dividend/compare')
@login_required
def api_dividend_compare():
    """Compare dividends across multiple stocks"""
    try:
        from data.dividend_fetcher import get_dividend_fetcher
        
        symbols_str = request.args.get('symbols', '')
        if not symbols_str:
            return jsonify({'error': 'No symbols provided'}), 400
        
        symbols = [s.strip().upper() for s in symbols_str.split(',')]
        
        fetcher = get_dividend_fetcher()
        results = fetcher.compare_dividends(symbols)
        
        return jsonify(sanitize_for_json({
            'stocks': results,
            'total': len(results)
        }))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/dividend/compare-analysis')
@login_required
def api_dividend_compare_analysis():
    """Get AI analysis of dividend comparison"""
    try:
        from data.dividend_fetcher import get_dividend_fetcher
        from services.ai_service import get_ai_analyzer
        
        symbols_str = request.args.get('symbols', '')
        if not symbols_str:
            return jsonify({'error': 'No symbols provided'}), 400
        
        symbols = [s.strip().upper() for s in symbols_str.split(',')]
        model = request.args.get('model', None)
        
        # Get comparison data
        fetcher = get_dividend_fetcher()
        results = fetcher.compare_dividends(symbols)
        
        # Get AI analysis
        ai_analyzer = get_ai_analyzer()
        analysis = ai_analyzer.analyze_dividend_comparison(results, model)
        
        return jsonify(sanitize_for_json(analysis))
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Support & Donations
# ============================================

@app.route('/support')
def support_page():
    """Support/donation page"""
    return render_template('support.html')


@app.route('/api/donate/guest', methods=['POST'])
def create_guest_donation():
    """Create donation for guest user (before registration)"""
    try:
        from models import Donation
        from services.pakasir_service import get_pakasir_service
        import uuid
        
        data = request.get_json()
        amount = int(data.get('amount', 0))
        email = data.get('email', '')
        name = data.get('name', '')
        payment_method = data.get('payment_method', 'qris')
        
        if amount < 10000:
            return jsonify({'error': 'Minimum donasi Rp 10,000'}), 400
        
        if not email or not name:
            return jsonify({'error': 'Email dan nama diperlukan'}), 400
        
        # Generate unique order ID with email prefix
        order_id = f"GUEST-{uuid.uuid4().hex[:8].upper()}"
        
        # Create payment via Pakasir
        pakasir = get_pakasir_service()
        payment_result = pakasir.create_payment(order_id, amount, payment_method)
        
        if not payment_result.get('success'):
            return jsonify({'error': payment_result.get('error', 'Payment creation failed')}), 500
        
        payment_data = payment_result['payment']
        
        # Create donation record (user_id will be null for now)
        donation = Donation(
            user_id=None,  # Will be linked after registration
            amount=amount,
            payment_method=payment_method,
            payment_id=order_id,
            message=f"Guest donation from {name} ({email})",
            status='pending'
        )
        
        db.session.add(donation)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Payment created successfully',
            'donation_id': donation.id,
            'order_id': order_id,
            'payment': {
                'method': payment_method,
                'amount': payment_data['amount'],
                'fee': payment_data.get('fee', 0),
                'total_payment': payment_data['total_payment'],
                'payment_number': payment_data['payment_number'],
                'expired_at': payment_data['expired_at']
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/donation/check-status/<order_id>')
def check_donation_status(order_id):
    """Check donation payment status"""
    try:
        from models import Donation
        
        donation = Donation.query.filter_by(payment_id=order_id).first()
        
        if not donation:
            return jsonify({'error': 'Donation not found'}), 404
        
        return jsonify({
            'success': True,
            'status': donation.status,
            'amount': donation.amount,
            'verified_at': donation.verified_at.isoformat() if donation.verified_at else None
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/donate', methods=['POST'])
@login_required
def create_donation():
    """Create donation with Pakasir payment"""
    try:
        from models import Donation
        from services.pakasir_service import get_pakasir_service
        import uuid
        
        data = request.get_json()
        amount = int(data.get('amount', 0))
        message = data.get('message', '')
        show_on_wall = data.get('show_on_wall', True)
        payment_method = data.get('payment_method', 'qris')  # qris, bni_va, bri_va, etc.
        
        if amount < 10000:
            return jsonify({'error': 'Minimum donasi Rp 10,000'}), 400
        
        # Generate unique order ID
        order_id = f"DON-{current_user.id}-{uuid.uuid4().hex[:8].upper()}"
        
        # Create payment via Pakasir
        pakasir = get_pakasir_service()
        payment_result = pakasir.create_payment(order_id, amount, payment_method)
        
        if not payment_result.get('success'):
            return jsonify({'error': payment_result.get('error', 'Payment creation failed')}), 500
        
        payment_data = payment_result['payment']
        
        # Create donation record
        donation = Donation(
            user_id=current_user.id,
            amount=amount,
            payment_method=payment_method,
            payment_id=order_id,
            message=message,
            status='pending'
        )
        
        db.session.add(donation)
        
        # Update user show_on_wall preference
        current_user.show_on_wall = show_on_wall
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Payment created successfully',
            'donation_id': donation.id,
            'order_id': order_id,
            'payment': {
                'method': payment_method,
                'amount': payment_data['amount'],
                'fee': payment_data.get('fee', 0),
                'total_payment': payment_data['total_payment'],
                'payment_number': payment_data['payment_number'],  # QR code string or VA number
                'expired_at': payment_data['expired_at']
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/donation/progress')
def donation_progress():
    """Get monthly donation progress"""
    try:
        from models import Donation
        from datetime import datetime
        from sqlalchemy import func
        
        # Get current month donations
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        result = db.session.query(
            func.sum(Donation.amount).label('total'),
            func.count(Donation.id).label('count')
        ).filter(
            Donation.status == 'verified',
            func.extract('month', Donation.created_at) == current_month,
            func.extract('year', Donation.created_at) == current_year
        ).first()
        
        total = result.total or 0
        count = result.count or 0
        target = 2000000  # Rp 2 juta
        
        return jsonify({
            'total': total,
            'count': count,
            'target': target,
            'percentage': min(100, (total / target * 100)) if target > 0 else 0
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/user/limits')
@login_required
def get_user_rate_limits():
    """Get current user's rate limits"""
    try:
        from utils.rate_limiter import get_user_limits
        
        limits = get_user_limits(current_user)
        return jsonify(limits)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/pakasir/webhook', methods=['POST'])
def pakasir_webhook():
    """Handle Pakasir payment webhook"""
    try:
        from models import Donation, User
        from services.pakasir_service import get_pakasir_service
        from datetime import datetime, timedelta
        
        webhook_data = request.get_json()
        
        # Verify webhook
        pakasir = get_pakasir_service()
        if not pakasir.verify_webhook(webhook_data):
            return jsonify({'error': 'Invalid webhook'}), 400
        
        # Extract data
        order_id = webhook_data.get('order_id')
        amount = webhook_data.get('amount')
        status = webhook_data.get('status')
        payment_method = webhook_data.get('payment_method')
        completed_at = webhook_data.get('completed_at')
        
        # Find donation
        donation = Donation.query.filter_by(payment_id=order_id).first()
        
        if not donation:
            return jsonify({'error': 'Donation not found'}), 404
        
        # Verify amount matches
        if int(donation.amount) != int(amount):
            return jsonify({'error': 'Amount mismatch'}), 400
        
        # Update donation status
        if status == 'completed':
            donation.status = 'verified'
            donation.verified_at = datetime.now()
            
            # Update user tier if donation >= 100k
            user = User.query.get(donation.user_id)
            if user and donation.amount >= 100000:
                # Upgrade to supporter
                user.tier = 'supporter'
                user.tier_expires_at = datetime.now() + timedelta(days=30)
                user.total_donated += donation.amount
                
                if not user.supporter_since:
                    user.supporter_since = datetime.now()
            
            db.session.commit()
            
            # TODO: Send email notification
            
            return jsonify({
                'success': True,
                'message': 'Payment verified and tier upgraded'
            })
        else:
            donation.status = 'failed'
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Payment status updated'
            })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================
# Error Handlers
# ============================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500


# ============================================
# Template Context
# ============================================

@app.context_processor
def inject_globals():
    """Inject global variables to templates"""
    return {
        'now': datetime.now(),
        'app_name': 'IDX Trading System',
    }


if __name__ == '__main__':
    app.run(debug=True, port=5000)
