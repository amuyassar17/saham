"""
Market Hours Utility for Indonesian Stock Exchange (IDX)
Check trading hours and market status
"""
from datetime import datetime, time, date, timedelta
import pytz

# Indonesian timezone
WIB = pytz.timezone('Asia/Jakarta')

# IDX Trading Hours (WIB)
MARKET_OPEN_TIME = time(9, 0)      # 09:00 WIB
SESSION_1_END = time(11, 30)       # 11:30 WIB (end of session 1)
LUNCH_END = time(13, 30)           # 13:30 WIB (lunch break ends)
MARKET_CLOSE_TIME = time(15, 50)   # 15:50 WIB (pre-closing)
AFTER_HOURS_END = time(16, 15)     # 16:15 WIB (post-trading ends)

# Indonesian National Holidays 2024-2026 (approximate dates)
# Note: This should be updated annually or fetched from an external source
HOLIDAYS_2024 = [
    date(2024, 1, 1),   # New Year
    date(2024, 2, 8),   # Imlek
    date(2024, 3, 11),  # Nyepi
    date(2024, 3, 29),  # Good Friday
    date(2024, 4, 10),  # Idul Fitri
    date(2024, 4, 11),  # Idul Fitri
    date(2024, 5, 1),   # Labor Day
    date(2024, 5, 9),   # Ascension Day
    date(2024, 5, 23),  # Waisak
    date(2024, 6, 1),   # Pancasila Day
    date(2024, 6, 17),  # Idul Adha
    date(2024, 7, 7),   # Islamic New Year
    date(2024, 8, 17),  # Independence Day
    date(2024, 9, 16),  # Maulid Nabi
    date(2024, 12, 25), # Christmas
]

HOLIDAYS_2025 = [
    date(2025, 1, 1),   # New Year
    date(2025, 1, 29),  # Imlek
    date(2025, 3, 29),  # Nyepi
    date(2025, 3, 31),  # Idul Fitri
    date(2025, 4, 1),   # Idul Fitri
    date(2025, 4, 18),  # Good Friday
    date(2025, 5, 1),   # Labor Day
    date(2025, 5, 12),  # Waisak
    date(2025, 5, 29),  # Ascension Day
    date(2025, 6, 1),   # Pancasila Day
    date(2025, 6, 6),   # Idul Adha
    date(2025, 6, 27),  # Islamic New Year
    date(2025, 8, 17),  # Independence Day
    date(2025, 9, 5),   # Maulid Nabi
    date(2025, 12, 25), # Christmas
]

HOLIDAYS_2026 = [
    date(2026, 1, 1),   # New Year
    date(2026, 2, 17),  # Imlek
    date(2026, 3, 19),  # Nyepi
    date(2026, 3, 20),  # Idul Fitri
    date(2026, 3, 21),  # Idul Fitri
    date(2026, 4, 3),   # Good Friday
    date(2026, 5, 1),   # Labor Day
    date(2026, 5, 14),  # Ascension Day
    date(2026, 5, 1),   # Waisak
    date(2026, 5, 27),  # Idul Adha
    date(2026, 6, 1),   # Pancasila Day
    date(2026, 6, 16),  # Islamic New Year
    date(2026, 8, 17),  # Independence Day
    date(2026, 8, 25),  # Maulid Nabi
    date(2026, 12, 25), # Christmas
]

ALL_HOLIDAYS = set(HOLIDAYS_2024 + HOLIDAYS_2025 + HOLIDAYS_2026)


def get_current_wib_time() -> datetime:
    """Get current time in WIB timezone"""
    return datetime.now(WIB)


def is_trading_day(check_date: date = None) -> bool:
    """
    Check if a date is a trading day (not weekend, not holiday)
    
    Args:
        check_date: Date to check (default: today)
    
    Returns:
        True if trading day, False otherwise
    """
    if check_date is None:
        check_date = get_current_wib_time().date()
    
    # Check weekend (Saturday = 5, Sunday = 6)
    if check_date.weekday() >= 5:
        return False
    
    # Check holidays
    if check_date in ALL_HOLIDAYS:
        return False
    
    return True


def is_market_open() -> bool:
    """
    Check if market is currently open for trading
    
    Returns:
        True if market is open, False otherwise
    """
    now = get_current_wib_time()
    current_time = now.time()
    
    # Check if it's a trading day
    if not is_trading_day(now.date()):
        return False
    
    # Check if within trading hours
    if current_time < MARKET_OPEN_TIME:
        return False
    
    if current_time >= MARKET_CLOSE_TIME:
        return False
    
    # Check if in lunch break (11:30 - 13:30)
    if SESSION_1_END <= current_time < LUNCH_END:
        return False
    
    return True


