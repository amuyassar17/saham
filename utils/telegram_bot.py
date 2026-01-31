"""
Telegram Bot for Stock Trading Alerts
"""
import asyncio
from telegram import Bot
from telegram.error import TelegramError
from typing import Dict, List, Optional
import logging
from datetime import datetime

import sys
sys.path.append('..')
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Send trading alerts via Telegram"""
    
    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.bot_token = bot_token or TELEGRAM_BOT_TOKEN
        self.chat_id = chat_id or TELEGRAM_CHAT_ID
        self.bot = None
        
        if self.bot_token:
            self.bot = Bot(token=self.bot_token)
    
    async def send_message(self, message: str, parse_mode: str = 'HTML') -> bool:
        """Send a message to Telegram"""
        if not self.bot or not self.chat_id:
            logger.warning("Telegram not configured")
            return False
        
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=parse_mode
            )
            return True
        except TelegramError as e:
            logger.error(f"Telegram error: {e}")
            return False
    
    def send_message_sync(self, message: str, parse_mode: str = 'HTML') -> bool:
        """Synchronous wrapper for send_message"""
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.send_message(message, parse_mode))
    
    def format_signal_message(self, signal: Dict) -> str:
        """Format trading signal for Telegram"""
        emoji = "🟢" if signal['signal_type'] == 'BUY' else "🔴" if signal['signal_type'] == 'SELL' else "⚪"
        
        strategy_names = {
            'day_trading': '📊 Day Trading',
            'swing': '📈 Swing Trading',
            'overnight': '🌙 Overnight',
        }
        strategy_name = strategy_names.get(signal['strategy'], signal['strategy'])
        
        message = f"""
{emoji} <b>SINYAL {signal['signal_type']}</b> - {signal['symbol']}
━━━━━━━━━━━━━━━━━━

📋 <b>Strategi:</b> {strategy_name}
💪 <b>Kekuatan:</b> {signal['strength']}%

💰 <b>Harga Saat Ini:</b> Rp {signal.get('current_price', 0):,.0f}
🎯 <b>Entry:</b> Rp {signal.get('entry_price', 0):,.0f}
✅ <b>Take Profit:</b> Rp {signal.get('take_profit', 0):,.0f}
🛑 <b>Stop Loss:</b> Rp {signal.get('stop_loss', 0):,.0f}

📊 <b>Risk/Reward:</b> 1:{signal.get('risk_reward_ratio', 0)}
📉 <b>RSI:</b> {signal.get('rsi', 'N/A'):.1f}
📦 <b>Volume Ratio:</b> {signal.get('volume_ratio', 1):.1f}x

📝 <b>Catatan:</b>
{signal.get('notes', '')}

⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} WIB
"""
        return message
    
    def format_recommendation_summary(self, recommendations: List[Dict], strategy: str) -> str:
        """Format multiple recommendations as summary"""
        strategy_names = {
            'day_trading': '📊 REKOMENDASI DAY TRADING',
            'swing': '📈 REKOMENDASI SWING TRADING',
            'overnight': '🌙 REKOMENDASI OVERNIGHT',
        }
        
        title = strategy_names.get(strategy, f'REKOMENDASI {strategy.upper()}')
        
        if not recommendations:
            return f"""
{title}
━━━━━━━━━━━━━━━━━━
❌ Tidak ada rekomendasi saat ini
⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} WIB
"""
        
        message = f"""
{title}
━━━━━━━━━━━━━━━━━━
"""
        
        for i, rec in enumerate(recommendations, 1):
            message += f"""
<b>#{i} {rec['symbol']}</b> | Strength: {rec['strength']}%
   Entry: Rp {rec.get('entry_price', 0):,.0f}
   TP: Rp {rec.get('take_profit', 0):,.0f} | SL: Rp {rec.get('stop_loss', 0):,.0f}
"""
        
        message += f"""
━━━━━━━━━━━━━━━━━━
⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} WIB
"""
        return message
    
    def send_daily_summary(self, day_trading: List[Dict], swing: List[Dict], overnight: List[Dict]) -> bool:
        """Send daily trading recommendations summary"""
        message = f"""
🇮🇩 <b>RANGKUMAN REKOMENDASI HARIAN</b>
📅 {datetime.now().strftime('%A, %d %B %Y')}
━━━━━━━━━━━━━━━━━━

📊 <b>DAY TRADING (Top 3):</b>
"""
        
        if day_trading:
            for rec in day_trading[:3]:
                message += f"• {rec['symbol']}: Entry Rp{rec.get('entry_price', 0):,.0f} | TP Rp{rec.get('take_profit', 0):,.0f}\n"
        else:
            message += "• Tidak ada rekomendasi\n"
        
        message += "\n📈 <b>SWING TRADING:</b>\n"
        
        if swing:
            for rec in swing[:3]:
                message += f"• {rec['symbol']}: Entry Rp{rec.get('entry_price', 0):,.0f} | TP Rp{rec.get('take_profit', 0):,.0f}\n"
        else:
            message += "• Tidak ada rekomendasi\n"
        
        message += "\n🌙 <b>OVERNIGHT:</b>\n"
        
        if overnight:
            for rec in overnight[:3]:
                message += f"• {rec['symbol']}: Entry Rp{rec.get('entry_price', 0):,.0f} | TP Rp{rec.get('take_profit', 0):,.0f}\n"
        else:
            message += "• Tidak ada rekomendasi\n"
        
        message += f"""
━━━━━━━━━━━━━━━━━━
⚠️ <i>Disclaimer: Ini bukan ajakan beli/jual. 
Lakukan riset sendiri sebelum trading.</i>
"""
        
        return self.send_message_sync(message)
    
    def send_alert(self, signal: Dict) -> bool:
        """Send single signal alert"""
        message = self.format_signal_message(signal)
        return self.send_message_sync(message)
    
    def send_market_open_alert(self) -> bool:
        """Send market open notification"""
        message = """
🔔 <b>MARKET OPEN</b>
━━━━━━━━━━━━━━━━━━

🇮🇩 Bursa Efek Indonesia sudah BUKA!

⏰ Sesi 1: 09:00 - 11:30 WIB
⏰ Sesi 2: 13:30 - 15:00 WIB

📊 Waktu yang baik untuk entry Day Trading!
"""
        return self.send_message_sync(message)
    
    def send_afternoon_alert(self) -> bool:
        """Send afternoon alert for overnight positions"""
        message = """
🌅 <b>WAKTU ENTRY OVERNIGHT</b>
━━━━━━━━━━━━━━━━━━

⏰ Pukul 15:00 WIB - Waktu ideal untuk:
• Review saham untuk posisi overnight
• Entry sebelum market tutup

🔍 Check rekomendasi overnight di dashboard!
"""
        return self.send_message_sync(message)


# Singleton instance
telegram_notifier = TelegramNotifier()


# Convenience functions
def send_telegram_alert(signal: Dict) -> bool:
    """Send trading signal to Telegram"""
    return telegram_notifier.send_alert(signal)


def send_daily_recommendations(day: List, swing: List, overnight: List) -> bool:
    """Send daily recommendation summary"""
    return telegram_notifier.send_daily_summary(day, swing, overnight)
