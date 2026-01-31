"""
Database Models for Stock Trading System
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from flask_bcrypt import Bcrypt

db = SQLAlchemy()
bcrypt = Bcrypt()


class User(UserMixin, db.Model):
    """User account for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255))
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    
    # OAuth
    oauth_provider = db.Column(db.String(20))  # google, facebook, etc
    oauth_id = db.Column(db.String(255))
    
    # Status
    is_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    
    # Subscription (Legacy - keeping for compatibility)
    subscription_type = db.Column(db.String(20), default='free')  # free, pro, premium
    subscription_expires = db.Column(db.DateTime)
    
    # Tier System (New SaaS Model)
    tier = db.Column(db.String(20), default='free')  # free, supporter, premium
    tier_expires_at = db.Column(db.DateTime, nullable=True)
    
    # Rate Limiting
    ai_requests_today = db.Column(db.Integer, default=0)
    last_ai_request_date = db.Column(db.Date, nullable=True)
    
    # Supporter Info
    total_donated = db.Column(db.Float, default=0.0)
    supporter_since = db.Column(db.DateTime, nullable=True)
    show_on_wall = db.Column(db.Boolean, default=True)  # Show on Wall of Supporters
    
    # Profile
    avatar_url = db.Column(db.String(500))
    
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        """Check password against hash"""
        if not self.password_hash:
            return False
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.email}>'


class EmailToken(db.Model):
    """Email verification and password reset tokens"""
    __tablename__ = 'email_tokens'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    token = db.Column(db.String(255), unique=True, nullable=False, index=True)
    token_type = db.Column(db.String(20), nullable=False)  # verify, reset
    expires_at = db.Column(db.DateTime, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='tokens')
    
    def is_expired(self):
        return datetime.utcnow() > self.expires_at


class Stock(db.Model):
    """Stock master data"""
    __tablename__ = 'stocks'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(10), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    sector = db.Column(db.String(100))
    subsector = db.Column(db.String(100))
    listing_date = db.Column(db.Date)
    shares_outstanding = db.Column(db.BigInteger)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    prices = db.relationship('StockPrice', backref='stock', lazy='dynamic')
    signals = db.relationship('TradingSignal', backref='stock', lazy='dynamic')
    
    def __repr__(self):
        return f'<Stock {self.symbol}>'


class StockPrice(db.Model):
    """Historical stock prices (OHLCV)"""
    __tablename__ = 'stock_prices'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    open = db.Column(db.Float)
    high = db.Column(db.Float)
    low = db.Column(db.Float)
    close = db.Column(db.Float)
    volume = db.Column(db.BigInteger)
    
    # Technical Indicators (cached)
    sma_20 = db.Column(db.Float)
    sma_50 = db.Column(db.Float)
    sma_200 = db.Column(db.Float)
    ema_9 = db.Column(db.Float)
    ema_21 = db.Column(db.Float)
    rsi = db.Column(db.Float)
    macd = db.Column(db.Float)
    macd_signal = db.Column(db.Float)
    macd_histogram = db.Column(db.Float)
    bb_upper = db.Column(db.Float)
    bb_middle = db.Column(db.Float)
    bb_lower = db.Column(db.Float)
    stoch_k = db.Column(db.Float)
    stoch_d = db.Column(db.Float)
    atr = db.Column(db.Float)
    volume_sma = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('stock_id', 'date', name='unique_stock_date'),
        db.Index('idx_stock_date', 'stock_id', 'date'),
    )
    
    def __repr__(self):
        return f'<StockPrice {self.stock_id} {self.date}>'


class TradingSignal(db.Model):
    """Generated trading signals"""
    __tablename__ = 'trading_signals'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    signal_date = db.Column(db.DateTime, nullable=False, index=True)
    strategy = db.Column(db.String(50), nullable=False)  # day_trading, swing, overnight
    signal_type = db.Column(db.String(10), nullable=False)  # BUY, SELL, HOLD
    
    # Entry and Exit Points
    entry_price = db.Column(db.Float)
    take_profit = db.Column(db.Float)
    stop_loss = db.Column(db.Float)
    
    # Signal Strength
    strength = db.Column(db.Float)  # 0-100
    confidence = db.Column(db.Float)  # 0-100
    
    # Reasoning
    indicators_used = db.Column(db.JSON)  # List of indicators that triggered signal
    notes = db.Column(db.Text)
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    is_executed = db.Column(db.Boolean, default=False)
    result = db.Column(db.String(20))  # WIN, LOSS, PENDING
    actual_profit_pct = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_signal_date_strategy', 'signal_date', 'strategy'),
    )
    
    def __repr__(self):
        return f'<TradingSignal {self.stock_id} {self.strategy} {self.signal_type}>'


class StockIndex(db.Model):
    """Stock index memberships (LQ45, IDX30, etc.)"""
    __tablename__ = 'stock_indexes'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    index_name = db.Column(db.String(50), nullable=False)  # LQ45, IDX30, etc.
    weight = db.Column(db.Float)  # Weight in index
    added_date = db.Column(db.Date)
    is_current = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('stock_id', 'index_name', name='unique_stock_index'),
    )


