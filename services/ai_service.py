"""
AI Service for Stock Recommendations using OpenRouter API
Supports multiple free AI models for stock analysis
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from cachetools import TTLCache
from openai import OpenAI


# Available free models on OpenRouter (verified working)
AVAILABLE_MODELS = {
    'mimo-v2': {
        'id': 'xiaomi/mimo-v2-flash:free',
        'name': 'Xiaomi MiMo V2 Flash',
        'description': 'Fast and accurate analysis',
        'icon': '⚡'
    },
    'llama-3.2': {
        'id': 'meta-llama/llama-3.2-3b-instruct:free',
        'name': 'Llama 3.2 3B',
        'description': 'Lightweight and fast',
        'icon': '🦙'
    },
    'hermes-3': {
        'id': 'nousresearch/hermes-3-llama-3.1-405b:free',
        'name': 'Hermes 3 Llama 405B',
        'description': 'Powerful reasoning model',
        'icon': '🧠'
    },
    'llama-3.1': {
        'id': 'meta-llama/llama-3.1-8b-instruct:free',
        'name': 'Llama 3.1 8B',
        'description': 'Balanced performance',
        'icon': '🤖'
    }
}


class AIStockAnalyzer:
    """AI-powered stock analysis using OpenRouter"""
    
    def __init__(self, api_key: str = None, default_model: str = None):
        """
        Initialize AI Stock Analyzer
        
        Args:
            api_key: OpenRouter API key (defaults to env var)
            default_model: Default model to use (defaults to gemini-flash)
        """
        self.api_key = api_key or os.getenv('OPENROUTER_API_KEY')
        self.default_model = default_model or os.getenv('OPENROUTER_DEFAULT_MODEL', 'xiaomi/mimo-v2-flash:free')
        self.site_url = os.getenv('OPENROUTER_SITE_URL', 'http://localhost:5000')
        self.app_name = os.getenv('OPENROUTER_APP_NAME', 'IDX Trading System')
        
        # Initialize OpenAI client with OpenRouter endpoint
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key,
        )
        
        # Cache for AI responses (5 minutes TTL)
        self.cache = TTLCache(maxsize=100, ttl=300)
    
    def get_available_models(self) -> List[Dict[str, str]]:
        """Get list of available AI models"""
        return [
            {
                'id': model['id'],
                'name': model['name'],
                'description': model['description'],
                'icon': model['icon']
            }
            for model in AVAILABLE_MODELS.values()
        ]
    
    def _create_analysis_prompt(self, symbol: str, stock_data: Dict[str, Any], indicators: Dict[str, Any]) -> str:
        """Create prompt for AI stock analysis"""
        
        # Extract key data
        current_price = stock_data.get('close', 0)
        volume = stock_data.get('volume', 0)
        
        # Technical indicators
        rsi = indicators.get('rsi', 'N/A')
        macd = indicators.get('macd', 'N/A')
        macd_signal = indicators.get('macd_signal', 'N/A')
        sma_20 = indicators.get('sma_20', 'N/A')
        sma_50 = indicators.get('sma_50', 'N/A')
        bb_upper = indicators.get('bb_upper', 'N/A')
        bb_lower = indicators.get('bb_lower', 'N/A')
        
        prompt = f"""Anda adalah seorang analis saham profesional untuk pasar saham Indonesia (IDX).

Analisis saham berikut dan berikan rekomendasi trading:

**Saham: {symbol}**
**Harga Saat Ini: Rp {current_price:,.0f}**
**Volume: {volume:,.0f}**

**Indikator Teknikal:**
- RSI (14): {rsi}
- MACD: {macd}
- MACD Signal: {macd_signal}
- SMA 20: {sma_20}
- SMA 50: {sma_50}
- Bollinger Bands Upper: {bb_upper}
- Bollinger Bands Lower: {bb_lower}

Berikan analisis dalam format JSON berikut:

{{
  "recommendation": "BUY/SELL/HOLD",
  "confidence": 0-100,
  "target_price": <harga target dalam Rupiah>,
  "stop_loss": <stop loss dalam Rupiah>,
  "risk_level": "LOW/MEDIUM/HIGH",
  "reasoning": "<penjelasan singkat 2-3 kalimat mengapa memberikan rekomendasi ini>",
  "key_signals": ["<sinyal 1>", "<sinyal 2>", "<sinyal 3>"],
  "time_horizon": "SHORT/MEDIUM/LONG",
  "entry_strategy": "<kapan waktu terbaik untuk entry>"
}}

