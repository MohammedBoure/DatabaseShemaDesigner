# controllers/table_controller.py
from models.database_schema import DatabaseSchema, Attribute, DataType, RelationshipType
from views.dialogs import TableDialog

class TableController:
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def add_new_table(self):
        existing_tables = self.model.get_all_tables()
        # No current relationships for new table
        dialog = TableDialog(self.view, available_tables=existing_tables)
        
        if dialog.exec():
            data = dialog.get_data()
            try:
                new_table = self.model.create_table(data['name'])
                self._apply_attributes(new_table, data['attributes'])

                # Create Relationships
                for rel_data in data['relationships']:
                    target_id = rel_data['target_id']
                    r_type = RelationshipType(rel_data['type'])
                    self.model.create_relationship(new_table.id, target_id, r_type)

                if hasattr(self.view, 'canvas'):
                    self.view.canvas.add_table_block(new_table)
                    # Refresh affected targets
                    for rel_data in data['relationships']:
                         self.view.canvas.refresh_table_block(rel_data['target_id'])
                    self.view.canvas.update()

            except ValueError as e:
                self.view.show_error(str(e))

    def edit_table(self, table_id):
        table = self.model.get_table(table_id)
        if not table: return

        # 1. Get other tables
        others = [t for t in self.model.get_all_tables() if t.id != table_id]
        
        # 2. Get relationships where THIS table is the SOURCE
        current_rels = []
        for rel in self.model.relationships:
            if rel.source_table.id == table.id:
                current_rels.append(rel)

        # 3. Open Dialog with relationships passed
        dialog = TableDialog(self.view, table=table, available_tables=others, current_relationships=current_rels)
        
        if dialog.exec():
            data = dialog.get_data()
            
            # Update Name
            if table.name != data['name']:
                try:
                    self.model.rename_table(table.id, data['name'])
                    self.view.canvas.update_table_name(table.id, data['name'])
                except ValueError as e:
                    self.view.show_error(str(e))
                    return

            # Update Attributes (Full Replace)
            table.attributes.clear()
            self._apply_attributes(table, data['attributes'])

            # Update Relationships:
            # For simplicity in this assignment, we:
            # 1. Delete old relationships where source is this table
            # 2. Create new ones from dialog data
            
            # Remove old ones from model list safely
            self.model.relationships = [r for r in self.model.relationships if r.source_table.id != table.id]
            
            # Add new ones
            for rel_data in data['relationships']:
                target_id = rel_data['target_id']
                r_type = RelationshipType(rel_data['type'])
                self.model.create_relationship(table.id, target_id, r_type)

            # Refresh View (Current + Targets)
            self.view.canvas.refresh_table_block(table.id)
            # We should ideally refresh all, but let's refresh targets just in case
            for rel_data in data['relationships']:
                 self.view.canvas.refresh_table_block(rel_data['target_id'])
            
            # Need to re-add connectors to canvas because IDs might have changed or new ones added
            # The easiest way is to clear connectors and re-add from model
            self.view.canvas.connectors.clear()
            for r in self.model.relationships:
                self.view.canvas.add_connector(r)
            
            self.view.canvas.update()

    def delete_table(self, table_id):
        from PySide6.QtWidgets import QMessageBox
        reply = QMessageBox.question(self.view, 'Delete Table', 
                                     "Are you sure you want to delete this table?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            if self.model.delete_table(table_id):
                self.view.canvas.remove_table_block(table_id)
                # Remove stale connectors visually
                self.view.canvas.connectors = [r for r in self.view.canvas.connectors 
                                               if r.source_table.id != table_id and r.target_table.id != table_id]
                self.view.canvas.update()
            else:
                self.view.show_error("Failed to delete table.")

    def _apply_attributes(self, table, attributes_data):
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