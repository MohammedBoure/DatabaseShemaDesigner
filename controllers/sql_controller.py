# controllers/sql_controller.py
from typing import List, Dict, Any

# 1. Explicitly import backend model classes
# This ensures data type awareness and enables IDE autocomplete features
from models.database_schema import DatabaseSchema

class SQLController:
    """
    Controller responsible for handling SQL generation and execution logic.
    It acts as a bridge between the DatabaseSchema model and the SQL/Query Views.
    """
    
    # 2. Type Hinting
    # Now the IDE knows that 'model' must be an instance of 'DatabaseSchema'
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def refresh_sql(self):
        """
        Generates the full SQL script from the current model state 
        and updates the SQL Panel in the View.
        """
        try:
            # Since we used type hinting, the IDE knows this method exists in DatabaseSchema
            sql_script = self.model.generate_full_sql_script()
            
            # Update the View
            if hasattr(self.view, 'sql_panel'):
                self.view.sql_panel.set_text(sql_script)
            else:
                print("[Debug] SQLController: 'sql_panel' not found in View.")

        except Exception as e:
            print(f"[Error] Failed to refresh SQL: {e}")

    def execute_query_from_ui(self):
        """
        Retrieves the query from the UI, syncs the schema, executes it, 
        and shows results.
        """
        if not hasattr(self.view, 'query_panel'):
            return

        query_text = self.view.query_panel.get_query_text()
        
        if not query_text or not query_text.strip():
            self.view.query_panel.show_error("Please enter a SQL query.")
            return

        try:
            # Sync the schema with the temporary database
            self.model.apply_schema_to_temp_db()
            
            # Execute the query
            # Results are returned as a list of dictionaries
            results: List[Dict[str, Any]] = self.model.execute_sql_query(query_text)
            
            # Display results
            self.view.query_panel.show_results(results)
            
            if hasattr(self.view.query_panel, 'show_status'):
                self.view.query_panel.show_status(f"Query executed. Rows: {len(results)}", success=True)

        except Exception as e:
            error_msg = str(e)
            print(f"[SQL Execution Error] {error_msg}")
            self.view.query_panel.show_error(error_msg)