# controllers/relationship_controller.py
from models.database_schema import DatabaseSchema, RelationshipType

class RelationshipController:
    """
    Manages the creation and deletion of relationships between tables.
    """
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def create_relationship(self, source_id: str, target_id: str, rel_type_str: str):
        """
        Creates a link between two tables.
        rel_type_str: Expected to be string "1-1", "1-N", or "N-N" from the UI.
        """
        try:
            # Convert string from UI to Enum
            try:
                r_type = RelationshipType(rel_type_str)
            except ValueError:
                print(f"[Error] Invalid relationship type: {rel_type_str}")
                return

            # 1. Update Model
            # This step might auto-generate Foreign Key columns!
            new_rel = self.model.create_relationship(source_id, target_id, r_type)

            # 2. Update View (Draw the connector line)
            if hasattr(self.view, 'canvas'):
                self.view.canvas.add_connector(new_rel)
                
                # CRITICAL STEP: Refresh the visual blocks
                # Since the model might have added a Foreign Key column to the target table (in 1-N)
                # or created a junction table (in N-N), we need to refresh the UI.
                
                # Refresh Target Table (to show new FK column)
                self.view.canvas.refresh_table_block(target_id)
                
                # In N-N, a new junction table is created. The view needs to know about it.
                # (Advanced implementation would handle drawing the junction table here)
                if r_type == RelationshipType.MANY_TO_MANY and new_rel.junction_table:
                    self.view.canvas.add_table_block(new_rel.junction_table)

        except ValueError as e:
            self.view.show_error(str(e))
        except Exception as e:
            print(f"[Error] Create relationship failed: {e}")

    def delete_relationship(self, rel_id: str):
        """
        Removes a relationship.
        """
        if self.model.delete_relationship(rel_id):
            if hasattr(self.view, 'canvas'):
                self.view.canvas.remove_connector(rel_id)
        else:
            print(f"[Error] Could not delete relationship {rel_id}")