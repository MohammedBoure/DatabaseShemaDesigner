# controllers/sql_controller.py
from typing import List, Dict, Any
from PySide6.QtCore import QObject, Signal # REQUIRED for Signals
from models.database_schema import DatabaseSchema
from views.sql_tools import SQLViewerDialog, QueryExecutorDialog
from views.sql_terminal import SQLTerminalDialog # Assumed location

# Inherit from QObject to use Signals
class SQLController(QObject):
    """
    Manages the SQL Viewer and Query Executor dialogs.
    Handles SQL generation, query execution, and data viewing/editing.
    """
    
    # Signal emitted when a DDL command (CREATE, DROP, ALTER) is executed in Terminal
    schema_changed = Signal()

    def __init__(self, model: DatabaseSchema, view):
        super().__init__() # Initialize QObject
        self.model = model
        self.main_window = view
        
        self.sql_dialog = None
        self.query_dialog = None
        self.terminal_dialog = None

    # ==========================================================
    # --- GUI EXECUTOR LOGIC (Provided in your prompt) ---
    # ==========================================================
    
    def show_sql_dialog(self):
        try:
            sql_script = self.model.generate_full_sql_script()
            self.sql_dialog = SQLViewerDialog(self.main_window)
            self.sql_dialog.set_sql(sql_script)
            self.sql_dialog.show()
        except Exception as e:
            if hasattr(self.main_window, 'show_error'):
                self.main_window.show_error(str(e))
            else:
                print(f"Error: {e}")

    def show_query_dialog(self):
        if self.query_dialog is None:
            self.query_dialog = QueryExecutorDialog(self.main_window)
            self.query_dialog.run_button.clicked.connect(self.execute_query)
            self.query_dialog.save_requested.connect(self.save_table_changes)
        
        self.query_dialog.disable_edit_mode()
        self.query_dialog.show()
        self.query_dialog.raise_()
        self.query_dialog.activateWindow()

    def execute_query(self):
        if not self.query_dialog: return

        query_text = self.query_dialog.get_query_text()
        if not query_text or not query_text.strip():
            self.query_dialog.show_error("Please enter a SQL query.")
            return

        try:
            self.model.apply_schema_to_temp_db()
            results = self.model.execute_sql_query(query_text)
            self.query_dialog.show_results(results)
        except Exception as e:
            self.query_dialog.show_error(str(e))

    def view_table_data(self, table_id: str):
        """Opens Query Dialog in EDIT MODE for a specific table."""
        table = self.model.get_table(table_id)
        if not table: return

        pk_attr = table.get_primary_key()
        pk_name = pk_attr.name if pk_attr else None

        if self.query_dialog is None:
            self.query_dialog = QueryExecutorDialog(self.main_window)
            self.query_dialog.run_button.clicked.connect(self.execute_query)
            self.query_dialog.save_requested.connect(self.save_table_changes)

        if pk_name:
            self.query_dialog.enable_edit_mode(table.name, pk_name)
        else:
            self.query_dialog.disable_edit_mode()
            
        self.query_dialog.show()
        self.query_dialog.raise_()
        self.query_dialog.activateWindow()

        query = f"SELECT * FROM {table.name};"
        self.query_dialog.editor.setText(query)
        self.execute_query()

    def save_table_changes(self):
        """Generates UPDATE/INSERT/DELETE statements based on UI changes."""
        if not self.query_dialog or not self.query_dialog.edit_mode: return
        dialog = self.query_dialog
        table = dialog.current_table
        pk_col = dialog.pk_column
        pk_idx = dialog.pk_col_index

        if pk_idx == -1:
            dialog.show_error("Cannot save: Primary Key column not found in results.")
            return

        try:
            queries = []
            # 1. Deletes
            for pk_val in dialog.deleted_pks:
                queries.append(f"DELETE FROM {table} WHERE {pk_col} = '{pk_val}';")

            # 2. Inserts
            headers = [dialog.table_results.horizontalHeaderItem(c).text() for c in range(dialog.table_results.columnCount())]
            for row in dialog.new_rows:
                col_names = []
                values = []
                for c, header in enumerate(headers):
                    item = dialog.table_results.item(row, c)
                    val = item.text().strip()
                    if header == pk_col and val == "": continue
                    col_names.append(header)
                    values.append(f"'{val}'")
                if col_names:
                    queries.append(f"INSERT INTO {table} ({', '.join(col_names)}) VALUES ({', '.join(values)});")

            # 3. Updates
            for row in dialog.edited_rows:
                pk_item = dialog.table_results.item(row, pk_idx)
                if not pk_item: continue
                pk_val = pk_item.text()
                updates = []
                for c, header in enumerate(headers):
                    if header == pk_col: continue
                    item = dialog.table_results.item(row, c)
                    val = item.text().strip()
                    updates.append(f"{header} = '{val}'")
                if updates:
                    queries.append(f"UPDATE {table} SET {', '.join(updates)} WHERE {pk_col} = '{pk_val}';")

            if queries:
                full_script = "\n".join(queries)
                self.model.apply_schema_to_temp_db() 
                self.model.engine.executescript(full_script)
                dialog.show_info(f"Successfully executed {len(queries)} changes.")
                self.execute_query() # Refresh grid
                dialog.deleted_pks = []
                dialog.edited_rows = set()
                dialog.new_rows = []
            else:
                dialog.show_info("No changes to save.")

        except Exception as e:
            dialog.show_error(f"Failed to save changes: {e}")

    # ==========================================================
    # --- SQL TERMINAL LOGIC (Black Screen) ---
    # ==========================================================

    def show_terminal(self):
        """Opens the black-screen SQL terminal"""
        if self.terminal_dialog is None:
            self.terminal_dialog = SQLTerminalDialog(self.main_window)
            self.terminal_dialog.terminal.command_entered.connect(self.execute_terminal_command)
        
        self.terminal_dialog.show()
        self.terminal_dialog.raise_()
        self.terminal_dialog.activateWindow()

    def execute_terminal_command(self, query_text):
        """Executes a command from the terminal, detects DDL, and triggers refresh."""
        try:
            if not self.model.engine:
                self.model.create_temporary_database()

            is_select = query_text.strip().upper().startswith("SELECT") or query_text.strip().upper().startswith("PRAGMA")
            
            if is_select:
                results = self.model.execute_sql_query(query_text)
                formatted_output = self._format_results_as_text(results)
                self.terminal_dialog.write(formatted_output)
            else:
                # DDL / DML
                self.model.engine.executescript(query_text)
                self.terminal_dialog.write("Command executed successfully.")
                
                # Check for Schema Changes (DDL)
                upper_q = query_text.strip().upper()
                if any(x in upper_q for x in ["CREATE TABLE", "DROP TABLE", "ALTER TABLE"]):
                    self.terminal_dialog.write("[System] Schema change detected. Refreshing view...")
                    
                    # Reload Model from the Engine we just modified
                    if hasattr(self.model, 'refresh_schema_from_memory') and self.model.refresh_schema_from_memory():
                        self.schema_changed.emit() # Notify MainController
                    else:
                        self.terminal_dialog.write("[Error] Failed to refresh schema view.")

        except Exception as e:
            self.terminal_dialog.write(f"Error: {str(e)}")

    def _format_results_as_text(self, rows: List[Dict[str, Any]]) -> str:
        """Helper to convert list of dicts to a pretty text table for terminal output."""
        if not rows: return "Query executed. No results."

        headers = list(rows[0].keys())
        col_widths = {h: max(len(h), 4) for h in headers} # Min width 4
        for row in rows:
            for h in headers:
                col_widths[h] = max(col_widths[h], len(str(row[h])))
        
        separator = "+" + "+".join(["-" * (col_widths[h] + 2) for h in headers]) + "+"
        header_str = "|" + "|".join([f" {h:<{col_widths[h]}} " for h in headers]) + "|"
        
        output = [separator, header_str, separator]
        for row in rows:
            row_str = "|"
            for h in headers:
                val = str(row[h]) if row[h] is not None else "NULL"
                row_str += f" {val:<{col_widths[h]}} " + "|"
            output.append(row_str)
        output.append(separator)
        output.append(f"({len(rows)} rows)")
        return "\n".join(output)