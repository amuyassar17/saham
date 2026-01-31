"""
Production Database Setup Script
Run this after deploying to cPanel to initialize the database
"""
import os
import sys
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Stock, StockIndex, User
from seed_database import seed_stocks, seed_indexes

def setup_production_database():
    """Setup production database with initial data"""
    
    print("=" * 60)
    print("PRODUCTION DATABASE SETUP")
    print("=" * 60)
    
    with app.app_context():
        try:
            # Test database connection
            print("\n1. Testing database connection...")
            db.engine.connect()
            print("   ✓ Database connection successful")
            
            # Create all tables
            print("\n2. Creating database tables...")
            db.create_all()
            print("   ✓ Tables created successfully")
            
            # Check if stocks already exist
            stock_count = Stock.query.count()
            if stock_count > 0:
                print(f"\n3. Database already has {stock_count} stocks")
                response = input("   Do you want to re-seed? (yes/no): ")
                if response.lower() != 'yes':
                    print("   Skipping seed...")
                    return
            
            # Seed stocks
            print("\n4. Seeding stock data...")
            seed_stocks()
            stock_count = Stock.query.count()
            print(f"   ✓ Seeded {stock_count} stocks")
            
            # Seed indexes
            print("\n5. Seeding index data...")
            seed_indexes()
            index_count = StockIndex.query.count()
            print(f"   ✓ Seeded {index_count} indexes")
            
            print("\n" + "=" * 60)
            print("DATABASE SETUP COMPLETED SUCCESSFULLY!")
            print("=" * 60)
            print(f"\nStats:")
            print(f"  - Stocks: {stock_count}")
            print(f"  - Indexes: {index_count}")
            print(f"  - Users: {User.query.count()}")
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            print("\nPlease check:")
            print("  1. Database credentials in .env file")
            print("  2. Database exists and is accessible")
            print("  3. User has proper permissions")
            sys.exit(1)

if __name__ == '__main__':
    setup_production_database()
