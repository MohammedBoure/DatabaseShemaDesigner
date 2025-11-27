# tests/test_schema_full.py
import sys
import os
import sqlite3
import json

# Ensure we can import from 'models'
current_dir = os.path.dirname(os.path.abspath(__file__))
# Add project root to sys.path (assuming tests are inside 'tests/' folder)
project_root = os.path.dirname(current_dir)
sys.path.append(project_root)

try:
    # Import Attribute specifically to fix the previous error
    from models.database_schema import DatabaseSchema, DataType, RelationshipType, Attribute
except ImportError:
    print("[!] Error: Could not import classes from 'models/database_schema.py'.")
    print(f"Current sys.path: {sys.path}")
    sys.exit(1)

def run_tests():
    print("=" * 60)
    print("      Testing Full DatabaseSchema Lifecycle")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. Setup: Create Schema & Tables
    # ---------------------------------------------------------
    print("\n[Step 1] Creating Schema and Tables (User, Post)...")
    schema = DatabaseSchema()
    
    # Create User Table
    t_user = schema.create_table("Users")
    
    # --- CORRECTED PART ---
    # Adding attributes manually using the Attribute class
    t_user.add_attribute(Attribute("id", DataType.INTEGER, is_primary_key=True))
    t_user.add_attribute(Attribute("username", DataType.TEXT))
    
    # Create Post Table
    t_post = schema.create_table("Posts")
    t_post.add_attribute(Attribute("id", DataType.INTEGER, is_primary_key=True))
    t_post.add_attribute(Attribute("title", DataType.TEXT))
    
    print(f"   [PASS] Created tables: {t_user.name}, {t_post.name}")

    # ---------------------------------------------------------
    # 2. Test: Relationships & Auto-FK
    # ---------------------------------------------------------
    print("\n[Step 2] Creating One-to-Many Relationship (User -> Posts)...")
    # User has many Posts
    rel = schema.create_relationship(t_user.id, t_post.id, RelationshipType.ONE_TO_MANY)
    
    # Check if 'user_id' was automatically added to Posts
    # Note: Based on your logic, name might be 'users_id' (source table name + _id)
    fk_attrs = t_post.get_foreign_keys()
    found_fk = False
    for attr in fk_attrs:
        # Check for both likely variations just in case
        if attr.name.lower() in ["users_id", "user_id"]: 
            found_fk = True
            print(f"   [PASS] Automatic Foreign Key detected in 'Posts': {attr}")
            break
            
    if not found_fk:
        print(f"   [FAIL] No Foreign Key found in 'Posts'. Attributes: {t_post.attributes}")

    # ---------------------------------------------------------
    # 3. Test: SQL Generation
    # ---------------------------------------------------------
    print("\n[Step 3] Generating SQL Script...")
    sql_script = schema.generate_full_sql_script()
    
    if "CREATE TABLE IF NOT EXISTS Users" in sql_script and \
       "FOREIGN KEY" in sql_script:
        print("   [PASS] SQL Script looks correct (contains CREATE and FOREIGN KEY).")
        # print(sql_script) # Uncomment to see full SQL
    else:
        print("   [FAIL] SQL Script missing keywords.")
        print(sql_script)

    # ---------------------------------------------------------
    # 4. Test: Live Execution (Apply to DB)
    # ---------------------------------------------------------
    print("\n[Step 4] Applying Schema to Temporary Database...")
    try:
        schema.apply_schema_to_temp_db()
        print("   [PASS] Schema applied successfully to SQLite.")
    except Exception as e:
        print(f"   [FAIL] Failed to apply schema: {e}")
        # Return here because if schema failed, step 5 will definitely fail
        return

    # ---------------------------------------------------------
    # 5. Test: Data Integrity (Insert & Query)
    # ---------------------------------------------------------
    print("\n[Step 5] Testing Data Integrity (Insert User & Post)...")
    try:
        db = schema.engine
        
        # 1. Insert User
        db.execute("INSERT INTO Users (username) VALUES (?)", ("Ahmed",))
        # Get ID
        users = db.query("SELECT * FROM Users WHERE username='Ahmed'")
        if not users:
            print("   [FAIL] User insertion failed.")
            return
        
        user_id = users[0]['id']
        print(f"   -> Inserted User: ID={user_id}, Name={users[0]['username']}")
        
        # 2. Insert Post linked to User
        # Get the actual FK name created dynamically
        fk_col_name = t_post.get_foreign_keys()[0].name
        
        db.execute(f"INSERT INTO Posts (title, {fk_col_name}) VALUES (?, ?)", ("My First Post", user_id))
        print(f"   -> Inserted Post linked to User ID {user_id}")
        
        # 3. Verify Join
        join_sql = f"""
            SELECT Users.username, Posts.title 
            FROM Posts 
            JOIN Users ON Posts.{fk_col_name} = Users.id
        """
        result = db.query(join_sql)
        
        if len(result) > 0 and result[0]['username'] == 'Ahmed':
            print("   [PASS] Data JOIN successful! Relationship works in DB.")
        else:
            print("   [FAIL] Join query returned no results.")
            
    except Exception as e:
        print(f"   [FAIL] Data Error: {e}")
        import traceback
        traceback.print_exc()

    # ---------------------------------------------------------
    # 6. Test: Save/Load (Persistence)
    # ---------------------------------------------------------
    print("\n[Step 6] Testing Save to JSON...")
    json_path = "test_schema_dump.json"
    if schema.save_to_file(json_path):
        print(f"   [PASS] Schema saved to '{json_path}'.")
        # Cleanup
        if os.path.exists(json_path):
            os.remove(json_path)
            print("   -> Cleaned up test file.")
    else:
        print("   [FAIL] Could not save JSON file.")

    print("\n" + "=" * 60)
    print("              Full Lifecycle Test Completed")
    print("=" * 60)
    
    
    # ---------------------------------------------------------
    # 7. Test: Reverse Engineering (Import from DB)
    # ---------------------------------------------------------
    print("\n[Step 7] Testing Import from Existing DB (Reverse Engineering)...")
    import_db_path = "example.db"
    
    # 1. Create a dummy legacy DB (simulate an existing file)
    try:
        if os.path.exists(import_db_path):
            os.remove(import_db_path)
            
        conn = sqlite3.connect(import_db_path)
        conn.execute("CREATE TABLE legacy_users (id INTEGER PRIMARY KEY, email TEXT NOT NULL, age INTEGER)")
        conn.execute("CREATE TABLE legacy_logs (log_id INTEGER PRIMARY KEY, message TEXT)")
        conn.close()
        print("   -> Created temporary legacy DB for testing.")
    except Exception as e:
        print(f"   [FAIL] Could not create temp DB: {e}")
        return

    # 2. Try to Import it using our Schema
    # NOTE: Ensure you have added 'import_from_existing_db' to DatabaseSchema class first!
    import_schema = DatabaseSchema()
    
    if hasattr(import_schema, 'import_from_existing_db'):
        if import_schema.import_from_existing_db(import_db_path):
            print(f"   [PASS] Function executed successfully on '{import_db_path}'.")
            
            # 3. Verify content
            tables = import_schema.get_all_tables()
            table_names = [t.name for t in tables]
            
            if "legacy_users" in table_names and "legacy_logs" in table_names:
                print(f"   [PASS] Found expected tables: {table_names}")
                
                # Verify columns for legacy_users
                t_legacy = import_schema.find_table_by_name("legacy_users")
                attrs = [a.name for a in t_legacy.attributes]
                
                # Check specifics
                if "email" in attrs and "age" in attrs:
                     print("   [PASS] Columns imported correctly for 'legacy_users'.")
                     print(f"   -> Details: {t_legacy.attributes}")
                else:
                     print(f"   [FAIL] Missing columns in 'legacy_users'. Found: {attrs}")
            else:
                print(f"   [FAIL] Tables missing or names incorrect. Found: {table_names}")
                
        else:
            print("   [FAIL] Import function returned False.")
    else:
        print("   [WARNING] Method 'import_from_existing_db' not found in DatabaseSchema. Did you add it?")

    print(f"   [INFO] Test DB kept at: {import_db_path}")

if __name__ == "__main__":
    run_tests()