Pastikan analisis Anda objektif, berdasarkan data teknikal, dan praktis untuk trader Indonesia.
Jawab HANYA dengan JSON, tanpa teks tambahan."""

        return prompt
    
    def analyze_stock(
        self, 
        symbol: str, 
        stock_data: Dict[str, Any], 
        indicators: Dict[str, Any],
        model: str = None
    ) -> Dict[str, Any]:
        """
        Analyze stock using AI
        
        Args:
            symbol: Stock symbol (e.g., "BBCA")
            stock_data: Dictionary with stock price data
            indicators: Dictionary with technical indicators
            model: AI model to use (defaults to default_model)
        
        Returns:
            Dictionary with AI analysis and recommendation
        """
        # Check cache
        cache_key = f"{symbol}_{model or self.default_model}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Create prompt
            prompt = self._create_analysis_prompt(symbol, stock_data, indicators)
            
            # Call OpenRouter API
            response = self.client.chat.completions.create(
                model=model or self.default_model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                extra_headers={
                    "HTTP-Referer": self.site_url,
                    "X-Title": self.app_name,
                }
            )
            
            # Parse response
            ai_response = response.choices[0].message.content
            
            # Try to extract JSON from response
            try:
                # Sometimes AI wraps JSON in markdown code blocks
                if '```json' in ai_response:
                    ai_response = ai_response.split('```json')[1].split('```')[0].strip()
                elif '```' in ai_response:
                    ai_response = ai_response.split('```')[1].split('```')[0].strip()
                
                analysis = json.loads(ai_response)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                analysis = {
                    'recommendation': 'HOLD',
                    'confidence': 50,
                    'target_price': stock_data.get('close', 0) * 1.05,
                    'stop_loss': stock_data.get('close', 0) * 0.97,
                    'risk_level': 'MEDIUM',
                    'reasoning': 'Analisis AI tidak dapat diproses dengan baik. Silakan coba lagi.',
                    'key_signals': [],
                    'time_horizon': 'MEDIUM',
                    'entry_strategy': 'Tunggu konfirmasi lebih lanjut'
                }
            
            # Add metadata
            analysis['symbol'] = symbol
            analysis['current_price'] = stock_data.get('close', 0)
            analysis['analyzed_at'] = datetime.now().isoformat()
            analysis['model_used'] = model or self.default_model
            
            # Cache result
            self.cache[cache_key] = analysis
            
            return analysis
            
        except Exception as e:
            # Return error response
            return {
                'error': True,
                'message': f'Gagal mendapatkan analisis AI: {str(e)}',
                'symbol': symbol,
                'recommendation': 'HOLD',
                'confidence': 0,
                'reasoning': 'Terjadi kesalahan saat menghubungi AI service.'
            }
    
    def analyze_multiple_stocks(
        self, 
        stocks_data: Dict[str, Dict[str, Any]],
        model: str = None,
        max_stocks: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple stocks
        
        Args:
            stocks_data: Dictionary of {symbol: {stock_data, indicators}}
            model: AI model to use
            max_stocks: Maximum number of stocks to analyze
        
        Returns:
            List of AI analyses
        """
        results = []
        
        for i, (symbol, data) in enumerate(stocks_data.items()):
            if i >= max_stocks:
                break
            
            stock_data = data.get('stock_data', {})
            indicators = data.get('indicators', {})
            
            analysis = self.analyze_stock(symbol, stock_data, indicators, model)
            results.append(analysis)
        
        return results
    
    def get_market_sentiment(self, top_stocks: List[str], model: str = None) -> Dict[str, Any]:
        """
        Get overall market sentiment analysis
        
        Args:
            top_stocks: List of top stock symbols to analyze
            model: AI model to use
        
        Returns:
            Dictionary with market sentiment analysis
        """
        cache_key = f"market_sentiment_{model or self.default_model}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            prompt = f"""Anda adalah analis pasar saham Indonesia (IDX).

Berikan analisis sentiment pasar secara keseluruhan berdasarkan kondisi terkini.

Saham-saham yang sedang populer: {', '.join(top_stocks[:10])}

Berikan analisis dalam format JSON:

