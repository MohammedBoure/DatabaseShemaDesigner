# controllers/relationship_controller.py

class RelationshipController:
    def __init__(self, model, view):
        self.model = model
        self.view = view

    def create_relationship(self, source_id, target_id, rel_type):
        # 1. Update Model (This will auto-create Foreign Keys)
        # self.model.create_relationship(source_id, target_id, rel_type)

        # 2. Update View (Draw the line)
        # self.view.canvas.draw_connector(source_id, target_id, rel_type)
        pass