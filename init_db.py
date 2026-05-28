import sqlite3
import os

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'hamar_bazar.db')

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # 1. Users Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL,
        address TEXT NOT NULL
    );
    ''')
    
    # 2. Shops Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS shops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_name TEXT NOT NULL,
        category TEXT NOT NULL UNIQUE,  -- Monopolistic Constraint: 1 premium shop per category
        commission_pct REAL DEFAULT 5.0
    );
    ''')
    
    # 3. Products Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_id INTEGER,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        is_available BOOLEAN DEFAULT 1,
        FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
    );
    ''')
    
    # 4. Delivery Boys Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS delivery_boys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL,
        is_active BOOLEAN DEFAULT 1
    );
    ''')
    
    # 5. Orders Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        shop_id INTEGER NOT NULL,
        delivery_boy_id INTEGER,
        total_amount REAL NOT NULL,
        status TEXT DEFAULT 'PENDING',  -- PENDING, ACCEPTED, READY_FOR_PICKUP, OUT_FOR_DELIVERY, DELIVERED
        pickup_otp TEXT,
        delivery_otp TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES users(id),
        FOREIGN KEY (shop_id) REFERENCES shops(id),
        FOREIGN KEY (delivery_boy_id) REFERENCES delivery_boys(id)
    );
    ''')
    
    # 6. Order Items Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    ''')
    
    conn.commit()
    print("Database tables created successfully.")
    
    # Seeding Data
    # Seed Customers
    cursor.execute("INSERT OR IGNORE INTO users (id, name, phone, address) VALUES (1, 'Rahul Sharma', '9876543210', 'HSR Layout, Sector 6, Bangalore');")
    cursor.execute("INSERT OR IGNORE INTO users (id, name, phone, address) VALUES (2, 'Priya Patel', '8765432109', 'Koramangala, 4th Block, Bangalore');")
    
    # Seed Delivery Boys
    cursor.execute("INSERT OR IGNORE INTO delivery_boys (id, name, phone, is_active) VALUES (1, 'Amit Kumar', '9988776655', 1);")
    cursor.execute("INSERT OR IGNORE INTO delivery_boys (id, name, phone, is_active) VALUES (2, 'Vikram Singh', '8877665544', 1);")
    
    # Seed Shops (Monopolistic: 1 per category)
    shops = [
        (1, 'Shri Kirana Store', 'Kirana', 5.0),
        (2, 'Fresh Garden Veggies', 'Veggies', 4.0),
        (3, 'Bakers Deluxe', 'Cakes', 8.0),
        (4, 'SuperTron Electronics', 'Electronics', 10.0)
    ]
    for shop in shops:
        cursor.execute("INSERT OR IGNORE INTO shops (id, shop_name, category, commission_pct) VALUES (?, ?, ?, ?);", shop)
        
    # Seed Products
    products = [
        # Kirana (shop_id: 1)
        (1, 1, 'Ashirvaad Aata 5kg', 260.0, 1),
        (2, 1, 'Fortune Mustard Oil 1L', 175.0, 1),
        (3, 1, 'Maggi 2-Min Noodles', 14.0, 1),
        (4, 1, 'Tata Salt 1kg', 28.0, 1),
        
        # Veggies (shop_id: 2)
        (5, 2, 'Fresh Potato 1kg', 30.0, 1),
        (6, 2, 'Fresh Tomato 1kg', 40.0, 1),
        (7, 2, 'Green Peas 500g', 50.0, 1),
        (8, 2, 'Fresh Onion 1kg', 35.0, 1),
        
        # Cakes (shop_id: 3)
        (9, 3, 'Chocolate Fudge Cake 500g', 450.0, 1),
        (10, 3, 'Red Velvet Cake 500g', 550.0, 1),
        (11, 3, 'Pineapple Pastry', 80.0, 1),
        (12, 3, 'Butterscotch Cake 500g', 400.0, 1),
        
        # Electronics (shop_id: 4)
        (13, 4, 'Wireless Earbuds', 1299.0, 1),
        (14, 4, 'Fast Charging Type-C Cable', 299.0, 1),
        (15, 4, '10000mAh Power Bank', 999.0, 1),
        (16, 4, 'Bluetooth Smart Watch', 1999.0, 1)
    ]
    for product in products:
        cursor.execute("INSERT OR IGNORE INTO products (id, shop_id, name, price, is_available) VALUES (?, ?, ?, ?, ?);", product)
        
    conn.commit()
    conn.close()
    print("Database seeded successfully.")

if __name__ == '__main__':
    init_db()
