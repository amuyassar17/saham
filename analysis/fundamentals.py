"""
Fundamental Analysis Module for Indonesian Stocks
Fetches and analyzes fundamental data from Yahoo Finance
"""
import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, Optional, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FundamentalAnalyzer:
    """Analyze stock fundamentals using Yahoo Finance data"""
    
    def __init__(self, symbol: str):
        """Initialize with stock symbol (without .JK suffix)"""
        self.symbol = symbol.upper()
        self.ticker_symbol = f"{self.symbol}.JK"
        self.ticker = None
        self.info = {}
        self._load_data()
    
    def _load_data(self):
        """Load fundamental data from Yahoo Finance"""
        try:
            self.ticker = yf.Ticker(self.ticker_symbol)
            self.info = self.ticker.info or {}
        except Exception as e:
            logger.error(f"Error loading fundamental data for {self.symbol}: {e}")
            self.info = {}
    
    def get_valuation_ratios(self) -> Dict:
        """Get valuation ratios (P/E, P/B, P/S, PEG)"""
        return {
            'pe_ratio': self._safe_get('trailingPE'),
            'forward_pe': self._safe_get('forwardPE'),
            'pb_ratio': self._safe_get('priceToBook'),
            'ps_ratio': self._safe_get('priceToSalesTrailing12Months'),
            'peg_ratio': self._safe_get('pegRatio'),
            'enterprise_value': self._safe_get('enterpriseValue'),
            'ev_to_revenue': self._safe_get('enterpriseToRevenue'),
            'ev_to_ebitda': self._safe_get('enterpriseToEbitda'),
        }
    
    def get_profitability_ratios(self) -> Dict:
        """Get profitability ratios (ROE, ROA, Margins)"""
        return {
            'roe': self._safe_get_percent('returnOnEquity'),
            'roa': self._safe_get_percent('returnOnAssets'),
            'profit_margin': self._safe_get_percent('profitMargins'),
            'operating_margin': self._safe_get_percent('operatingMargins'),
            'gross_margin': self._safe_get_percent('grossMargins'),
            'ebitda_margin': self._calculate_ebitda_margin(),
        }
    
    def get_financial_health(self) -> Dict:
        """Get financial health metrics (Debt, Liquidity)"""
        return {
            'debt_to_equity': self._safe_get('debtToEquity'),
            'current_ratio': self._safe_get('currentRatio'),
            'quick_ratio': self._safe_get('quickRatio'),
            'total_debt': self._safe_get('totalDebt'),
            'total_cash': self._safe_get('totalCash'),
            'cash_per_share': self._safe_get('totalCashPerShare'),
            'book_value': self._safe_get('bookValue'),
        }
    
    def get_dividend_info(self) -> Dict:
        """Get dividend information"""
        return {
            'dividend_yield': self._safe_get_percent('dividendYield'),
            'dividend_rate': self._safe_get('dividendRate'),
            'payout_ratio': self._safe_get_percent('payoutRatio'),
            'ex_dividend_date': self._safe_get('exDividendDate'),
            'five_year_avg_dividend_yield': self._safe_get('fiveYearAvgDividendYield'),
        }
    
    def get_growth_metrics(self) -> Dict:
        """Get growth metrics"""
        return {
            'revenue_growth': self._safe_get_percent('revenueGrowth'),
            'earnings_growth': self._safe_get_percent('earningsGrowth'),
            'earnings_quarterly_growth': self._safe_get_percent('earningsQuarterlyGrowth'),
            'revenue_per_share': self._safe_get('revenuePerShare'),
        }
    
    def get_per_share_data(self) -> Dict:
        """Get per share data (EPS, Revenue, Book Value)"""
        return {
            'eps_trailing': self._safe_get('trailingEps'),
            'eps_forward': self._safe_get('forwardEps'),
            'book_value_per_share': self._safe_get('bookValue'),
            'revenue_per_share': self._safe_get('revenuePerShare'),
            'cash_per_share': self._safe_get('totalCashPerShare'),
        }
    
    def get_market_data(self) -> Dict:
        """Get market data (Market Cap, Shares, Float)"""
        return {
            'market_cap': self._safe_get('marketCap'),
            'shares_outstanding': self._safe_get('sharesOutstanding'),
            'float_shares': self._safe_get('floatShares'),
            'shares_short': self._safe_get('sharesShort'),
            'short_ratio': self._safe_get('shortRatio'),
            'beta': self._safe_get('beta'),
            '52_week_high': self._safe_get('fiftyTwoWeekHigh'),
            '52_week_low': self._safe_get('fiftyTwoWeekLow'),
            '50_day_average': self._safe_get('fiftyDayAverage'),
            '200_day_average': self._safe_get('twoHundredDayAverage'),
        }
    
    def get_company_info(self) -> Dict:
        """Get company information"""
        return {
            'name': self._safe_get('longName') or self._safe_get('shortName'),
            'sector': self._safe_get('sector'),
            'industry': self._safe_get('industry'),
            'employees': self._safe_get('fullTimeEmployees'),
            'website': self._safe_get('website'),
            'description': self._safe_get('longBusinessSummary'),
            'country': self._safe_get('country'),
            'city': self._safe_get('city'),
        }
    
    def get_full_analysis(self) -> Dict:
        """Get complete fundamental analysis"""
        return {
            'symbol': self.symbol,
            'company': self.get_company_info(),
            'market': self.get_market_data(),
            'valuation': self.get_valuation_ratios(),
            'profitability': self.get_profitability_ratios(),
            'financial_health': self.get_financial_health(),
            'dividend': self.get_dividend_info(),
            'growth': self.get_growth_metrics(),
            'per_share': self.get_per_share_data(),
            'score': self.calculate_fundamental_score(),
        }
    
    def calculate_fundamental_score(self) -> Dict:
        """Calculate a fundamental score based on key metrics"""
        score = 0
        max_score = 100
        details = []
        
        # Valuation (25 points)
        pe = self._safe_get('trailingPE')
        if pe:
            if pe < 10:
                score += 25
                details.append("P/E < 10 (Undervalued)")
            elif pe < 15:
                score += 20
                details.append("P/E < 15 (Fair Value)")
            elif pe < 25:
                score += 10
                details.append("P/E < 25 (Moderate)")
            else:
                details.append("P/E > 25 (Overvalued)")
        
        pb = self._safe_get('priceToBook')
        if pb:
            if pb < 1:
                score += 15
                details.append("P/B < 1 (Below Book Value)")
            elif pb < 2:
                score += 10
                details.append("P/B < 2 (Fair)")
            elif pb < 3:
                score += 5
                details.append("P/B < 3 (Moderate)")
        
        # Profitability (25 points)
        roe = self.info.get('returnOnEquity')
        if roe:
            if roe > 0.20:
                score += 15
                details.append("ROE > 20% (Excellent)")
            elif roe > 0.15:
                score += 10
                details.append("ROE > 15% (Good)")
            elif roe > 0.10:
                score += 5
                details.append("ROE > 10% (Fair)")
        
        profit_margin = self.info.get('profitMargins')
        if profit_margin:
            if profit_margin > 0.20:
                score += 10
                details.append("Profit Margin > 20% (Excellent)")
            elif profit_margin > 0.10:
                score += 7
                details.append("Profit Margin > 10% (Good)")
            elif profit_margin > 0.05:
                score += 3
                details.append("Profit Margin > 5% (Fair)")
        
        # Financial Health (25 points)
        current_ratio = self._safe_get('currentRatio')
        if current_ratio:
            if current_ratio > 2:
                score += 10
                details.append("Current Ratio > 2 (Strong Liquidity)")
            elif current_ratio > 1.5:
                score += 7
                details.append("Current Ratio > 1.5 (Good Liquidity)")
            elif current_ratio > 1:
                score += 3
                details.append("Current Ratio > 1 (Adequate)")
        
        debt_to_equity = self._safe_get('debtToEquity')
        if debt_to_equity is not None:
            if debt_to_equity < 50:
                score += 15
                details.append("D/E < 0.5 (Low Debt)")
            elif debt_to_equity < 100:
                score += 10
                details.append("D/E < 1 (Moderate Debt)")
            elif debt_to_equity < 200:
                score += 5
                details.append("D/E < 2 (High Debt)")
        
        # Dividend (15 points)
        dividend_yield = self.info.get('dividendYield')
        if dividend_yield:
            if dividend_yield > 0.05:
                score += 15
                details.append("Dividend Yield > 5% (High)")
            elif dividend_yield > 0.03:
                score += 10
                details.append("Dividend Yield > 3% (Good)")
            elif dividend_yield > 0.01:
                score += 5
                details.append("Dividend Yield > 1% (Moderate)")
        
        # Growth (10 points)
        revenue_growth = self.info.get('revenueGrowth')
        if revenue_growth:
            if revenue_growth > 0.20:
                score += 10
                details.append("Revenue Growth > 20% (High Growth)")
            elif revenue_growth > 0.10:
                score += 7
                details.append("Revenue Growth > 10% (Growing)")
            elif revenue_growth > 0:
                score += 3
                details.append("Revenue Growth > 0% (Positive)")
        
        # Determine rating
        if score >= 70:
            rating = "STRONG BUY"
            rating_color = "green"
        elif score >= 55:
            rating = "BUY"
            rating_color = "lime"
        elif score >= 40:
            rating = "HOLD"
            rating_color = "yellow"
        elif score >= 25:
            rating = "SELL"
            rating_color = "orange"
        else:
            rating = "STRONG SELL"
            rating_color = "red"
        
        return {
            'score': score,
            'max_score': max_score,
            'percentage': round(score / max_score * 100, 1),
            'rating': rating,
            'rating_color': rating_color,
            'details': details,
        }
    
    def _safe_get(self, key: str, default=None):
        """Safely get value from info dict"""
        value = self.info.get(key, default)
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return default
        return value
    
    def _safe_get_percent(self, key: str):
        """Get percentage value and convert to readable format"""
        value = self._safe_get(key)
        if value is not None:
            return round(value * 100, 2)
        return None
    
    def _calculate_ebitda_margin(self):
        """Calculate EBITDA margin"""
        ebitda = self._safe_get('ebitda')
        revenue = self._safe_get('totalRevenue')
        if ebitda and revenue and revenue > 0:
            return round((ebitda / revenue) * 100, 2)
        return None


