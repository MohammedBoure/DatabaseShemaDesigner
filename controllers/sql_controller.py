# controllers/sql_controller.py
from typing import List, Dict, Any
from models.database_schema import DatabaseSchema
from views.sql_tools import SQLViewerDialog, QueryExecutorDialog
from views.sql_terminal import SQLTerminalDialog

class SQLController:
    """
    Manages the SQL Viewer and Query Executor dialogs.
    Handles SQL generation, query execution, and data viewing/editing.
    """
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.main_window = view
        self.sql_dialog = None
        self.query_dialog = None
        self.terminal_dialog = None
        
    
    
    def show_terminal(self):
        """Opens the black-screen SQL terminal"""
        if self.terminal_dialog is None:
            self.terminal_dialog = SQLTerminalDialog(self.main_window)
            # Connect the custom signal from the terminal widget
            self.terminal_dialog.terminal.command_entered.connect(self.execute_terminal_command)
        
        self.terminal_dialog.show()
        self.terminal_dialog.raise_()
        self.terminal_dialog.activateWindow()

    def execute_terminal_command(self, query_text):
        """Executes a command from the terminal and formats the output as text"""
        try:
            # 1. Sync
            self.model.apply_schema_to_temp_db()
            
            # 2. Execute
            results = self.model.execute_sql_query(query_text)
            
            # 3. Format Output (Text Table)
            formatted_output = self._format_results_as_text(results)
            self.terminal_dialog.write(formatted_output)

        except Exception as e:
            self.terminal_dialog.write(f"Error: {str(e)}")

    def _format_results_as_text(self, rows: List[Dict[str, Any]]) -> str:
        """Helper to convert list of dicts to a pretty text table"""
        if not rows:
            return "Query executed successfully. No results returned."

        headers = list(rows[0].keys())
        
        # Calculate column widths
        col_widths = {h: len(h) for h in headers}
        for row in rows:
            for h in headers:
                val_len = len(str(row[h]))
                if val_len > col_widths[h]:
                    col_widths[h] = val_len

        # Build Separator
        separator = "+"
        for h in headers:
            separator += "-" * (col_widths[h] + 2) + "+"
            
        # Build Output
        output = [separator]
        
        # Header Row
        header_str = "|"
        for h in headers:
            header_str += f" {h:<{col_widths[h]}} |"
        output.append(header_str)
        output.append(separator)
        
        # Data Rows
        for row in rows:
            row_str = "|"
            for h in headers:
                val = str(row[h]) if row[h] is not None else "NULL"
                row_str += f" {val:<{col_widths[h]}} |"
            output.append(row_str)
            
        output.append(separator)
        output.append(f"({len(rows)} rows)")
        
        return "\n".join(output)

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
            # Connect Save Signal
            self.query_dialog.save_requested.connect(self.save_table_changes)
        
        # When opening generically, disable edit mode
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
        """
        Opens Query Dialog in EDIT MODE for a specific table.
        """
        table = self.model.get_table(table_id)
        if not table: return

        # Get Primary Key for editing
        pk_attr = table.get_primary_key()
        pk_name = pk_attr.name if pk_attr else None

        # Open Dialog
        if self.query_dialog is None:
            self.query_dialog = QueryExecutorDialog(self.main_window)
            self.query_dialog.run_button.clicked.connect(self.execute_query)
            self.query_dialog.save_requested.connect(self.save_table_changes)

        # Configure Edit Mode
        if pk_name:
            self.query_dialog.enable_edit_mode(table.name, pk_name)
        else:
            self.query_dialog.disable_edit_mode() # Can't edit without PK
            
        self.query_dialog.show()
        self.query_dialog.raise_()
        self.query_dialog.activateWindow()

        # Run SELECT Query
        query = f"SELECT * FROM {table.name};"
        self.query_dialog.editor.setText(query)
        self.execute_query()

    def save_table_changes(self):
        """
        Generates UPDATE/INSERT/DELETE statements based on UI changes.
        """
        if not self.query_dialog or not self.query_dialog.edit_mode:
            return

        dialog = self.query_dialog
        table = dialog.current_table
        pk_col = dialog.pk_column
        pk_idx = dialog.pk_col_index

        if pk_idx == -1:
            dialog.show_error("Cannot save: Primary Key column not found in results.")
            return

        try:
            queries = []

            # 1. Handle DELETES
            for pk_val in dialog.deleted_pks:
                # Ensure quotes for string PKs if necessary
                queries.append(f"DELETE FROM {table} WHERE {pk_col} = '{pk_val}';")

            # 2. Handle INSERTS (New Rows)
            # Get headers to know column names
            headers = []
            for c in range(dialog.table_results.columnCount()):
                item = dialog.table_results.horizontalHeaderItem(c)
                headers.append(item.text())

            for row in dialog.new_rows:
                col_names = []
                values = []
                for c, header in enumerate(headers):
                    item = dialog.table_results.item(row, c)
                    val = item.text().strip()
                    
                    # Skip PK for auto-increment if empty
                    if header == pk_col and val == "":
                        continue
                    
                    col_names.append(header)
                    # Simple handling for values
                    values.append(f"'{val}'")
                
                if col_names:
                    cols_str = ", ".join(col_names)
                    vals_str = ", ".join(values)
                    queries.append(f"INSERT INTO {table} ({cols_str}) VALUES ({vals_str});")

            # 3. Handle UPDATES (Edited Rows)
            for row in dialog.edited_rows:
                # Need PK value to identify row
                pk_item = dialog.table_results.item(row, pk_idx)
                if not pk_item: continue
                pk_val = pk_item.text()

                updates = []
                for c, header in enumerate(headers):
                    if header == pk_col: continue # Don't update PK
                    
                    item = dialog.table_results.item(row, c)
                    val = item.text().strip()
                    updates.append(f"{header} = '{val}'")
                
                if updates:
                    set_str = ", ".join(updates)
                    queries.append(f"UPDATE {table} SET {set_str} WHERE {pk_col} = '{pk_val}';")

            # Execute Batch
            if queries:
                full_script = "\n".join(queries)
                
                # Apply changes to temp DB
                self.model.apply_schema_to_temp_db() 
                self.model.engine.executescript(full_script)
                
                dialog.show_info(f"Successfully executed {len(queries)} changes.")
                
                # Refresh Data to show new state (and new IDs)
                self.execute_query()
                
                # Reset trackers
                dialog.deleted_pks = []
                dialog.edited_rows = set()
                dialog.new_rows = []
            else:
                dialog.show_info("No changes to save.")

        except Exception as e:
            dialog.show_error(f"Failed to save changes: {e}")