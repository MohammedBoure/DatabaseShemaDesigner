# test_engine.py
import sys
import os
import sqlite3

# Ensure we can import from 'models'
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

try:
    from models.database_schema import DatabaseEngine
except ImportError:
    print("[!] Error: Could not import 'DatabaseEngine'. Make sure 'models/database_schema.py' exists.")
    sys.exit(1)

def run_tests():
    print("=" * 50)
    print("      Testing DatabaseEngine Logic")
    print("=" * 50)

    # ---------------------------------------------------------
    # 1. Setup: Initialize Engine (In-Memory)
    # ---------------------------------------------------------
    print("\n[Step 1] Initializing In-Memory Database...")
    try:
        db = DatabaseEngine(in_memory=True)
        print("   [PASS] DatabaseEngine instance created.")
    except Exception as e:
        print(f"   [FAIL] Could not create instance. Error: {e}")
        return

    # ---------------------------------------------------------
    # 2. Test: execute() & commit()
    # ---------------------------------------------------------
    print("\n[Step 2] Testing execute() (Create Table & Insert)...")
    try:
        # Create Table
        create_sql = "CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER);"
        db.execute(create_sql)
        
        # Insert Data
        insert_sql = "INSERT INTO users (name, age) VALUES (?, ?);"
        db.execute(insert_sql, ("Alice", 30))
        db.commit() # Commit explicitly
        
        print("   [PASS] Table created and data inserted without errors.")
    except Exception as e:
        print(f"   [FAIL] Execution failed. Error: {e}")

    # ---------------------------------------------------------
    # 3. Test: query() & Return Type Check
    # ---------------------------------------------------------
    print("\n[Step 3] Testing query() and Dict Conversion...")
    try:
        results = db.query("SELECT * FROM users WHERE name = ?", ("Alice",))
        
        # Check 1: Is it a list?
        if not isinstance(results, list):
            print(f"   [FAIL] Expected list, got {type(results)}")
            return

        # Check 2: Is it not empty?
        if len(results) == 0:
            print("   [FAIL] Query returned empty list.")
            return

        first_row = results[0]
        
        # Check 3: Is the row a pure dictionary?
        # IMPORTANT: This verifies the [dict(row) for row in rows] logic
        if isinstance(first_row, dict):
            print("   [PASS] Result row is a standard Python Dictionary.")
            print(f"   -> Data received: {first_row}")
        else:
            print(f"   [FAIL] Expected dict, got {type(first_row)}. (Check your query method)")

        # Check 4: Validate content
        if first_row['name'] == 'Alice' and first_row['age'] == 30:
            print("   [PASS] Data content matches expected values.")
        else:
            print("   [FAIL] Data content incorrect.")

    except Exception as e:
        print(f"   [FAIL] Query failed. Error: {e}")

    # ---------------------------------------------------------
    # 4. Test: executescript()
    # ---------------------------------------------------------
    print("\n[Step 4] Testing executescript() (Bulk Operations)...")
    try:
        script = """
        CREATE TABLE products (pid INTEGER PRIMARY KEY, title TEXT);
        INSERT INTO products (title) VALUES ('Laptop');
        INSERT INTO products (title) VALUES ('Mouse');
        """
        db.executescript(script)
        
        # Verify
        prods = db.query("SELECT * FROM products")
        if len(prods) == 2:
            print(f"   [PASS] Script executed successfully. Found {len(prods)} products.")
        else:
            print(f"   [FAIL] Expected 2 products, found {len(prods)}.")
            
    except Exception as e:
        print(f"   [FAIL] Script execution failed. Error: {e}")

    # ---------------------------------------------------------
    # 5. Test: close()
    # ---------------------------------------------------------
    print("\n[Step 5] Testing close()...")
    db.close()
    try:
        db.query("SELECT 1")
        print("   [FAIL] Connection should be closed, but query succeeded.")
    except sqlite3.ProgrammingError:
        print("   [PASS] Connection correctly closed (Operation failed as expected).")
    except Exception as e:
        print(f"   [PASS] Connection closed (Caught expected error: {type(e).__name__}).")

    print("\n" + "=" * 50)
    print("              Engine Test Completed")
    print("=" * 50)

if __name__ == "__main__":
    run_tests()