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


class DatabaseSchema:
    """Main model class that holds the entire schema – SQLite Ready"""
    def __init__(self):
        self.tables: Dict[str, Table] = {}              # id → Table
        self.relationships: List[Relationship] = []
        self.file_path: Optional[str] = None
        self.engine: Optional[DatabaseEngine] = None    # Will hold live SQLite connection

    # ========================
    # Table Management
    # ========================
    def create_table(self, name: str) -> Table:
        pass

    def delete_table(self, table_id: str) -> bool:
        pass

    def get_table(self, table_id: str) -> Optional[Table]:
        pass

    def get_all_tables(self) -> List[Table]:
        pass

    def rename_table(self, table_id: str, new_name: str) -> bool:
        pass

    # ========================
    # Relationship Management
    # ========================
    def create_relationship(self,
                            source_table_id: str,
                            target_table_id: str,
                            rel_type: RelationshipType) -> Relationship:
        pass

    def delete_relationship(self, rel_id: str) -> bool:
        pass

    def update_relationship_foreign_keys(self, rel: Relationship) -> None:
        pass

    # ========================
    # SQL Generation
    # ========================
    def generate_create_table_sql(self, table: Table) -> str:
        pass

    def generate_full_sql_script(self) -> str:
        pass

    # ========================
    # Execution Engine (temporary DB)
    # ========================
    def create_temporary_database(self, engine: str = "sqlite") -> DatabaseEngine:
        pass

    def execute_sql_query(self, query: str) -> List[Dict[str, Any]]:
        pass

    def apply_schema_to_temp_db(self) -> None:
        pass

    # ========================
    # Persistence
    # ========================
    def save_to_file(self, path: str) -> bool:
        pass

    def load_from_file(self, path: str) -> bool:
        pass

    def export_sql_file(self, path: str) -> bool:
        pass

    # ========================
    # Utilities
    # ========================
    def is_schema_valid(self) -> Tuple[bool, List[str]]:
        pass

    def find_table_by_name(self, name: str) -> Optional[Table]:
        pass