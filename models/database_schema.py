# models/database_schema.py
import sqlite3
import uuid
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum
import os
import json


class DataType(Enum):
    INTEGER = "INTEGER"
    TEXT = "TEXT"
    REAL = "REAL"
    BLOB = "BLOB"
    BOOLEAN = "BOOLEAN"
    DATE = "DATE"
    DATETIME = "DATETIME"


class RelationshipType(Enum):
    ONE_TO_ONE = "1-1"
    ONE_TO_MANY = "1-N"
    MANY_TO_MANY = "N-N"


class Attribute:
    """Represents a single column/attribute in a table"""
    def __init__(self, name: str, data_type: DataType,
                 is_primary_key: bool = False,
                 is_foreign_key: bool = False, 
                 is_nullable: bool = True,
                 default_value: Any = None):
        self.id = str(uuid.uuid4())
        self.name = name
        self.data_type = data_type
        self.is_primary_key = is_primary_key
        self.is_foreign_key = is_foreign_key
        self.is_nullable = is_nullable
        self.default_value = default_value
        
    def __repr__(self):
        pk_str = " [PK]" if self.is_primary_key else ""
        fk_str = " [FK]" if self.is_foreign_key else ""
        null_str = "NULL" if self.is_nullable else "NOT NULL"
        def_str = f" DEFAULT({self.default_value})" if self.default_value is not None else ""
        return f"    - {self.name} ({self.data_type.name}) {null_str}{pk_str}{fk_str}{def_str}"


class Table:
    """Represents a database table with attributes and relationships"""
    def __init__(self, name: str):
        self.id = str(uuid.uuid4())
        self.name = name
        self.attributes: List[Attribute] = []
        self.position_x: float = 0.0
        self.position_y: float = 0.0
        
    def __repr__(self):
        return f"Table: {self.name} ({len(self.attributes)} columns)"

    def add_attribute(self, attr: Attribute) -> None:
        """Adds a new attribute to the table after checking for duplicates."""
        for existing_attr in self.attributes:
            if existing_attr.name == attr.name:
                raise ValueError(f"Attribute '{attr.name}' already exists in table '{self.name}'")
        self.attributes.append(attr)

    def remove_attribute(self, attr_id: str) -> bool:
        """Removes an attribute by its ID."""
        for i, attr in enumerate(self.attributes):
            if attr.id == attr_id:
                del self.attributes[i]
                return True
        return False

    def get_primary_key(self) -> Optional[Attribute]:
        """Returns the first attribute marked as Primary Key."""
        for attr in self.attributes:
            if attr.is_primary_key:
                return attr
        return None

    def get_foreign_keys(self) -> List[Attribute]:
        """Returns a list of all attributes marked as Foreign Keys."""
        return [attr for attr in self.attributes if attr.is_foreign_key]


class Relationship:
    """Represents a relationship between two tables"""
    def __init__(self,
                 source_table: Table,
                 target_table: Table,
                 rel_type: RelationshipType,
                 source_attr: Optional[Attribute] = None,
                 target_attr: Optional[Attribute] = None):
        self.id = str(uuid.uuid4())
        self.source_table = source_table
        self.target_table = target_table
        self.rel_type = rel_type
        self.source_attr = source_attr
        self.target_attr = target_attr
        self.junction_table: Optional[Table] = None


