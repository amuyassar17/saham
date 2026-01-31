# IDX Trading System - README

Sistem trading saham Indonesia dengan analisis teknikal, rekomendasi day trading, swing trading, dan overnight trading.

## Features

- 📊 **Day Trading**: Top 3 rekomendasi harian dengan entry, TP, dan SL
- 📈 **Swing Trading**: Rekomendasi untuk holding 3-10 hari
- 🌙 **Overnight Trading**: Beli sore, jual pagi
- 🔍 **Stock Screener**: Breakout, oversold bounce, high volume
- 📱 **Telegram Alerts**: Notifikasi real-time ke Telegram

## Tech Stack

- **Backend**: Python, Flask, SQLAlchemy
- **Data**: Yahoo Finance (yfinance), IDX.co.id
- **Database**: PostgreSQL
- **Frontend**: HTML, CSS, JavaScript, Plotly
- **Analysis**: ta (Technical Analysis library)

## Setup

### 1. Clone & Install Dependencies

```bash
cd /Volumes/Ahmad/Project/saham
pip install -r requirements.txt
```

### 2. Setup PostgreSQL Database

```bash
# Create database
createdb saham_trading

# Or via psql
psql -c "CREATE DATABASE saham_trading;"
```

### 3. Configure Environment

```bash
# Copy example env
cp .env.example .env

# Edit .env with your settings
nano .env
```

Required settings:
```
DATABASE_URL=postgresql://postgres:password@localhost:5432/saham_trading
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### 4. Run Application

```bash
python app.py
```

Open browser: http://localhost:5000

## Project Structure

```
saham/
├── app.py                # Flask application
├── config.py             # Configuration
├── models.py             # Database models
├── requirements.txt      # Dependencies
├── data/
│   ├── yahoo_fetcher.py  # Yahoo Finance data
│   └── idx_scraper.py    # IDX stock list
├── analysis/
│   ├── indicators.py     # Technical indicators
│   ├── signals.py        # Signal generator
│   └── screener.py       # Stock screener
├── utils/
│   ├── telegram_bot.py   # Telegram notifications
│   └── scheduler.py      # Task scheduler
├── templates/            # HTML templates
└── static/css/           # Stylesheets
```

## API Endpoints

### Recommendations
- `GET /api/recommendations/day-trading` - Top 3 day trading picks
- `GET /api/recommendations/swing` - Swing trading picks
- `GET /api/recommendations/overnight` - Overnight picks

### Screener
- `GET /api/screener/breakout` - Breakout stocks
- `GET /api/screener/oversold` - Oversold bounce candidates
- `GET /api/screener/volume` - High volume stocks

### Market
- `GET /api/market/gainers-losers` - Top gainers & losers
- `GET /api/stocks/<symbol>` - Stock detail with indicators

### Reference
- `GET /api/stocks` - All stock list
- `GET /api/indexes` - Available indexes
- `GET /api/sectors` - Available sectors
- `GET /api/index/<name>/stocks` - Stocks in an index

## Telegram Bot Setup

1. Create bot via @BotFather
2. Get your chat ID via @userinfobot
3. Add credentials to `.env`

## Disclaimer

⚠️ **PENTING**: Sistem ini hanya untuk edukasi dan referensi. Bukan merupakan ajakan membeli atau menjual saham. Lakukan riset sendiri dan konsultasikan dengan profesional sebelum melakukan trading.

## License

MIT License
