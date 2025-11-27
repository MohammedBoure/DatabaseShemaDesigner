# controllers/main_controller.py
class MainController:
    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.connect_signals()

    def connect_signals(self):
        # TODO: Connect all view events to model methods
        pass

    def create_new_table(self, name: str):
        pass

    def generate_sql(self):
        pass

    def execute_query(self, query: str):
        pass