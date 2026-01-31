#!/usr/bin/env python3
"""
Stockbit Login Script - Run separately from Flask
Opens browser for manual Stockbit login and saves session
"""
import asyncio
import sys
import os
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))

from playwright.async_api import async_playwright

# Session stored in project directory
SESSION_DIR = Path(__file__).parent / '.stockbit_session'
SESSION_FILE = SESSION_DIR / 'state.json'


async def open_login_page():
    """Open Stockbit login for manual login"""
    SESSION_DIR.mkdir(exist_ok=True)
    
    print("=" * 50)
    print("STOCKBIT LOGIN")
    print("=" * 50)
    print("\nBrowser akan terbuka. Silakan login ke Stockbit.")
    print("Lengkapi login termasuk 2FA verification.")
    print("\n⚠️  PENTING: Jangan tutup browser sampai login selesai!")
    print("=" * 50)
    
    playwright = await async_playwright().start()
    
    try:
        browser = await playwright.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        context = await browser.new_context(
            viewport={'width': 1280, 'height': 800},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )
        
        page = await context.new_page()
        
        await page.goto('https://stockbit.com/login', wait_until='domcontentloaded')
        print("\n✅ Halaman login terbuka di browser.\n")
        print("Langkah-langkah:")
        print("1. Login dengan email dan password")
        print("2. Lengkapi 2FA verification (jika ada)")
        print("3. Pastikan Anda sudah masuk ke halaman utama Stockbit")
        print("\n" + "-" * 50)
        
        # Wait for user confirmation in terminal
        input("\n>>> Tekan ENTER di sini setelah login BERHASIL di browser...\n")
        
        # Get current URL from the browser (not cached)
        # Wait a bit for any pending navigation
        await asyncio.sleep(1)
        
        # Use JavaScript to get the actual current URL
        current_url = await page.evaluate("() => window.location.href")
        print(f"Current URL: {current_url}")
        
        # Save session regardless - user confirmed they're logged in
        print("\n📦 Menyimpan session...")
        await context.storage_state(path=str(SESSION_FILE))
        print(f"✅ Session disimpan ke: {SESSION_FILE}")
        
        await browser.close()
        await playwright.stop()
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        await playwright.stop()
        return False


def main():
    """Main entry point"""
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
    result = asyncio.run(open_login_page())
    
    print("\n" + "=" * 50)
    if result:
        print("Login selesai! Sekarang Anda bisa menggunakan fitur Broker Summary.")
    else:
        print("Login gagal. Coba jalankan script ini lagi.")
    print("=" * 50)
    
    return 0 if result else 1


if __name__ == '__main__':
    sys.exit(main())
