import sqlite3

# Connect to (or create) the database
conn = sqlite3.connect('my_database.db')
cursor = conn.cursor()

print("Database opened/created successfully!")

# 1. Users Table
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT,
    age INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
)
''')

# 2. Products Table
cursor.execute('''
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER DEFAULT 0,
    category TEXT,
    is_available BOOLEAN DEFAULT 1
)
''')

# 3. Orders Table
cursor.execute('''
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    order_date TEXT DEFAULT CURRENT_TIMESTAMP,
    total_amount REAL DEFAULT 0.0,
    status TEXT DEFAULT 'pending',
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
)
''')

# 4. Order Items Table (junction table)
cursor.execute('''
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    product_id INTEGER,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE SET NULL
)
''')

# Insert sample data

# Users
cursor.executemany('''
INSERT OR IGNORE INTO users (username, email, full_name, age) VALUES (?, ?, ?, ?)
''', [
    ('john_doe', 'john@example.com', 'John Doe', 30),
    ('jane_smith', 'jane@example.com', 'Jane Smith', 25),
    ('mike_88', 'mike@example.com', 'Mike Wilson', 38),
    ('emma_j', 'emma@example.com', 'Emma Johnson', 29)
])

# Products
cursor.executemany('''
INSERT OR IGNORE INTO products (name, price, stock, category) VALUES (?, ?, ?, ?)
''', [
    ('Dell Laptop XPS 15', 1299.99, 12, 'Electronics'),
    ('Samsung Galaxy S24', 899.99, 20, 'Smartphones'),
    ('Sony WH-1000XM5 Headphones', 399.99, 35, 'Audio'),
    ('Logitech MX Master 3 Mouse', 99.99, 80, 'Accessories'),
    ('Python Crash Course Book', 29.99, 150, 'Books'),
    ('Mechanical Keyboard RGB', 149.99, 45, 'Accessories')
])

# Create some orders
cursor.execute("INSERT INTO orders (user_id, total_amount, status) VALUES (1, 2839.96, 'completed')")
cursor.execute("INSERT INTO orders (user_id, total_amount, status) VALUES (2, 899.99, 'shipped')")
cursor.execute("INSERT INTO orders (user_id, total_amount, status) VALUES (3, 479.98, 'processing')")

# Order Items (details)
cursor.executemany('''
INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)
''', [
    (1, 1, 2, 1299.99),    # 2 × Dell Laptop
    (1, 3, 1, 399.99),     # 1 × Sony Headphones
    (1, 4, 2, 99.99),      # 2 × Logitech Mouse
    (2, 2, 1, 899.99),     # 1 × Samsung Galaxy
    (3, 5, 4, 29.99),      # 4 × Python Books
    (3, 6, 2, 149.99)      # 2 × Keyboard
])

# Save changes and close connection
conn.commit()
conn.close()

print("Tables created and sample data inserted successfully!")
print("Database file: my_database.db")
print("You can open it with DB Browser for SQLite, VS Code, or any SQLite viewer.")