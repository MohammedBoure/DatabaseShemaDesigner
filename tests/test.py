# test.py
import sys
import os

# Ensure the script can see the 'models' folder
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

try:
    from models.database_schema import Table, Attribute, DataType
except ImportError:
    print("[!] Error: Could not import 'models'. Run this script from the project root.")
    sys.exit(1)

def run_tests():
    print("=" * 40)
    print("      Testing Table & Attribute Logic")
    print("=" * 40)

    # ---------------------------------------------------------
    # 1. Setup: Create Table and Attributes
    # ---------------------------------------------------------
    print("\n[Step 1] Creating 'Orders' table...")
    orders_table = Table("Orders")

    # Define Attributes
    # Attribute 1: ID (Primary Key)
    attr_id = Attribute(
        name="id", 
        data_type=DataType.INTEGER, 
        is_primary_key=True
    )

    # Attribute 2: User ID (Foreign Key)
    # NOTE: This requires the updated Attribute class constructor
    attr_user_id = Attribute(
        name="user_id", 
        data_type=DataType.INTEGER, 
        is_foreign_key=True  # <--- Testing this new feature
    )

    # Attribute 3: Total (Normal Field)
    attr_total = Attribute(
        name="total_amount", 
        data_type=DataType.REAL
    )

    # Add them to the table
    orders_table.add_attribute(attr_id)
    orders_table.add_attribute(attr_user_id)
    orders_table.add_attribute(attr_total)
    
    print(f"   -> Table '{orders_table.name}' created with {len(orders_table.attributes)} attributes.")

    # ---------------------------------------------------------
    # 2. Test: get_primary_key()
    # ---------------------------------------------------------
    print("\n[Step 2] Testing get_primary_key()...")
    pk = orders_table.get_primary_key()
    
    if pk and pk.name == "id":
        print("   [PASS] Correctly identified 'id' as Primary Key.")
    else:
        print(f"   [FAIL] Expected 'id', but got: {pk}")

    # ---------------------------------------------------------
    # 3. Test: get_foreign_keys()
    # ---------------------------------------------------------
    print("\n[Step 3] Testing get_foreign_keys()...")
    fks = orders_table.get_foreign_keys()
    
    # We expect exactly one Foreign Key named 'user_id'
    if len(fks) == 1:
        if fks[0].name == "user_id":
            print("   [PASS] Correctly identified 'user_id' as Foreign Key.")
            print(f"   -> Detected FK Object: {fks[0]}")
        else:
            print(f"   [FAIL] Found 1 FK, but name was wrong. Got: {fks[0].name}")
    else:
        print(f"   [FAIL] Expected 1 Foreign Key, but found {len(fks)}.")

    print("\n" + "=" * 40)
    print("              Test Completed")
    print("=" * 40)

if __name__ == "__main__":
    try:
        run_tests()
    except TypeError as e:
        print("\n[CRITICAL ERROR] TypeError detected!")
        print("-" * 20)
        print("It seems your 'Attribute' class does not accept 'is_foreign_key'.")
        print("Please update 'models/database_schema.py' with the code provided in the previous chat.")
        print(f"Python Error: {e}")
    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred: {e}")