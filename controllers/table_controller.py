# controllers/table_controller.py
from typing import Optional
from models.database_schema import DatabaseSchema

class TableController:
    """
    Manages table operations: Creating, Deleting, and Renaming tables.
    """
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def add_new_table(self):
        """
        Called when user clicks 'Add Table'. 
        Opens a dialog to get the name, updates the model, then updates the canvas.
        """
        # 1. Get name from View (via a Dialog)
        # We assume the View has a helper method to show input dialog
        if not hasattr(self.view, 'show_add_table_dialog'):
            print("[Debug] View missing 'show_add_table_dialog'")
            return

        table_name = self.view.show_add_table_dialog()
        
        # If user cancelled or entered empty string
        if not table_name:
            return

        try:
            # 2. Update Model
            new_table = self.model.create_table(table_name)
            
            # 3. Update View (Draw the table on the canvas)
            if hasattr(self.view, 'canvas'):
                self.view.canvas.add_table_block(new_table)
            
            print(f"[Info] Table '{table_name}' added successfully.")

        except ValueError as e:
            # Handle duplicate names or invalid inputs
            self.view.show_error(str(e))

    def delete_table(self, table_id: str):
        """
        Deletes a table by ID from both Model and View.
        """
        # 1. Update Model
        if self.model.delete_table(table_id):
            # 2. Update View
            if hasattr(self.view, 'canvas'):
                self.view.canvas.remove_table_block(table_id)
            print(f"[Info] Table {table_id} deleted.")
        else:
            self.view.show_error("Failed to delete table. Table not found.")

    def rename_table(self, table_id: str, new_name: str):
        """
        Renames a table.
        """
        try:
            # 1. Update Model
            self.model.rename_table(table_id, new_name)
            
            # 2. Update View
            if hasattr(self.view, 'canvas'):
                self.view.canvas.update_table_name(table_id, new_name)
                
        except ValueError as e:
            self.view.show_error(str(e))