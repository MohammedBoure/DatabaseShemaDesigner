# controllers/main_controller.py
import os
from PySide6.QtWidgets import QFileDialog, QMessageBox

from models.database_schema import DatabaseSchema
from .table_controller import TableController
from .relationship_controller import RelationshipController
from .sql_controller import SQLController

class MainController:
    """
    The Main Orchestrator.
    It initializes the sub-controllers, manages global app state (like File I/O),
    and links the View signals to the appropriate logic.
    """
    def __init__(self, model: DatabaseSchema, view):
        self.model = model
        self.view = view

        # 1. Initialize Sub-Controllers
        # We pass the same model and view instances so they share state
        self.table_ctrl = TableController(model, view)
        self.rel_ctrl = RelationshipController(model, view)
        self.sql_ctrl = SQLController(model, view)

        # 2. Connect Signals (The Wiring)
        self.connect_signals()

    def connect_signals(self):
        """Connects UI events to the specific sub-controllers"""
        
        # -------------------------------------------------------
        # A. Menu Bar Actions (File Operations)
        # -------------------------------------------------------
        # Assuming View has a menu bar with these actions:
        if hasattr(self.view, 'ui'):
            # File -> Save
            if hasattr(self.view.ui, 'actionSave'):
                self.view.ui.actionSave.triggered.connect(self.save_project)
            
            # File -> Open
            if hasattr(self.view.ui, 'actionOpen'):
                self.view.ui.actionOpen.triggered.connect(self.load_project)

            # File -> Import Legacy DB (Reverse Engineering)
            if hasattr(self.view.ui, 'actionImportDB'):
                self.view.ui.actionImportDB.triggered.connect(self.import_database)
                
            # File -> Export SQL
            if hasattr(self.view.ui, 'actionExportSQL'):
                self.view.ui.actionExportSQL.triggered.connect(self.export_sql)

        # -------------------------------------------------------
        # B. Table Operations (Delegated to TableController)
        # -------------------------------------------------------
        # Button: "Add Table"
        if hasattr(self.view, 'btn_add_table'): 
            self.view.btn_add_table.clicked.connect(self.table_ctrl.add_new_table)
        
        # -------------------------------------------------------
        # C. Relationship Operations (Delegated to RelationshipController)
        # -------------------------------------------------------
        # Canvas Signal: When user draws a line between two tables
        # We assume the Canvas widget emits a signal 'relationship_created'
        if hasattr(self.view, 'canvas'):
            self.view.canvas.relationship_created.connect(self.rel_ctrl.create_relationship)
            self.view.canvas.relationship_deleted.connect(self.rel_ctrl.delete_relationship)

        # -------------------------------------------------------
        # D. SQL & Query Operations (Delegated to SQLController)
        # -------------------------------------------------------
        # Button: "Run Query"
        if hasattr(self.view, 'query_panel'):
            self.view.query_panel.run_button.clicked.connect(self.sql_ctrl.execute_query_from_ui)

        # Event: Whenever the model changes (Table added/Link created), refresh SQL Code
        # This requires a custom signal in the Controller or manual calls.
        # For simplicity, we can hook into specific actions or a 'model_changed' signal if implemented.
        # For now, let's assume a "Refresh SQL" button exists or we call it manually after actions.
        if hasattr(self.view, 'btn_refresh_sql'):
            self.view.btn_refresh_sql.clicked.connect(self.sql_ctrl.refresh_sql)

    # =====================================================
    # Global Operations (File I/O)
    # =====================================================

    def save_project(self):
        """Opens file dialog and saves the project to JSON"""
        file_path, _ = QFileDialog.getSaveFileName(
            self.view, "Save Project", "", "JSON Files (*.json)"
        )
        if file_path:
            if self.model.save_to_file(file_path):
                self.view.show_status("Project saved successfully.", success=True)
            else:
                self.view.show_error("Failed to save project.")

    def load_project(self):
        """Opens file dialog and loads a project from JSON"""
        file_path, _ = QFileDialog.getOpenFileName(
            self.view, "Open Project", "", "JSON Files (*.json)"
        )
        if file_path:
            # 1. Clear View
            if hasattr(self.view, 'canvas'):
                self.view.canvas.clear_all() # Must implement this in View
            
            # 2. Load Model
            if self.model.load_from_file(file_path):
                # 3. Re-draw everything
                self.refresh_full_view()
                self.view.show_status("Project loaded successfully.", success=True)
            else:
                self.view.show_error("Failed to load project.")

    def import_database(self):
        """Imports an existing SQLite DB (Reverse Engineering)"""
        file_path, _ = QFileDialog.getOpenFileName(
            self.view, "Import SQLite DB", "", "SQLite Files (*.db *.sqlite)"
        )
        if file_path:
            # 1. Clear View
            if hasattr(self.view, 'canvas'):
                self.view.canvas.clear_all()

            # 2. Import into Model
            if self.model.import_from_existing_db(file_path):
                # 3. Re-draw
                self.refresh_full_view()
                self.view.show_status("Database imported successfully.", success=True)
            else:
                self.view.show_error("Failed to import database.")

    def export_sql(self):
        """Exports the generated SQL to a .sql file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self.view, "Export SQL", "", "SQL Files (*.sql)"
        )
        if file_path:
            if self.model.export_sql_file(file_path):
                self.view.show_status("SQL exported successfully.", success=True)
            else:
                self.view.show_error("Failed to export SQL.")

    # =====================================================
    # Helpers
    # =====================================================

    def refresh_full_view(self):
        """
        Re-draws all tables and relationships on the canvas based on the current model.
        Called after Load or Import.
        """
        if not hasattr(self.view, 'canvas'):
            return

        # 1. Draw Tables
        tables = self.model.get_all_tables()
        for table in tables:
            self.view.canvas.add_table_block(table)

        # 2. Draw Relationships
        # (Assuming create_relationship logic handles the visual lines, 
        # or we manually call draw_connector here)
        for rel in self.model.relationships:
            self.view.canvas.add_connector(rel)
        
        # 3. Refresh SQL Panel
        self.sql_ctrl.refresh_sql()

    def run(self):
        """Starts the application window"""
        self.view.show()