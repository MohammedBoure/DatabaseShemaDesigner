# controllers/main_controller.py

from .table_controller import TableController
from .relationship_controller import RelationshipController
from .sql_controller import SQLController

class MainController:
    """
    The Main Orchestrator.
    It initializes the sub-controllers and links the View signals to them.
    """
    def __init__(self, model, view):
        self.model = model
        self.view = view

        # 1. Initialize Sub-Controllers
        # We pass the same model and view instances to them so they share the state
        self.table_ctrl = TableController(model, view)
        self.rel_ctrl = RelationshipController(model, view)
        self.sql_ctrl = SQLController(model, view)

        # 2. Connect Signals (The Wiring)
        self.connect_signals()

    def connect_signals(self):
        """Connects UI events to the specific sub-controllers"""
        
        # --- Table Events ---
        # Example: When 'Add Table' button is clicked in View -> call TableController
        # self.view.ui.btnAddTable.clicked.connect(self.table_ctrl.add_new_table)
        pass

        # --- Relationship Events ---
        # self.view.canvas.relationship_created.connect(self.rel_ctrl.handle_new_connection)
        pass

        # --- SQL Events ---
        # self.view.ui.btnGenerateSQL.clicked.connect(self.sql_ctrl.refresh_sql)
        pass

    # You can keep high-level methods here if needed, or fully delegate them
    def run(self):
        """Starts the application window"""
        self.view.show()