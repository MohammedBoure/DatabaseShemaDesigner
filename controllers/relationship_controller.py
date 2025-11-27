# controllers/relationship_controller.py
from models.database_schema import DatabaseSchema, RelationshipType

class RelationshipController:
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

    def create_relationship(self, source_id: str, target_id: str, rel_type_str: str):
        try:
            # Convert String to Enum
            if isinstance(rel_type_str, str):
                try:
                    r_type = RelationshipType(rel_type_str)
                except ValueError:
                    # Maps common UI strings
                    if rel_type_str == "1-N": r_type = RelationshipType.ONE_TO_MANY
                    elif rel_type_str == "1-1": r_type = RelationshipType.ONE_TO_ONE
                    elif rel_type_str == "N-N": r_type = RelationshipType.MANY_TO_MANY
                    else: return 
            else:
                r_type = rel_type_str

            # 1. Update Model (Returns a list of created relationships)
            new_rels = self.model.create_relationship(source_id, target_id, r_type)

            # 2. Update View
            if hasattr(self.view, 'canvas'):
                
                # Case A: Many-to-Many (Needs heavy refresh)
                if r_type == RelationshipType.MANY_TO_MANY:
                    # Since N-N adds a new Table block AND multiple lines, 
                    # the safest way is to refresh everything.
                    # We can access the helper from MainController if passed, 
                    # but here we can implement a local refresh logic.
                    
                    self.view.canvas.clear_all()
                    for t in self.model.get_all_tables():
                        self.view.canvas.add_table_block(t)
                    for r in self.model.relationships:
                        self.view.canvas.add_connector(r)
                        
                # Case B: Standard 1-N / 1-1
                else:
                    # Just add the single line and refresh target block (FK added)
                    for rel in new_rels:
                        self.view.canvas.add_connector(rel)
                        self.view.canvas.refresh_table_block(rel.target_table.id)

                self.view.canvas.update()
                print(f"[Info] Relationship created: {rel_type_str}")

        except ValueError as e:
            if hasattr(self.view, 'show_error'):
                self.view.show_error(str(e))
            else:
                print(f"[Error] {e}")
        except Exception as e:
            print(f"[Error] Create relationship failed: {e}")
            import traceback
            traceback.print_exc()

    def delete_relationship(self, rel_id: str):
        if self.model.delete_relationship(rel_id):
            if hasattr(self.view, 'canvas'):
                self.view.canvas.remove_connector(rel_id)
                self.view.canvas.update()
        else:
            print(f"[Error] Could not delete relationship {rel_id}")