# controllers/table_controller.py
from models.database_schema import DatabaseSchema, Attribute, DataType, RelationshipType
from views.dialogs import TableDialog

class TableController:
    """
    Manages table operations (Add, Edit, Delete) and ensures the Canvas 
    is perfectly synced with the Model state.
    """
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def add_new_table(self):
        """Adds a new table and handles initial relationships"""
        existing_tables = self.model.get_all_tables()
        dialog = TableDialog(self.view, available_tables=existing_tables)
        
        if dialog.exec():
            data = dialog.get_data()
            try:
                # 1. Create Table in Model
                new_table = self.model.create_table(data['name'])
                self._apply_attributes(new_table, data['attributes'])

                # 2. Create Relationships in Model
                # Note: Relationship creation automatically adds FK columns to target tables
                for rel_data in data['relationships']:
                    target_id = rel_data['target_id']
                    r_type = RelationshipType(rel_data['type'])
                    self.model.create_relationship(new_table.id, target_id, r_type)

                # 3. Update View (Single Source of Truth)
                # Instead of adding manually, we force a full refresh to handle 
                # new tables, new relationships, and updated target tables (FKs) all at once.
                self._refresh_entire_canvas_view()

            except ValueError as e:
                self.view.show_error(str(e))

    def edit_table(self, table_id):
        """
        Edits an existing table. 
        Re-syncs everything to ensure visual consistency.
        """
        table = self.model.get_table(table_id)
        if not table: return

        # Prepare data for Dialog
        others = [t for t in self.model.get_all_tables() if t.id != table_id]
        current_rels = [r for r in self.model.relationships if r.source_table.id == table.id]

        dialog = TableDialog(self.view, table=table, available_tables=others, current_relationships=current_rels)
        
        if dialog.exec():
            data = dialog.get_data()
            
            try:
                # 1. Update Name
                if table.name != data['name']:
                    self.model.rename_table(table.id, data['name'])
                    # No need to update canvas manually, full refresh will handle it

                # 2. Update Attributes (Full Replace Strategy)
                # We clear attributes and re-add them to ensure order and types match dialog
                table.attributes.clear()
                self._apply_attributes(table, data['attributes'])

                # 3. Update Relationships
                # Strategy: 
                # a. Delete ALL existing relationships where this table is source
                # b. Re-create them based on Dialog data
                
                # Filter out old relationships from Model
                self.model.relationships = [r for r in self.model.relationships if r.source_table.id != table.id]
                
                # Add new relationships from Dialog
                for rel_data in data['relationships']:
                    target_id = rel_data['target_id']
                    r_type = RelationshipType(rel_data['type'])
                    self.model.create_relationship(table.id, target_id, r_type)

                # 4. Critical View Refresh
                self._refresh_entire_canvas_view()

            except ValueError as e:
                self.view.show_error(str(e))

    def delete_table(self, table_id):
        from PySide6.QtWidgets import QMessageBox
        reply = QMessageBox.question(self.view, 'Delete Table', 
                                     "Are you sure you want to delete this table?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            if self.model.delete_table(table_id):
                # Full refresh handles removing the table AND its connected lines
                self._refresh_entire_canvas_view()
            else:
                self.view.show_error("Failed to delete table.")

    # --- Helpers ---

    def _apply_attributes(self, table, attributes_data):
        """Helper to parse dict data into Attribute objects"""
        for attr_data in attributes_data:
            dtype = getattr(DataType, attr_data['type'])
            attr = Attribute(
                name=attr_data['name'],
                data_type=dtype,
                is_primary_key=attr_data['pk'],
                is_nullable=attr_data['nullable'],
                default_value=attr_data['default']
            )
            table.add_attribute(attr)

    def _refresh_entire_canvas_view(self):
        """
        Forces the Canvas to re-read everything from the Model.
        This guarantees that:
        1. New tables appear.
        2. Deleted tables disappear.
        3. New/Deleted relationships are drawn correctly.
        4. FK columns added to other tables are shown.
        """
        if not hasattr(self.view, 'canvas'): return
        
        canvas = self.view.canvas
        
        # 1. Clear everything (Clean slate)
        canvas.clear_all()
        
        # 2. Re-add Tables
        # Canvas.add_table_block handles the 'TableBlock' creation and Zoom application
        for t in self.model.get_all_tables():
            canvas.add_table_block(t)
            
        # 3. Re-add Connectors
        for rel in self.model.relationships:
            canvas.add_connector(rel)
            
        # 4. Force UI Repaint
        canvas.update()