{{
  "sentiment": "BULLISH/BEARISH/NEUTRAL",
  "confidence": 0-100,
  "key_trends": ["<trend 1>", "<trend 2>", "<trend 3>"],
  "opportunities": ["<peluang 1>", "<peluang 2>"],
  "risks": ["<risiko 1>", "<risiko 2>"],
  "recommendation": "<rekomendasi strategi trading untuk kondisi pasar saat ini>",
  "sectors_to_watch": ["<sektor 1>", "<sektor 2>"]
}}

Jawab HANYA dengan JSON, tanpa teks tambahan."""

            response = self.client.chat.completions.create(
                model=model or self.default_model,
                messages=[{"role": "user", "content": prompt}],
                extra_headers={
                    "HTTP-Referer": self.site_url,
                    "X-Title": self.app_name,
                }
            )
            
            ai_response = response.choices[0].message.content
            
            # Parse JSON
            if '```json' in ai_response:
                ai_response = ai_response.split('```json')[1].split('```')[0].strip()
            elif '```' in ai_response:
                ai_response = ai_response.split('```')[1].split('```')[0].strip()
            
            sentiment = json.loads(ai_response)
            sentiment['analyzed_at'] = datetime.now().isoformat()
            sentiment['model_used'] = model or self.default_model
            
            # Cache result
            self.cache[cache_key] = sentiment
            
            return sentiment
            
        except Exception as e:
            return {
                'error': True,
                'message': f'Gagal mendapatkan sentiment pasar: {str(e)}',
                'sentiment': 'NEUTRAL',
                'confidence': 0
            }
    
    def analyze_dividend_investment(
        self,
        symbol: str,
        dividend_data: Dict[str, Any],
        model: str = None
    ) -> Dict[str, Any]:
        """
        Analyze dividend investment potential using AI
        
        Args:
            symbol: Stock symbol
            dividend_data: Dividend data from dividend_fetcher
            model: AI model to use
        
        Returns:
            AI analysis with investment rating and recommendations
        """
        cache_key = f"dividend_analysis_{symbol}_{model or self.default_model}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            metrics = dividend_data.get('metrics', {})
            current_price = dividend_data.get('current_price', 0)
            dividends = dividend_data.get('dividends', [])
            
            # Create prompt
            prompt = f"""Anda adalah analis investasi dividen profesional untuk pasar saham Indonesia (IDX).

Analisis potensi investasi dividen untuk saham berikut:

**Saham: {symbol}**
**Harga Saat Ini: Rp {current_price:,.0f}**

**Data Dividen:**
- Dividend Yield Saat Ini: {metrics.get('current_yield', 0)}%
- Rata-rata Yield: {metrics.get('avg_yield', 0)}%
- Growth Rate (CAGR): {metrics.get('growth_rate', 0)}%
- Konsistensi Pembayaran: {metrics.get('consistency', 'UNKNOWN')}
- Frekuensi: {metrics.get('payout_frequency', 'Unknown')}
- Total Dividen Dibayar: Rp {metrics.get('total_dividends', 0):,.0f}
- Tahun Data: {metrics.get('years_of_data', 0)} tahun
- Jumlah Pembayaran: {metrics.get('dividend_count', 0)} kali

**Dividen Terbaru:**
{self._format_recent_dividends(dividends[:5])}

Berikan analisis dalam format JSON:

{{
  "investment_rating": "EXCELLENT/GOOD/FAIR/POOR",
  "confidence": 0-100,
  "reasoning": "<penjelasan 2-3 kalimat mengapa memberikan rating ini>",
  "pros": ["<keunggulan 1>", "<keunggulan 2>", "<keunggulan 3>"],
  "cons": ["<kekurangan 1>", "<kekurangan 2>"],
  "recommendation": "<rekomendasi investasi untuk investor jangka panjang>",
  "sustainability": "HIGH/MEDIUM/LOW",
  "ideal_for": "<tipe investor yang cocok>",
  "risk_level": "LOW/MEDIUM/HIGH"
}}