class AlertConfig(db.Model):
    """User alert configurations"""
    __tablename__ = 'alert_configs'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    
    # Alert Types
    alert_day_trading = db.Column(db.Boolean, default=True)
    alert_swing = db.Column(db.Boolean, default=True)
    alert_overnight = db.Column(db.Boolean, default=True)
    
    # Filters
    min_strength = db.Column(db.Float, default=70)  # Minimum signal strength
    sectors = db.Column(db.JSON)  # List of sectors to monitor
    indexes = db.Column(db.JSON)  # List of indexes to monitor
    
    # Telegram
    telegram_chat_id = db.Column(db.String(100))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Watchlist(db.Model):
    """User watchlist"""
    __tablename__ = 'watchlists'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    notes = db.Column(db.Text)
    target_buy = db.Column(db.Float)
    target_sell = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    stock = db.relationship('Stock')
    user = db.relationship('User', backref=db.backref('watchlist_items', lazy='dynamic'))
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'stock_id', name='unique_user_watchlist'),
    )


class Portfolio(db.Model):
    """User portfolio holdings"""
    __tablename__ = 'portfolios'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    
    # Current position
    total_shares = db.Column(db.Integer, default=0)  # Total shares owned
    avg_buy_price = db.Column(db.Float, default=0)  # Average cost basis
    total_invested = db.Column(db.Float, default=0)  # Total money invested
    
    # Realized P&L from closed positions
    realized_pnl = db.Column(db.Float, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    stock = db.relationship('Stock')
    user = db.relationship('User', backref=db.backref('portfolio_items', lazy='dynamic'))
    transactions = db.relationship('Transaction', backref='portfolio', lazy='dynamic')
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'stock_id', name='unique_user_portfolio'),
    )


class Transaction(db.Model):
    """Buy/Sell transaction history"""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    portfolio_id = db.Column(db.Integer, db.ForeignKey('portfolios.id'), nullable=False)
    stock_id = db.Column(db.Integer, db.ForeignKey('stocks.id'), nullable=False)
    
    # Transaction details
    transaction_type = db.Column(db.String(10), nullable=False)  # BUY, SELL
    shares = db.Column(db.Integer, nullable=False)  # Number of shares (lot * 100)
    price = db.Column(db.Float, nullable=False)  # Price per share
    total_amount = db.Column(db.Float, nullable=False)  # Total transaction value
    
    # Fees
    broker_fee = db.Column(db.Float, default=0)
    tax = db.Column(db.Float, default=0)
    
    # Notes
    notes = db.Column(db.Text)
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    stock = db.relationship('Stock')
    user = db.relationship('User', backref=db.backref('transactions', lazy='dynamic'))


class SignalPerformance(db.Model):
    """Track signal performance for backtest and win rate calculation"""
    __tablename__ = 'signal_performances'
    
    id = db.Column(db.Integer, primary_key=True)
    stock_symbol = db.Column(db.String(10), nullable=False, index=True)
    signal_date = db.Column(db.DateTime, nullable=False, index=True)
    strategy = db.Column(db.String(50), nullable=False)  # day_trading, swing, overnight
    signal_type = db.Column(db.String(10), nullable=False)  # BUY, SELL
    
    # Entry and Exit Points
    entry_price = db.Column(db.Float)
    take_profit = db.Column(db.Float)
    stop_loss = db.Column(db.Float)
    strength = db.Column(db.Float)  # Signal strength 0-100
    
    # Outcome tracking
    exit_date = db.Column(db.DateTime)
    exit_price = db.Column(db.Float)
    result = db.Column(db.String(20), default='PENDING')  # WIN, LOSS, PENDING, EXPIRED
    profit_pct = db.Column(db.Float)
    
    # Market context at signal time
    global_sentiment = db.Column(db.Float)
    market_was_open = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_signal_perf_date_strategy', 'signal_date', 'strategy'),
        db.Index('idx_signal_perf_result', 'result'),
    )
    
    def __repr__(self):
        return f'<SignalPerformance {self.stock_symbol} {self.strategy} {self.result}>'


class Donation(db.Model):
    """Track user donations for supporter tier"""
    __tablename__ = 'donations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Allow NULL for guest donations
    
    # Payment info
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50))  # qris, gopay, ovo, dana, bank_transfer
    payment_id = db.Column(db.String(100), unique=True)
    payment_proof_url = db.Column(db.String(500))  # For manual verification
    
    # Status
    status = db.Column(db.String(20), default='pending')  # pending, verified, success, failed
    
    # Optional message from donor
    message = db.Column(db.Text, nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    verified_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('donations', lazy='dynamic'))
    
    def __repr__(self):
        return f'<Donation {self.user_id} Rp {self.amount} {self.status}>'
