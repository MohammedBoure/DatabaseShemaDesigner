import sqlite3
import os
from enum import Enum
# 1. Models (Mocked for local testing)
from models.database_schema import DataType, Table, Attribute

# ==========================================
# 2. Schema Import Function
# ==========================================

def import_schema_from_db(db_path: str) -> list[Table]:
    """
    Reads an SQLite database file and returns a list of Table objects
    populated with their attributes.
    """
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database file not found: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    imported_tables = []

    # 1. Fetch all table names from the database
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    tables_data = cursor.fetchall()

    for table_row in tables_data:
        table_name = table_row[0]
        
        # Create a Table object
        new_table = Table(table_name)
        
        # 2. Fetch column details using PRAGMA
        # Result tuple: (cid, name, type, notnull, dflt_value, pk)
        cursor.execute(f"PRAGMA table_info('{table_name}')")
        columns_data = cursor.fetchall()
        
        for col_data in columns_data:
            col_name = col_data[1]
            col_type_str = col_data[2].upper()
            is_not_null = bool(col_data[3])
            default_val = col_data[4]
            is_pk = bool(col_data[5])

            # Map SQLite types to our Enum DataType
            mapped_type = DataType.TEXT # Default
            if "INT" in col_type_str:
                mapped_type = DataType.INTEGER
            elif "REAL" in col_type_str or "FLOAT" in col_type_str or "DOUBLE" in col_type_str:
                mapped_type = DataType.REAL
            elif "BLOB" in col_type_str:
                mapped_type = DataType.BLOB
            elif "BOOL" in col_type_str:
                mapped_type = DataType.BOOLEAN
            elif "DATETIME" in col_type_str:
                mapped_type = DataType.DATETIME
            elif "DATE" in col_type_str:
                mapped_type = DataType.DATE

            # Create Attribute object
            attr = Attribute(
                name=col_name,
                data_type=mapped_type,
                is_primary_key=is_pk,
                is_nullable=not is_not_null, # notnull=1 means nullable=False
                default_value=default_val
            )
            
            # Add attribute to the table
            new_table.attributes.append(attr) 

        imported_tables.append(new_table)

    conn.close()
    return imported_tables

# ==========================================
# 3. Main Execution (Test Driver)
# ==========================================

if __name__ == "__main__":
    # --- CONFIGURATION ---
    # Put the path to your actual local database file here
    target_db_path = "example.db" 
    # ---------------------

    print(f"[*] Attempting to read schema from: {target_db_path}")

    try:
        tables = import_schema_from_db(target_db_path)
        
        if not tables:
            print("[!] No tables found or database is empty.")
        else:
            print(f"\n[+] Successfully imported {len(tables)} tables:\n")
            for table in tables:
                print(f"=== {table.name} ===")
                if not table.attributes:
                    print("    (No columns found)")
                for attr in table.attributes:
                    print(attr)
                print("") # Empty line for separation

    except FileNotFoundError:
        print(f"[Error] The file '{target_db_path}' does not exist.")
        print("Please edit the 'target_db_path' variable in the code to point to your .db file.")
    except Exception as e:
        print(f"[Error] An unexpected error occurred: {e}")