Fokus pada: konsistensi dividen, pertumbuhan, yield vs market average, dan sustainability.
Jawab HANYA dengan JSON, tanpa teks tambahan."""

            response = self.client.chat.completions.create(
                model=model or self.default_model,
                messages=[{"role": "user", "content": prompt}],
                extra_headers={
                    "HTTP-Referer": self.site_url,
                    "X-Title": self.app_name,
                }
            )
            
            ai_response = response.choices[0].message.content
            
            # Parse JSON
            if '```json' in ai_response:
                ai_response = ai_response.split('```json')[1].split('```')[0].strip()
            elif '```' in ai_response:
                ai_response = ai_response.split('```')[1].split('```')[0].strip()
            
            analysis = json.loads(ai_response)
            
            # Add metadata
            analysis['symbol'] = symbol
            analysis['current_yield'] = metrics.get('current_yield', 0)
            analysis['growth_rate'] = metrics.get('growth_rate', 0)
            analysis['analyzed_at'] = datetime.now().isoformat()
            analysis['model_used'] = model or self.default_model
            
            # Cache result
            self.cache[cache_key] = analysis
            
            return analysis
            
        except Exception as e:
            return {
                'error': True,
                'message': f'Gagal mendapatkan analisis dividen: {str(e)}',
                'symbol': symbol,
                'investment_rating': 'UNKNOWN',
                'confidence': 0
            }
    
    def _format_recent_dividends(self, dividends: List[Dict]) -> str:
        """Format recent dividends for prompt"""
        if not dividends:
            return "Tidak ada data dividen terbaru"
        
        lines = []
        for div in dividends:
            lines.append(f"- {div['date']}: Rp {div['amount']:,.0f}")
        
        return "\n".join(lines)
    
    def analyze_dividend_comparison(
        self,
        comparison_data: List[Dict[str, Any]],
        model: str = None
    ) -> Dict[str, Any]:
        """
        Analyze comparison of multiple dividend stocks using AI
        
        Args:
            comparison_data: List of dividend summaries from compare_dividends
            model: AI model to use
        
        Returns:
            AI analysis with beginner-friendly interpretation
        """
        cache_key = f"dividend_comparison_{len(comparison_data)}_{model or self.default_model}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Format comparison data for prompt
            stocks_info = []
            for stock in comparison_data:
                if stock.get('has_dividends'):
                    stocks_info.append(
                        f"- {stock['symbol']}: Yield {stock['current_yield']}%, "
                        f"Growth {stock['growth_rate']}%, "
                        f"Consistency {stock['consistency']}, "
                        f"Frequency {stock['frequency']}"
                    )
                else:
                    stocks_info.append(f"- {stock['symbol']}: Tidak ada dividen")
            
            stocks_text = "\n".join(stocks_info)
            
            prompt = f"""Anda adalah konsultan investasi dividen untuk pemula di pasar saham Indonesia (IDX).

Analisis perbandingan dividen dari beberapa saham berikut:

{stocks_text}

Berikan analisis dalam format JSON yang mudah dipahami pemula:

{{
  "best_for_yield": "<symbol saham dengan yield terbaik>",
  "best_for_growth": "<symbol saham dengan pertumbuhan terbaik>",
  "best_for_consistency": "<symbol saham paling konsisten>",
  "recommendation": "<rekomendasi untuk pemula dalam 2-3 kalimat>",
  "summary": "<ringkasan perbandingan yang mudah dipahami>",
  "tips": ["<tip 1 untuk pemula>", "<tip 2>", "<tip 3>"]
}}

Fokus pada penjelasan yang sederhana dan praktis untuk investor pemula.
Jawab HANYA dengan JSON, tanpa teks tambahan."""

            response = self.client.chat.completions.create(
                model=model or self.default_model,
                messages=[{"role": "user", "content": prompt}],
                extra_headers={
                    "HTTP-Referer": self.site_url,
                    "X-Title": self.app_name,
                }
            )
            
            ai_response = response.choices[0].message.content
            
            # Parse JSON
            if '```json' in ai_response:
                ai_response = ai_response.split('```json')[1].split('```')[0].strip()
            elif '```' in ai_response:
                ai_response = ai_response.split('```')[1].split('```')[0].strip()
            
            analysis = json.loads(ai_response)
            analysis['analyzed_at'] = datetime.now().isoformat()
            analysis['model_used'] = model or self.default_model
            
            # Cache result
            self.cache[cache_key] = analysis
            
            return analysis
            
        except Exception as e:
            return {
                'error': True,
                'message': f'Gagal mendapatkan analisis perbandingan: {str(e)}',
                'recommendation': 'Silakan coba lagi'
            }


# Global instance
_ai_analyzer = None

def get_ai_analyzer() -> AIStockAnalyzer:
    """Get or create global AI analyzer instance"""
    global _ai_analyzer
    if _ai_analyzer is None:
        _ai_analyzer = AIStockAnalyzer()
    return _ai_analyzer