# ===============================================
# Embedded SQLite Engine – Ready to use
# ===============================================
class DatabaseEngine:
    """Handles temporary in-memory or file-based SQLite database"""
    def __init__(self, in_memory: bool = True):
        self.path = ":memory:" if in_memory else "temp_schema.db"
        self.conn: Optional[sqlite3.Connection] = None
        self._connect()

    def _connect(self):
        """Establishes the connection and sets row factory"""
        self.conn = sqlite3.connect(self.path)
        # This allows accessing columns by name: row['column_name']
        self.conn.row_factory = sqlite3.Row

    def execute(self, query: str, params: Tuple = ()) -> None:
        """Executes a single SQL statement (INSERT, UPDATE, DELETE, CREATE)"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            # Note: We do not commit here automatically to allow transactions.
        except sqlite3.Error as e:
            print(f"Database Execution Error: {e}")
            raise e

    def executescript(self, script: str) -> None:
        """Executes a script containing multiple SQL statements"""
        try:
            cursor = self.conn.cursor()
            cursor.executescript(script)
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"Script Execution Error: {e}")
            raise e

    def query(self, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        """Executes a SELECT query and returns a list of dictionaries"""
        try:
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Convert sqlite3.Row objects to standard Python dictionaries
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Query Error: {e}")
            raise e

    def commit(self):
        """Commits the current transaction"""
        if self.conn:
            self.conn.commit()

    def close(self):
        """Closes the database connection"""
        if self.conn:
            self.conn.close()



# Assuming you have these imported from your previous files
# from models.database_schema import Table, Attribute, Relationship, RelationshipType, DatabaseEngine, DataType

class DatabaseSchema:
    """Main model class that holds the entire schema – SQLite Ready"""
    def __init__(self):
        self.tables: Dict[str, Table] = {}             
        self.relationships: List[Relationship] = []
        self.file_path: Optional[str] = None
        self.source_db_path: Optional[str] = None
        self.engine: Optional[DatabaseEngine] = None   

    # ========================
    # Table Management
    # ========================
    def create_table(self, name: str) -> Table:
        """Creates a new table and adds it to the schema."""
        # Check for duplicate names
        if self.find_table_by_name(name):
            raise ValueError(f"Table with name '{name}' already exists.")

        new_table = Table(name)
        self.tables[new_table.id] = new_table
        return new_table

    def delete_table(self, table_id: str) -> bool:
        """Deletes a table and removes any relationships connected to it."""
        if table_id in self.tables:
            # 1. Remove associated relationships first to avoid orphans
            self.relationships = [
                r for r in self.relationships 
                if r.source_table.id != table_id and r.target_table.id != table_id
            ]
            
            # 2. Delete the table
            del self.tables[table_id]
            return True
        return False

    def get_table(self, table_id: str) -> Optional[Table]:
        return self.tables.get(table_id)

    def get_all_tables(self) -> List[Table]:
        return list(self.tables.values())

    def rename_table(self, table_id: str, new_name: str) -> bool:
        """Renames a table if the new name doesn't exist."""
        table = self.get_table(table_id)
        if not table:
            return False
        
        # Check if another table already has this name
        existing = self.find_table_by_name(new_name)
        if existing and existing.id != table_id:
            raise ValueError(f"Table name '{new_name}' is already taken.")
            
        table.name = new_name
        return True

    # ========================
    # Relationship Management
    # ========================
    # models/database_schema.py

    def create_relationship(self,
                            source_table_id: str,
                            target_table_id: str,
                            rel_type: RelationshipType) -> List[Relationship]:
        """
        Creates relationships. 
        For N-N: Creates the Junction Table and TWO 1-N relationships.
        Returns a list of created relationships.
        """
        source = self.get_table(source_table_id)
        target = self.get_table(target_table_id)
        
        if not source or not target:
            raise ValueError("Source or Target table not found.")

        created_rels = []

        if rel_type == RelationshipType.MANY_TO_MANY:
            # --- Logic for N-N ---
            # 1. Create Junction Table
            junction_name = f"{source.name}_{target.name}"
            
            # Avoid duplicate table creation
            if self.find_table_by_name(junction_name):
                 raise ValueError(f"Junction table '{junction_name}' already exists.")

            junction_table = self.create_table(junction_name)
            
            # Position it nicely between source and target
            junction_table.position_x = (source.position_x + target.position_x) / 2
            junction_table.position_y = (source.position_y + target.position_y) / 2 + 60

            # 2. Create Rel 1: Source -> Junction (1-N)
            rel1 = Relationship(source, junction_table, RelationshipType.ONE_TO_MANY)
            self.relationships.append(rel1)
            self.update_relationship_foreign_keys(rel1)
            created_rels.append(rel1)

            # 3. Create Rel 2: Target -> Junction (1-N)
            rel2 = Relationship(target, junction_table, RelationshipType.ONE_TO_MANY)
            self.relationships.append(rel2)
            self.update_relationship_foreign_keys(rel2)
            created_rels.append(rel2)

        else:
            # --- Logic for 1-1 and 1-N ---
            new_rel = Relationship(source, target, rel_type)
            self.relationships.append(new_rel)
            self.update_relationship_foreign_keys(new_rel)
            created_rels.append(new_rel)
        
        return created_rels

    def delete_relationship(self, rel_id: str) -> bool:
        """Deletes a relationship."""
        for i, rel in enumerate(self.relationships):
            if rel.id == rel_id:
                # Note: We usually don't automatically delete the FK columns
                # because they might contain data. We just remove the link.
                del self.relationships[i]
                return True
        return False

    def update_relationship_foreign_keys(self, rel: Relationship) -> None:
        """
        Analyzes the relationship type and adds necessary Foreign Key attributes 
        or Junction Tables.
        """
        source = rel.source_table
        target = rel.target_table
        
        # Helper to create FK name (e.g., user_id)
        def create_fk_name(table_name):
            return f"{table_name.lower()}_id"

        if rel.rel_type == RelationshipType.ONE_TO_MANY:
            # 1-N: Add FK to the Target (Many side) pointing to Source
            fk_name = create_fk_name(source.name)
            # Check if it already exists to avoid duplicates
            if not any(a.name == fk_name for a in target.attributes):
                attr = Attribute(fk_name, DataType.INTEGER, is_foreign_key=True)
                target.add_attribute(attr)
                rel.target_attr = attr

        elif rel.rel_type == RelationshipType.ONE_TO_ONE:
            # 1-1: Add FK to Target (arbitrary choice, usually the 'dependent' one)
            fk_name = create_fk_name(source.name)
            if not any(a.name == fk_name for a in target.attributes):
                attr = Attribute(fk_name, DataType.INTEGER, is_foreign_key=True, is_nullable=False) # usually unique
                target.add_attribute(attr)
                rel.target_attr = attr

        elif rel.rel_type == RelationshipType.MANY_TO_MANY:
            # N-N: Create a Junction Table
            junction_name = f"{source.name}_{target.name}"
            
            # Check if this junction table already exists in our schema
            existing_junction = self.find_table_by_name(junction_name)
            
            if not existing_junction:
                junction_table = self.create_table(junction_name)
                
                # Add FK for Source
                fk_source = Attribute(create_fk_name(source.name), DataType.INTEGER, is_foreign_key=True)
                junction_table.add_attribute(fk_source)
                
                # Add FK for Target
                fk_target = Attribute(create_fk_name(target.name), DataType.INTEGER, is_foreign_key=True)
                junction_table.add_attribute(fk_target)
                
                # Link it to the relationship
                rel.junction_table = junction_table
            else:
                rel.junction_table = existing_junction

    # ========================
    # SQL Generation
    # ========================
    def generate_create_table_sql(self, table: Table) -> str:
        """Generates the CREATE TABLE statement for a single table."""
        if not table.attributes:
            return f"-- Table {table.name} has no columns, skipping."

        lines = []
        lines.append(f"CREATE TABLE IF NOT EXISTS {table.name} (")
        
        cols_sql = []
        for attr in table.attributes:
            parts = [f"    {attr.name} {attr.data_type.value}"]
            
            if attr.is_primary_key:
                parts.append("PRIMARY KEY")
                if attr.data_type == DataType.INTEGER: parts.append("AUTOINCREMENT")
            if not attr.is_nullable and not attr.is_primary_key: parts.append("NOT NULL")
            
            # --- FIX: Smart Default Value Handling (Prevent quoting functions) ---
            if attr.default_value is not None and str(attr.default_value).strip() != "":
                raw_val = str(attr.default_value).strip()
                
                # Clean up external quotes if user entered them
                if (raw_val.startswith("'") and raw_val.endswith("'")) or \
                   (raw_val.startswith('"') and raw_val.endswith('"')):
                    raw_val = raw_val[1:-1]

                upper_val = raw_val.upper()
                
                # Check for SQL functions or keywords
                if upper_val in ["CURRENT_TIMESTAMP", "NULL", "TRUE", "FALSE"] or \
                   upper_val.startswith("DATE(") or upper_val.startswith("DATETIME("):
                    val = raw_val # Do NOT quote
                elif raw_val.replace('.', '', 1).isdigit():
                    val = raw_val # Numeric
                else:
                    val = f"'{raw_val}'" # Quote as string safely
                
                parts.append(f"DEFAULT {val}")
            # ----------------------------------------------------------------------
                
            cols_sql.append(" ".join(parts))
        
        fks = table.get_foreign_keys()
        for fk in fks:
            referenced_table = fk.name.replace("_id", "") + "s" 
            cols_sql.append(f"    FOREIGN KEY({fk.name}) REFERENCES {referenced_table}(id)")

        lines.append(",\n".join(cols_sql))
        lines.append(");")
        return "\n".join(lines)

    def generate_full_sql_script(self) -> str:
        """Generates SQL for all tables in the schema."""
        script_parts = ["-- Database Schema Generated Script\n"]
        
        # 1. Standard Tables
        for table in self.tables.values():
            script_parts.append(self.generate_create_table_sql(table))
            script_parts.append("") # Empty line
            
        return "\n".join(script_parts)

    # ========================
    # Execution Engine
    # ========================
    def create_temporary_database(self, engine: str = "sqlite") -> DatabaseEngine:
        """Initializes the database engine."""
        self.engine = DatabaseEngine(in_memory=True)
        return self.engine

    def execute_sql_query(self, query: str) -> List[Dict[str, Any]]:
        """Executes a raw query on the active engine."""
        if not self.engine:
            raise RuntimeError("Database Engine not initialized. Call create_temporary_database() first.")
        return self.engine.query(query)

    def apply_schema_to_temp_db(self) -> None:
        """Generates the SQL script and applies it to the active database."""
        if not self.engine:
            self.create_temporary_database()
            
        sql_script = self.generate_full_sql_script()
        print(f"[*] Applying Schema to DB...")
        self.engine.executescript(sql_script)

    # ========================
    # Persistence (JSON)
    # ========================
    def save_to_file(self, path: str) -> bool:
        """Saves the schema structure to a JSON file."""
        data = {
            "tables": [],
            "relationships": []
        }
        
        # Serialize Tables
        for t in self.tables.values():
            t_data = {
                "id": t.id,
                "name": t.name,
                "position_x": t.position_x,
                "position_y": t.position_y,
                "attributes": []
            }
            for a in t.attributes:
                t_data["attributes"].append({
                    "id": a.id,
                    "name": a.name,
                    "type": a.data_type.name, # Enum name string
                    "pk": a.is_primary_key,
                    "fk": a.is_foreign_key,
                    "nullable": a.is_nullable,
                    "default": a.default_value
                })
            data["tables"].append(t_data)
            
        # Serialize Relationships
        for r in self.relationships:
            r_data = {
                "id": r.id,
                "source_table_id": r.source_table.id,
                "target_table_id": r.target_table.id,
                "type": r.rel_type.value
            }
            data["relationships"].append(r_data)
            
        try:
            with open(path, 'w') as f:
                json.dump(data, f, indent=4)
            self.file_path = path
            return True
        except Exception as e:
            print(f"[Error] Save failed: {e}")
            return False

    def load_from_file(self, path: str) -> bool:
        """Loads schema from a JSON file. (Simplified implementation)"""
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            
            # Clear current state
            self.tables = {}
            self.relationships = []
            
            # Reconstruct Tables
            for t_data in data.get("tables", []):
                new_table = Table(t_data["name"])
                new_table.id = t_data.get("id", str(uuid.uuid4()))
                new_table.position_x = t_data.get("position_x", 0)
                new_table.position_y = t_data.get("position_y", 0)
                
                for a_data in t_data.get("attributes", []):
                    # Convert string type back to Enum
                    dtype = getattr(DataType, a_data["type"], DataType.TEXT)
                    
                    attr = Attribute(
                        name=a_data["name"],
                        data_type=dtype,
                        is_primary_key=a_data["pk"],
                        is_foreign_key=a_data.get("fk", False),
                        is_nullable=a_data["nullable"],
                        default_value=a_data["default"]
                    )
                    attr.id = a_data.get("id", str(uuid.uuid4()))
                    new_table.attributes.append(attr)
                
                self.tables[new_table.id] = new_table

            # Reconstruct Relationships logic would go here
            for r_data in data.get("relationships", []):
                source_id = r_data["source_table_id"]
                target_id = r_data["target_table_id"]
                
                # Find the table objects by ID
                source_table = self.tables.get(source_id)
                target_table = self.tables.get(target_id)
                
                if source_table and target_table:
                    # Convert string type back to Enum
                    rel_type = RelationshipType(r_data["type"])
                    
                    # Create relationship object directly (avoiding create_relationship to prevent duplicate FKs)
                    new_rel = Relationship(source_table, target_table, rel_type)
                    new_rel.id = r_data.get("id", str(uuid.uuid4()))
                    
                    # Try to link specific attributes if needed (Optional for visual only)
                    # For now, just restoring the link is enough for the UI lines
                    
                    self.relationships.append(new_rel)
            
            self.file_path = path
            return True
        except Exception as e:
            print(f"[Error] Load failed: {e}")
            return False

    def export_sql_file(self, path: str) -> bool:
        """Exports the generated SQL to a .sql file."""
        try:
            sql = self.generate_full_sql_script()
            with open(path, 'w') as f:
                f.write(sql)
            return True
        except Exception as e:
            print(f"[Error] Export SQL failed: {e}")
            return False

    # ========================
    # Utilities
    # ========================
    def is_schema_valid(self) -> Tuple[bool, List[str]]:
        """Checks for common errors (tables without PK, duplicates, etc.)."""
        errors = []
        for table in self.tables.values():
            if not table.attributes:
                errors.append(f"Table '{table.name}' has no columns.")
            if not table.get_primary_key():
                errors.append(f"Table '{table.name}' has no Primary Key.")
        
        return (len(errors) == 0, errors)

    def find_table_by_name(self, name: str) -> Optional[Table]:
        """Case-insensitive search for a table."""
        for table in self.tables.values():
            if table.name.lower() == name.lower():
                return table
        return None
    
    def import_from_existing_db(self, db_path: str) -> bool:
        """
        Imports schema AND DATA from an existing SQLite database.
        Safely handles connections to avoid database locks.
        """
        if not os.path.exists(db_path):
            print(f"[Error] Database file not found: {db_path}")
            return False

        try:
            # --- Part 1: Import Schema (Structure) ---
            # Connect to source just to read structure
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 1. Clear current schema in Model
            self.tables = {}
            self.relationships = []
            
            # 2. Fetch all table names
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            tables_data = cursor.fetchall()

            # Auto Layout Variables
            x_pos = 50
            y_pos = 50
            x_gap = 240
            y_gap = 300
            cols_limit = 4
            col_counter = 0

            # 3. Build Table Objects
            for table_row in tables_data:
                table_name = table_row[0]
                new_table = Table(table_name)
                
                # Layout
                new_table.position_x = x_pos
                new_table.position_y = y_pos
                col_counter += 1
                if col_counter >= cols_limit:
                    col_counter = 0
                    x_pos = 50
                    y_pos += y_gap
                else:
                    x_pos += x_gap

                # Columns
                cursor.execute(f"PRAGMA table_info('{table_name}')")
                columns_data = cursor.fetchall()
                
                for col_data in columns_data:
                    col_name = col_data[1]
                    col_type_str = col_data[2].upper() if col_data[2] else "TEXT"
                    is_not_null = bool(col_data[3])
                    default_val = col_data[4]
                    is_pk = bool(col_data[5])

                    mapped_type = DataType.TEXT
                    if "INT" in col_type_str: mapped_type = DataType.INTEGER
                    elif any(x in col_type_str for x in ["REAL", "FLOAT", "DOUBLE"]): mapped_type = DataType.REAL
                    elif "BLOB" in col_type_str: mapped_type = DataType.BLOB
                    elif "BOOL" in col_type_str: mapped_type = DataType.BOOLEAN
                    elif "DATETIME" in col_type_str: mapped_type = DataType.DATETIME
                    elif "DATE" in col_type_str: mapped_type = DataType.DATE

                    attr = Attribute(col_name, mapped_type, is_pk, False, not is_not_null, default_val)
                    new_table.attributes.append(attr)
                
                self.tables[new_table.id] = new_table

            # 4. Import Relationships
            for t_obj in self.tables.values():
                cursor.execute(f"PRAGMA foreign_key_list('{t_obj.name}')")
                fks = cursor.fetchall()
                for fk_row in fks:
                    target_table_name = fk_row[2]
                    source_col_name = fk_row[3]
                    target_table = self.find_table_by_name(target_table_name)
                    if target_table:
                        for attr in t_obj.attributes:
                            if attr.name == source_col_name:
                                attr.is_foreign_key = True
                        rel = Relationship(target_table, t_obj, RelationshipType.ONE_TO_MANY)
                        self.relationships.append(rel)

            # --- CRITICAL FIX: Close connection BEFORE Attach ---
            conn.close() 
            
            # --- Part 2: Import Data (Copy Rows) ---
            # 1. Initialize the internal temporary engine
            self.create_temporary_database()
            
            # 2. Create the empty tables in the temp DB
            self.apply_schema_to_temp_db()
            
            # 3. Copy data using ATTACH
            if self.engine and self.engine.conn:
                try:
                    # Note: Handle Windows paths correctly for SQLite
                    safe_path = db_path.replace('\\', '/')
                    self.engine.execute(f"ATTACH DATABASE '{safe_path}' AS source_db")
                    
                    for t in self.tables.values():
                        try:
                            self.engine.execute(f"INSERT INTO main.{t.name} SELECT * FROM source_db.{t.name}")
                        except Exception as copy_error:
                            print(f"[Warning] Could not copy data for table {t.name}: {copy_error}")
                    
                    self.engine.execute("DETACH DATABASE source_db")
                    print("[Info] Data copied successfully.")
                    
                except Exception as e:
                    print(f"[Error] Data copy failed: {e}")

            self.file_path = db_path
            self.source_db_path = db_path
            return True

        except Exception as e:
            print(f"[Error] Import failed: {e}")
            return False
        
    def save_to_sqlite(self, target_path: str = None) -> bool:
        """
        Saves the current in-memory database (Schema + Data) to a SQLite file.
        Uses SQLite Backup API for safety.
        """
        path = target_path if target_path else self.source_db_path
        
        if not path:
            print("[Error] No target path specified for saving DB.")
            return False

        # 1. GUARANTEE ENGINE INITIALIZATION: 
        #    If no engine is active (e.g., after loading a JSON or on startup), 
        #    create one and apply the current schema/data state to it.
        if not self.engine:
            try:
                self.create_temporary_database()
                # Applying schema creates the empty tables ready for data backup/insertion
                self.apply_schema_to_temp_db() 
            except Exception as e:
                print(f"[Error] Failed to initialize engine for save: {e}")
                return False
        
        # Double check after attempt
        if not self.engine or not self.engine.conn:
            print("[Error] No active database engine after initialization attempt.")
            return False

        try:
            # 2. Connect to the target file
            dest_conn = sqlite3.connect(path)
            
            # 3. Backup memory DB to file (This overwrites the file with current state)
            # This handles schema and all data currently loaded in self.engine.conn
            self.engine.conn.backup(dest_conn)
            
            dest_conn.close()
            print(f"[Info] Database successfully saved to: {path}")
            return True
            
        except Exception as e:
            print(f"[Error] Failed to save database: {e}")
            return False
                    
    def refresh_schema_from_memory(self) -> bool:
        """
        Re-reads the schema from the active in-memory engine.
        Crucial for updating the canvas after DDL execution in the Terminal.
        Preserves positions of existing tables.
        """
        if not self.engine or not self.engine.conn:
            return False

        try:
            cursor = self.engine.conn.cursor()
            
            # 1. Backup current positions
            old_positions = {t.id: (t.position_x, t.position_y) for t in self.tables.values()}
            old_names_map = {t.name: t.id for t in self.tables.values()}

            # 2. Clear Schema
            self.tables = {}
            self.relationships = []

            # 3. Read Tables from Memory
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            tables_data = cursor.fetchall()

            x_pos, y_pos = 50, 50
            x_gap, y_gap = 240, 300
            cols_limit = 4
            col_counter = 0

            for table_row in tables_data:
                table_name = table_row[0]
                new_table = Table(table_name)
                
                # Restore position if table existed, else new layout
                if table_name in old_names_map:
                    old_id = old_names_map[table_name]
                    if old_id in old_positions:
                        new_table.position_x, new_table.position_y = old_positions[old_id]
                else:
                    # New Table Position
                    new_table.position_x = x_pos
                    new_table.position_y = y_pos
                    col_counter += 1
                    if col_counter >= cols_limit:
                        col_counter = 0; x_pos = 50; y_pos += y_gap
                    else:
                        x_pos += x_gap

                # Read Columns
                cursor.execute(f"PRAGMA table_info('{table_name}')")
                for col_data in cursor.fetchall():
                    col_type = col_data[2].upper() if col_data[2] else "TEXT"
                    
                    # Placeholder for mapping logic (assuming _map_sql_type exists or done inline)
                    mapped_type = self._map_sql_type(col_type) 
                    
                    new_table.attributes.append(Attribute(
                        col_data[1], mapped_type, bool(col_data[5]), False, not bool(col_data[3]), col_data[4]
                    ))
                
                self.tables[new_table.id] = new_table

            # 4. Read Relationships
            for t_obj in self.tables.values():
                cursor.execute(f"PRAGMA foreign_key_list('{t_obj.name}')")
                for fk_row in cursor.fetchall():
                    target = self.find_table_by_name(fk_row[2])
                    if target:
                        for attr in t_obj.attributes:
                            if attr.name == fk_row[3]: attr.is_foreign_key = True
                        
                        # Fix for N-N: We assume FK means 1-N relationship where Target holds the FK
                        rel = Relationship(target, t_obj, RelationshipType.ONE_TO_MANY)
                        self.relationships.append(rel)

            return True
        except Exception as e:
            print(f"[Error] Refresh from memory failed: {e}")
            return False
            
    # Add _map_sql_type helper if it was outside the class previously
    def _map_sql_type(self, sql_type: str):
        # This function should be defined inside DatabaseSchema or globally
        if "INT" in sql_type: return DataType.INTEGER
        if "TEXT" in sql_type: return DataType.TEXT
        if "REAL" in sql_type: return DataType.REAL
        return DataType.TEXT