def get_fundamental_analysis(symbol: str) -> Dict:
    """Get fundamental analysis for a stock"""
    analyzer = FundamentalAnalyzer(symbol)
    return analyzer.get_full_analysis()


def compare_fundamentals(symbols: List[str]) -> List[Dict]:
    """Compare fundamentals of multiple stocks"""
    results = []
    for symbol in symbols:
        try:
            analyzer = FundamentalAnalyzer(symbol)
            data = {
                'symbol': symbol,
                'name': analyzer.get_company_info().get('name', symbol),
                'pe_ratio': analyzer.get_valuation_ratios().get('pe_ratio'),
                'pb_ratio': analyzer.get_valuation_ratios().get('pb_ratio'),
                'roe': analyzer.get_profitability_ratios().get('roe'),
                'profit_margin': analyzer.get_profitability_ratios().get('profit_margin'),
                'dividend_yield': analyzer.get_dividend_info().get('dividend_yield'),
                'debt_to_equity': analyzer.get_financial_health().get('debt_to_equity'),
                'score': analyzer.calculate_fundamental_score(),
            }
            results.append(data)
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
    
    # Sort by score
    results.sort(key=lambda x: x.get('score', {}).get('score', 0), reverse=True)
    return results


def screen_by_fundamentals(symbols: List[str], criteria: Dict = None) -> List[Dict]:
    """Screen stocks by fundamental criteria"""
    if criteria is None:
        criteria = {
            'max_pe': 20,
            'max_pb': 3,
            'min_roe': 10,
            'min_dividend_yield': 2,
            'max_debt_to_equity': 100,
        }
    
    results = []
    for symbol in symbols:
        try:
            analyzer = FundamentalAnalyzer(symbol)
            valuation = analyzer.get_valuation_ratios()
            profitability = analyzer.get_profitability_ratios()
            dividend = analyzer.get_dividend_info()
            health = analyzer.get_financial_health()
            
            # Check criteria
            pe = valuation.get('pe_ratio')
            pb = valuation.get('pb_ratio')
            roe = profitability.get('roe')
            div_yield = dividend.get('dividend_yield')
            debt_equity = health.get('debt_to_equity')
            
            passes = True
            
            if criteria.get('max_pe') and pe and pe > criteria['max_pe']:
                passes = False
            if criteria.get('max_pb') and pb and pb > criteria['max_pb']:
                passes = False
            if criteria.get('min_roe') and roe and roe < criteria['min_roe']:
                passes = False
            if criteria.get('min_dividend_yield') and div_yield and div_yield < criteria['min_dividend_yield']:
                passes = False
            if criteria.get('max_debt_to_equity') and debt_equity and debt_equity > criteria['max_debt_to_equity']:
                passes = False
            
            if passes:
                results.append({
                    'symbol': symbol,
                    'name': analyzer.get_company_info().get('name', symbol),
                    'pe_ratio': pe,
                    'pb_ratio': pb,
                    'roe': roe,
                    'dividend_yield': div_yield,
                    'debt_to_equity': debt_equity,
                    'score': analyzer.calculate_fundamental_score(),
                })
        except Exception as e:
            logger.error(f"Error screening {symbol}: {e}")
    
    # Sort by score
    results.sort(key=lambda x: x.get('score', {}).get('score', 0), reverse=True)
    return results
