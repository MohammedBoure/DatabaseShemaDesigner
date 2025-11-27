# controllers/relationship_controller.py
from models.database_schema import DatabaseSchema, RelationshipType

class RelationshipController:
    """
    Manages the creation and deletion of relationships between tables.
    Ensures the View is updated immediately (New lines + New FK columns).
    """
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def create_relationship(self, source_id: str, target_id: str, rel_type_str: str):
        """
        Creates a link between two tables.
        Called when dragging a line on the canvas.
        """
        try:
            # 1. Convert string type (from UI) to Enum
            if isinstance(rel_type_str, str):
                try:
                    r_type = RelationshipType(rel_type_str)
                except ValueError:
                    # Fallback or mapping if string doesn't match exactly
                    if rel_type_str == "1-N": r_type = RelationshipType.ONE_TO_MANY
                    elif rel_type_str == "1-1": r_type = RelationshipType.ONE_TO_ONE
                    elif rel_type_str == "N-N": r_type = RelationshipType.MANY_TO_MANY
                    else: return 
            else:
                r_type = rel_type_str

            # 2. Update Model
            # This creates the Relationship object AND adds the Foreign Key column to the target table
            new_rel = self.model.create_relationship(source_id, target_id, r_type)

            # 3. Update View (CRITICAL PART)
            if hasattr(self.view, 'canvas'):
                
                # A. Add the visual line to the canvas
                self.view.canvas.add_connector(new_rel)
                
                # B. Refresh the Target Table Block
                # Why? Because 'create_relationship' automatically added a Foreign Key column 
                # to the target table. We must redraw the block to show this new column.
                self.view.canvas.refresh_table_block(target_id)
                
                # C. Handle N-N Junction Table
                # If it was Many-to-Many, a new table was created in the middle. We must draw it.
                if r_type == RelationshipType.MANY_TO_MANY and new_rel.junction_table:
                    # Set position between source and target
                    s_table = self.model.get_table(source_id)
                    t_table = self.model.get_table(target_id)
                    if s_table and t_table:
                        new_rel.junction_table.position_x = (s_table.position_x + t_table.position_x) / 2
                        new_rel.junction_table.position_y = (s_table.position_y + t_table.position_y) / 2 + 50
                    
                    self.view.canvas.add_table_block(new_rel.junction_table)

                # D. Force Canvas Repaint
                self.view.canvas.update()
                
                print(f"[Info] Relationship created: {source_id} -> {target_id}")

        except ValueError as e:
            if hasattr(self.view, 'show_error'):
                self.view.show_error(str(e))
            else:
                print(f"[Error] {e}")
        except Exception as e:
            print(f"[Error] Create relationship failed: {e}")

    def delete_relationship(self, rel_id: str):
        """
        Removes a relationship.
        """
        # Get the relationship before deleting to know which tables to refresh (if needed)
        # For now, simple deletion is enough.
        if self.model.delete_relationship(rel_id):
            if hasattr(self.view, 'canvas'):
                self.view.canvas.remove_connector(rel_id)
                self.view.canvas.update()
                print(f"[Info] Relationship {rel_id} deleted.")
        else:
            print(f"[Error] Could not delete relationship {rel_id}")