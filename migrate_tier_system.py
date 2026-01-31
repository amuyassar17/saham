"""
Database Migration: Add Tier System and Donation Tracking
Run this script to add new fields to existing database
"""
from app import app, db
from models import User, Donation
from sqlalchemy import text

def migrate_database():
    """Add new columns to users table and create donations table"""
    
    with app.app_context():
        print("Starting database migration...")
        
        try:
            # Add new columns to users table
            with db.engine.connect() as conn:
                # Tier system
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN tier VARCHAR(20) DEFAULT 'free'"))
                    print("✅ Added tier column")
                except Exception as e:
                    print(f"⚠️  tier column may already exist: {e}")
                
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN tier_expires_at DATETIME"))
                    print("✅ Added tier_expires_at column")
                except Exception as e:
                    print(f"⚠️  tier_expires_at column may already exist: {e}")
                
                # Rate limiting
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN ai_requests_today INTEGER DEFAULT 0"))
                    print("✅ Added ai_requests_today column")
                except Exception as e:
                    print(f"⚠️  ai_requests_today column may already exist: {e}")
                
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN last_ai_request_date DATE"))
                    print("✅ Added last_ai_request_date column")
                except Exception as e:
                    print(f"⚠️  last_ai_request_date column may already exist: {e}")
                
                # Supporter info
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN total_donated FLOAT DEFAULT 0.0"))
                    print("✅ Added total_donated column")
                except Exception as e:
                    print(f"⚠️  total_donated column may already exist: {e}")
                
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN supporter_since DATETIME"))
                    print("✅ Added supporter_since column")
                except Exception as e:
                    print(f"⚠️  supporter_since column may already exist: {e}")
                
                try:
                    conn.execute(text("ALTER TABLE users ADD COLUMN show_on_wall BOOLEAN DEFAULT TRUE"))
                    print("✅ Added show_on_wall column")
                except Exception as e:
                    print(f"⚠️  show_on_wall column may already exist: {e}")
                
                conn.commit()
            
            # Create donations table
            db.create_all()
            print("✅ Created donations table")
            
            print("\n✅ Migration completed successfully!")
            print("\nNext steps:")
            print("1. Restart your Flask application")
            print("2. Test the support page at /support")
            print("3. Check user limits at /api/user/limits")
            
        except Exception as e:
            print(f"\n❌ Migration failed: {e}")
            print("Please check your database connection and try again.")

if __name__ == '__main__':
    migrate_database()
