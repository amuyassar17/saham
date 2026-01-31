#!/usr/bin/env python3
"""
Migration: Allow NULL user_id in donations table for guest donations
This allows creating donations before user registration.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = 'db/saham_trading.db'

def migrate():
    """Migrate donations table to allow NULL user_id"""
    
    if not os.path.exists(DB_PATH):
        print(f"❌ Database {DB_PATH} not found!")
        return False
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        print("🔄 Starting migration...")
        
        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='donations'")
        if not cursor.fetchone():
            print("✅ Donations table doesn't exist yet - will be created with correct schema")
            conn.close()
            return True
        
        # SQLite doesn't support ALTER COLUMN, so we need to recreate the table
        print("📋 Creating backup of donations table...")
        
        # Get existing data
        cursor.execute("SELECT * FROM donations")
        existing_data = cursor.fetchall()
        
        # Get column names
        cursor.execute("PRAGMA table_info(donations)")
        columns = cursor.fetchall()
        print(f"   Found {len(existing_data)} existing donation records")
        
        # Drop the table
        print("🗑️  Dropping old donations table...")
        cursor.execute("DROP TABLE donations")
        
        # Create new table with nullable user_id
        print("🔨 Creating new donations table with nullable user_id...")
        cursor.execute("""
            CREATE TABLE donations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL NOT NULL,
                payment_method VARCHAR(50),
                payment_id VARCHAR(100) UNIQUE,
                payment_proof_url VARCHAR(500),
                status VARCHAR(20),
                message TEXT,
                created_at TIMESTAMP,
                verified_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Restore data if any
        if existing_data:
            print(f"📥 Restoring {len(existing_data)} donation records...")
            cursor.executemany("""
                INSERT INTO donations 
                (id, user_id, amount, payment_method, payment_id, payment_proof_url, 
                 status, message, created_at, verified_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, existing_data)
        
        conn.commit()
        print("✅ Migration completed successfully!")
        print("   - user_id is now nullable to support guest donations")
        
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        conn.rollback()
        return False
        
    finally:
        conn.close()

if __name__ == '__main__':
    print("=" * 60)
    print("Migration: Allow NULL user_id in donations table")
    print("=" * 60)
    
    if migrate():
        print("\n✅ All done! You can now accept guest donations.")
    else:
        print("\n❌ Migration failed. Please check the errors above.")
