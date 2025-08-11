"""
Create test database for AI Agent
"""

import os
import duckdb
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def create_database():
    """Create test database with sample data"""
    
    # Ensure database directory exists
    os.makedirs('database', exist_ok=True)
    
    print("Creating database...")
    
    # Connect to database
    conn = duckdb.connect('database/bi_data.db')
    
    try:
        # Drop existing tables
        conn.execute("DROP TABLE IF EXISTS surveys CASCADE")
        conn.execute("DROP TABLE IF EXISTS customers CASCADE")
        conn.execute("DROP TABLE IF EXISTS sales CASCADE")
        
        # Create sales table
        conn.execute("""
            CREATE TABLE sales (
                id INTEGER,
                date DATE,
                amount DECIMAL(10,2),
                category VARCHAR(50),
                region VARCHAR(50),
                product_name VARCHAR(100),
                quantity INTEGER
            )
        """)
        
        # Create customers table
        conn.execute("""
            CREATE TABLE customers (
                id INTEGER PRIMARY KEY,
                age INTEGER,
                gender VARCHAR(10),
                segment VARCHAR(50),
                registration_date DATE,
                prefecture VARCHAR(50)
            )
        """)
        
        # Create surveys table
        conn.execute("""
            CREATE TABLE surveys (
                id INTEGER PRIMARY KEY,
                respondent_id INTEGER,
                survey_date DATE,
                satisfaction INTEGER CHECK (satisfaction BETWEEN 1 AND 5),
                nps_score INTEGER CHECK (nps_score BETWEEN 0 AND 10),
                category VARCHAR(50),
                comment TEXT
            )
        """)
        
        # Insert sample data
        print("Inserting sample data...")
        
        # Sales data
        dates = pd.date_range('2023-01-01', '2024-12-31', freq='D')
        sales_data = []
        for i, date in enumerate(dates):
            for category in ['Electronics', 'Clothing', 'Food']:
                for region in ['East', 'West']:
                    sales_data.append({
                        'id': len(sales_data),
                        'date': date.strftime('%Y-%m-%d'),
                        'amount': round(np.random.uniform(100, 5000), 2),
                        'category': category,
                        'region': region,
                        'product_name': f'{category}_Product_{np.random.randint(1, 10)}',
                        'quantity': np.random.randint(1, 20)
                    })
        
        sales_df = pd.DataFrame(sales_data[:10000])  # Limit to 10000 rows
        conn.register('sales_temp', sales_df)
        conn.execute("INSERT INTO sales SELECT * FROM sales_temp")
        
        # Customers data
        customers_data = []
        for i in range(1000):
            customers_data.append({
                'id': i,
                'age': np.random.randint(18, 80),
                'gender': np.random.choice(['Male', 'Female', 'Other']),
                'segment': np.random.choice(['Premium', 'Standard', 'Basic']),
                'registration_date': (datetime(2020, 1, 1) + timedelta(days=np.random.randint(0, 1460))).strftime('%Y-%m-%d'),
                'prefecture': np.random.choice(['Tokyo', 'Osaka', 'Nagoya', 'Fukuoka', 'Sapporo'])
            })
        
        customers_df = pd.DataFrame(customers_data)
        conn.register('customers_temp', customers_df)
        conn.execute("INSERT INTO customers SELECT * FROM customers_temp")
        
        # Surveys data
        surveys_data = []
        for i in range(500):
            surveys_data.append({
                'id': i,
                'respondent_id': np.random.randint(0, 1000),
                'survey_date': (datetime(2024, 1, 1) + timedelta(days=np.random.randint(0, 365))).strftime('%Y-%m-%d'),
                'satisfaction': np.random.randint(1, 6),
                'nps_score': np.random.randint(0, 11),
                'category': np.random.choice(['Service', 'Product', 'Price', 'Support']),
                'comment': 'Sample comment'
            })
        
        surveys_df = pd.DataFrame(surveys_data)
        conn.register('surveys_temp', surveys_df)
        conn.execute("INSERT INTO surveys SELECT * FROM surveys_temp")
        
        # Verify
        sales_count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        customers_count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        surveys_count = conn.execute("SELECT COUNT(*) FROM surveys").fetchone()[0]
        
        print(f"[OK] Created sales table with {sales_count} records")
        print(f"[OK] Created customers table with {customers_count} records")
        print(f"[OK] Created surveys table with {surveys_count} records")
        
        # Show tables
        tables = conn.execute("SHOW TABLES").fetchall()
        print(f"\nTables in database:")
        for table in tables:
            print(f"  - {table[0]}")
        
        conn.close()
        print("\n[SUCCESS] Database created successfully!")
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to create database: {e}")
        conn.close()
        return False

if __name__ == "__main__":
    success = create_database()
    exit(0 if success else 1)