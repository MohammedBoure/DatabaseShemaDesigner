# models/database_schema.py
import sqlite3
import uuid
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum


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


import sqlite3
import uuid
import json
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum

# Assuming you have these imported from your previous files
# from models.database_schema import Table, Attribute, Relationship, RelationshipType, DatabaseEngine, DataType

class DatabaseSchema:
    """Main model class that holds the entire schema – SQLite Ready"""
    def __init__(self):
        self.tables: Dict[str, Table] = {}              # id -> Table
        self.relationships: List[Relationship] = []
        self.file_path: Optional[str] = None
        self.engine: Optional[DatabaseEngine] = None    # Will hold live SQLite connection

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
    def create_relationship(self,
                            source_table_id: str,
                            target_table_id: str,
                            rel_type: RelationshipType) -> Relationship:
        """Creates a relationship and automatically updates Foreign Keys."""
        source = self.get_table(source_table_id)
        target = self.get_table(target_table_id)
        
        if not source or not target:
            raise ValueError("Source or Target table not found.")

        # Create the relationship object
        new_rel = Relationship(source, target, rel_type)
        self.relationships.append(new_rel)

        # Automatically add FK columns based on type
        self.update_relationship_foreign_keys(new_rel)
        
        return new_rel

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
            # E.g., "id INTEGER PRIMARY KEY"
            parts = [f"    {attr.name} {attr.data_type.value}"]
            
            if attr.is_primary_key:
                parts.append("PRIMARY KEY")
                if attr.data_type == DataType.INTEGER:
                    parts.append("AUTOINCREMENT") # SQLite specific
            
            if not attr.is_nullable and not attr.is_primary_key:
                parts.append("NOT NULL")
            
            if attr.default_value is not None:
                val = attr.default_value
                if isinstance(val, str):
                    val = f"'{val}'"
                parts.append(f"DEFAULT {val}")
                
            cols_sql.append(" ".join(parts))
        
        # Add Foreign Key Constraints at the bottom
        fks = table.get_foreign_keys()
        for fk in fks:
            # Infer referenced table from name (simple heuristic: user_id -> users)
            # In a production app, you would use the Relationship object to find the exact parent.
            # Here is a basic implementation assuming standard naming convention:
            referenced_table = fk.name.replace("_id", "") + "s" # e.g. user -> users
            # Or simplified:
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
            # (Requires mapping IDs back to Table objects)
            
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