def get_market_status() -> dict:
    """
    Get detailed market status
    
    Returns:
        Dictionary with market status information
    """
    now = get_current_wib_time()
    current_time = now.time()
    current_date = now.date()
    
    status = {
        'current_time': now.strftime('%Y-%m-%d %H:%M:%S WIB'),
        'is_trading_day': is_trading_day(current_date),
        'is_market_open': False,
        'session': None,
        'status': 'closed',
        'status_id': 'closed',
        'message': '',
        'next_event': None,
        'next_event_time': None,
    }
    
    # Not a trading day
    if not status['is_trading_day']:
        if current_date.weekday() >= 5:
            status['message'] = 'Market tutup - Akhir pekan'
            status['status_id'] = 'weekend'
        else:
            status['message'] = 'Market tutup - Hari libur'
            status['status_id'] = 'holiday'
        
        next_day = get_next_trading_day(current_date)
        status['next_event'] = 'Market buka'
        status['next_event_time'] = datetime.combine(next_day, MARKET_OPEN_TIME).strftime('%Y-%m-%d %H:%M WIB')
        return status
    
    # Before market open
    if current_time < MARKET_OPEN_TIME:
        status['status'] = 'pre_market'
        status['status_id'] = 'pre_market'
        status['message'] = 'Menunggu market buka (09:00 WIB)'
        status['next_event'] = 'Market buka'
        status['next_event_time'] = datetime.combine(current_date, MARKET_OPEN_TIME).strftime('%Y-%m-%d %H:%M WIB')
        return status
    
    # Session 1 (09:00 - 11:30)
    if MARKET_OPEN_TIME <= current_time < SESSION_1_END:
        status['is_market_open'] = True
        status['session'] = 1
        status['status'] = 'open'
        status['status_id'] = 'session_1'
        status['message'] = 'Market buka - Sesi 1'
        status['next_event'] = 'Istirahat siang'
        status['next_event_time'] = datetime.combine(current_date, SESSION_1_END).strftime('%Y-%m-%d %H:%M WIB')
        return status
    
    # Lunch break (11:30 - 13:30)
    if SESSION_1_END <= current_time < LUNCH_END:
        status['status'] = 'lunch_break'
        status['status_id'] = 'lunch_break'
        status['message'] = 'Istirahat siang (11:30 - 13:30)'
        status['next_event'] = 'Sesi 2 dimulai'
        status['next_event_time'] = datetime.combine(current_date, LUNCH_END).strftime('%Y-%m-%d %H:%M WIB')
        return status
    
    # Session 2 (13:30 - 15:50)
    if LUNCH_END <= current_time < MARKET_CLOSE_TIME:
        status['is_market_open'] = True
        status['session'] = 2
        status['status'] = 'open'
        status['status_id'] = 'session_2'
        status['message'] = 'Market buka - Sesi 2'
        status['next_event'] = 'Market tutup'
        status['next_event_time'] = datetime.combine(current_date, MARKET_CLOSE_TIME).strftime('%Y-%m-%d %H:%M WIB')
        return status
    
    # After market close
    if current_time >= MARKET_CLOSE_TIME:
        status['status'] = 'after_hours'
        status['status_id'] = 'after_hours'
        status['message'] = 'Market sudah tutup'
        
        next_day = get_next_trading_day(current_date + timedelta(days=1))
        status['next_event'] = 'Market buka'
        status['next_event_time'] = datetime.combine(next_day, MARKET_OPEN_TIME).strftime('%Y-%m-%d %H:%M WIB')
        return status
    
    return status


def get_next_trading_day(from_date: date = None) -> date:
    """
    Get the next trading day from a given date
    
    Args:
        from_date: Starting date (default: today)
    
    Returns:
        Next trading day date
    """
    if from_date is None:
        from_date = get_current_wib_time().date()
    
    next_day = from_date
    while not is_trading_day(next_day):
        next_day += timedelta(days=1)
    
    return next_day


def get_session_info() -> dict:
    """Get information about current/next trading session"""
    now = get_current_wib_time()
    current_time = now.time()
    
    return {
        'session_1': {
            'start': '09:00',
            'end': '11:30',
            'description': 'Sesi 1 - Regular Trading'
        },
        'lunch_break': {
            'start': '11:30',
            'end': '13:30',
            'description': 'Istirahat Siang'
        },
        'session_2': {
            'start': '13:30',
            'end': '15:50',
            'description': 'Sesi 2 - Regular Trading'
        },
        'pre_closing': {
            'start': '15:50',
            'end': '16:00',
            'description': 'Pre-Closing'
        },
        'closing': {
            'start': '16:00',
            'end': '16:15',
            'description': 'Closing/Post-Trading'
        }
    }


def should_generate_signal() -> tuple:
    """
    Check if it's appropriate to generate trading signals
    
    Returns:
        (should_generate, reason)
    """
    status = get_market_status()
    
    if status['is_market_open']:
        return True, "Market sedang buka - sinyal aktif"
    
    if status['status_id'] == 'pre_market':
        return True, "Pre-market - sinyal untuk pembukaan"
    
    if status['status_id'] == 'lunch_break':
        return True, "Lunch break - sinyal untuk sesi 2"
    
    if status['status_id'] == 'after_hours':
        return True, "After hours - sinyal untuk overnight trading"
    
    return False, status['message']


# Test function
if __name__ == '__main__':
    print("=== Market Hours Utility Test ===")
    print(f"\nCurrent WIB Time: {get_current_wib_time()}")
    print(f"Is Trading Day: {is_trading_day()}")
    print(f"Is Market Open: {is_market_open()}")
    print(f"\nMarket Status:")
    status = get_market_status()
    for key, value in status.items():
        print(f"  {key}: {value}")
    
    print(f"\nShould Generate Signal: {should_generate_signal()}")
