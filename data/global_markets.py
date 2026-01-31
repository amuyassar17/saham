"""
Global Markets Data Fetcher
Fetch and analyze global market indices for sentiment analysis
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from functools import lru_cache
import time as time_module

# Global market indices
GLOBAL_INDICES = {
    '^DJI': {
        'name': 'Dow Jones',
        'full_name': 'Dow Jones Industrial Average',
        'country': 'US',
        'timezone': 'America/New_York',
        'weight': 0.25,  # Weight in sentiment calculation
    },
    '^GSPC': {
        'name': 'S&P 500',
        'full_name': 'S&P 500 Index',
        'country': 'US',
        'timezone': 'America/New_York',
        'weight': 0.25,
    },
    '^HSI': {
        'name': 'Hang Seng',
        'full_name': 'Hang Seng Index',
        'country': 'HK',
        'timezone': 'Asia/Hong_Kong',
        'weight': 0.20,
    },
    '^N225': {
        'name': 'Nikkei 225',
        'full_name': 'Nikkei 225 Index',
        'country': 'JP',
        'timezone': 'Asia/Tokyo',
        'weight': 0.15,
    },
    '^JKSE': {
        'name': 'IHSG',
        'full_name': 'Jakarta Composite Index',
        'country': 'ID',
        'timezone': 'Asia/Jakarta',
        'weight': 0.15,
    },
}

# Cache timeout (5 minutes)
CACHE_TIMEOUT = 300
_cache = {}
_cache_time = {}


def _get_cached(key: str, timeout: int = CACHE_TIMEOUT):
    """Get cached data if not expired"""
    if key in _cache and key in _cache_time:
        if time_module.time() - _cache_time[key] < timeout:
            return _cache[key]
    return None


def _set_cache(key: str, value):
    """Set cache data"""
    _cache[key] = value
    _cache_time[key] = time_module.time()


def get_index_data(symbol: str) -> Optional[Dict]:
    """
    Get latest data for a single index
    
    Args:
        symbol: Index symbol (e.g., '^DJI')
    
    Returns:
        Dictionary with index data or None if failed
    """
    cache_key = f"index_{symbol}"
    cached = _get_cached(cache_key)
    if cached:
        return cached
    
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period='5d')
        
        if len(hist) < 2:
            return None
        
        latest = hist.iloc[-1]
        prev = hist.iloc[-2]
        
        change = latest['Close'] - prev['Close']
        change_pct = (change / prev['Close']) * 100
        
        info = GLOBAL_INDICES.get(symbol, {})
        
        result = {
            'symbol': symbol,
            'name': info.get('name', symbol),
            'full_name': info.get('full_name', symbol),
            'country': info.get('country', ''),
            'price': round(latest['Close'], 2),
            'change': round(change, 2),
            'change_pct': round(change_pct, 2),
            'high': round(latest['High'], 2),
            'low': round(latest['Low'], 2),
            'volume': int(latest['Volume']),
            'prev_close': round(prev['Close'], 2),
            'direction': 'up' if change > 0 else 'down' if change < 0 else 'unchanged',
            'weight': info.get('weight', 0),
            'timestamp': datetime.now().isoformat(),
        }
        
        _set_cache(cache_key, result)
        return result
        
    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
        return None


def get_global_indices() -> List[Dict]:
    """
    Get data for all global indices
    
    Returns:
        List of dictionaries with index data
    """
    cache_key = "all_indices"
    cached = _get_cached(cache_key, timeout=120)  # 2 minute cache for all indices
    if cached:
        return cached
    
    indices = []
    for symbol in GLOBAL_INDICES.keys():
        data = get_index_data(symbol)
        if data:
            indices.append(data)
    
    # Sort by weight (most important first)
    indices.sort(key=lambda x: x.get('weight', 0), reverse=True)
    
    _set_cache(cache_key, indices)
    return indices


def calculate_global_sentiment() -> Dict:
    """
    Calculate global market sentiment score based on indices
    
    Sentiment score ranges from -100 (very bearish) to +100 (very bullish)
    
    Returns:
        Dictionary with sentiment data
    """
    cache_key = "global_sentiment"
    cached = _get_cached(cache_key, timeout=120)
    if cached:
        return cached
    
    indices = get_global_indices()
    
    if not indices:
        return {
            'score': 0,
            'label': 'Neutral',
            'color': 'gray',
            'description': 'Data tidak tersedia',
            'indices': [],
            'timestamp': datetime.now().isoformat(),
        }
    
    # Calculate weighted sentiment score
    total_weight = 0
    weighted_score = 0
    bullish_count = 0
    bearish_count = 0
    
    index_sentiments = []
    
    for idx in indices:
        weight = idx.get('weight', 0.1)
        change_pct = idx.get('change_pct', 0)
        
        # Convert percentage change to sentiment contribution
        # Use sigmoid-like function to bound extreme values
        contribution = max(min(change_pct * 20, 100), -100)
        
        weighted_score += contribution * weight
        total_weight += weight
        
        if change_pct > 0:
            bullish_count += 1
        elif change_pct < 0:
            bearish_count += 1
        
        index_sentiments.append({
            'symbol': idx['symbol'],
            'name': idx['name'],
            'change_pct': change_pct,
            'contribution': round(contribution * weight, 2),
            'direction': idx['direction'],
        })
    
    # Normalize score
    if total_weight > 0:
        sentiment_score = weighted_score / total_weight
    else:
        sentiment_score = 0
    
    sentiment_score = round(sentiment_score, 1)
    
    # Determine sentiment label
    if sentiment_score >= 50:
        label = 'Very Bullish'
        color = '#00C853'
        description = 'Sentimen global sangat positif, peluang bullish tinggi'
    elif sentiment_score >= 20:
        label = 'Bullish'
        color = '#4CAF50'
        description = 'Sentimen global positif, mendukung kenaikan harga'
    elif sentiment_score >= -20:
        label = 'Neutral'
        color = '#FFC107'
        description = 'Sentimen global netral, perhatikan faktor domestik'
    elif sentiment_score >= -50:
        label = 'Bearish'
        color = '#FF5722'
        description = 'Sentimen global negatif, waspada tekanan jual'
    else:
        label = 'Very Bearish'
        color = '#F44336'
        description = 'Sentimen global sangat negatif, risiko tinggi'
    
    result = {
        'score': sentiment_score,
        'label': label,
        'color': color,
        'description': description,
        'bullish_count': bullish_count,
        'bearish_count': bearish_count,
        'total_indices': len(indices),
        'indices': index_sentiments,
        'timestamp': datetime.now().isoformat(),
    }
    
    _set_cache(cache_key, result)
    return result


def get_sentiment_adjustment(strategy: str = 'day_trading') -> Dict:
    """
    Get signal strength adjustment based on global sentiment
    
    Args:
        strategy: Trading strategy ('day_trading', 'swing', 'overnight')
    
    Returns:
        Dictionary with adjustment data
    """
    sentiment = calculate_global_sentiment()
    score = sentiment.get('score', 0)
    
    # Different strategies have different sensitivity to global sentiment
    sensitivity = {
        'day_trading': 0.3,   # Less sensitive (30%)
        'swing': 0.5,         # Moderate sensitivity (50%)
        'overnight': 0.6,     # Higher sensitivity (60%)
    }
    
    factor = sensitivity.get(strategy, 0.3)
    
    # Calculate adjustment
    # Positive sentiment can boost signal by up to +15%
    # Negative sentiment can reduce signal by up to -15%
    adjustment = (score / 100) * 15 * factor
    adjustment = round(max(min(adjustment, 15), -15), 1)
    
    # Risk level
    if score < -30:
        risk_level = 'high'
        risk_message = 'Risiko tinggi - Sentimen global negatif'
    elif score > 30:
        risk_level = 'low'
        risk_message = 'Risiko rendah - Sentimen global positif'
    else:
        risk_level = 'medium'
        risk_message = 'Risiko normal'
    
    return {
        'sentiment_score': score,
        'sentiment_label': sentiment.get('label'),
        'strength_adjustment': adjustment,
        'risk_level': risk_level,
        'risk_message': risk_message,
        'strategy': strategy,
        'apply_to_buy': adjustment > 0,
        'apply_to_sell': adjustment < 0,
    }


def get_overnight_sentiment() -> Dict:
    """
    Get sentiment specifically for overnight trading decisions
    
    Focuses on US markets (Dow, S&P) as they close before IDX opens
    
    Returns:
        Dictionary with overnight sentiment
    """
    us_indices = ['^DJI', '^GSPC']
    
    bullish = 0
    bearish = 0
    total_change = 0
    
    us_data = []
    for symbol in us_indices:
        data = get_index_data(symbol)
        if data:
            us_data.append(data)
            total_change += data.get('change_pct', 0)
            if data.get('change_pct', 0) > 0:
                bullish += 1
            else:
                bearish += 1
    
    avg_change = total_change / len(us_data) if us_data else 0
    
    if avg_change > 1:
        outlook = 'positive'
        message = 'US markets naik signifikan, ekspektasi gap up IHSG'
        signal_boost = 10
    elif avg_change > 0.3:
        outlook = 'slightly_positive'
        message = 'US markets menguat, potensi opening positif'
        signal_boost = 5
    elif avg_change > -0.3:
        outlook = 'neutral'
        message = 'US markets flat, opening normal'
        signal_boost = 0
    elif avg_change > -1:
        outlook = 'slightly_negative'
        message = 'US markets melemah, waspada tekanan jual pagi'
        signal_boost = -5
    else:
        outlook = 'negative'
        message = 'US markets turun signifikan, risiko gap down'
        signal_boost = -10
    
    return {
        'outlook': outlook,
        'message': message,
        'signal_boost': signal_boost,
        'avg_us_change': round(avg_change, 2),
        'us_data': us_data,
        'recommendation': 'BUY' if signal_boost > 0 else 'HOLD' if signal_boost >= -5 else 'AVOID',
        'timestamp': datetime.now().isoformat(),
    }


# Test function
if __name__ == '__main__':
    print("=== Global Markets Test ===\n")
    
    print("1. Individual Index (Dow Jones):")
    dow = get_index_data('^DJI')
    if dow:
        print(f"   {dow['name']}: {dow['price']} ({dow['change_pct']:+.2f}%)")
    
    print("\n2. All Global Indices:")
    indices = get_global_indices()
    for idx in indices:
        direction = "↑" if idx['direction'] == 'up' else "↓" if idx['direction'] == 'down' else "→"
        print(f"   {direction} {idx['name']}: {idx['price']} ({idx['change_pct']:+.2f}%)")
    
    print("\n3. Global Sentiment:")
    sentiment = calculate_global_sentiment()
    print(f"   Score: {sentiment['score']}")
    print(f"   Label: {sentiment['label']}")
    print(f"   Description: {sentiment['description']}")
    
    print("\n4. Sentiment Adjustment (Day Trading):")
    adj = get_sentiment_adjustment('day_trading')
    print(f"   Strength Adjustment: {adj['strength_adjustment']:+.1f}%")
    print(f"   Risk Level: {adj['risk_level']}")
    
    print("\n5. Overnight Sentiment:")
    overnight = get_overnight_sentiment()
    print(f"   Outlook: {overnight['outlook']}")
    print(f"   Message: {overnight['message']}")
    print(f"   Signal Boost: {overnight['signal_boost']:+d}%")
