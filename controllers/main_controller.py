# controllers/main_controller.py
import os
from PySide6.QtWidgets import QFileDialog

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
        self.table_ctrl = TableController(model, view)
        self.rel_ctrl = RelationshipController(model, view)
        self.sql_ctrl = SQLController(model, view)

        # 2. Connect Signals (The Wiring)
        self.connect_signals()

    def connect_signals(self):
        """Connects UI events to the specific sub-controllers"""
        
        # -------------------------------------------------------
        # A. File Operations (Menu Bar)
        # -------------------------------------------------------
        if hasattr(self.view, 'actionSave'):
            self.view.actionSave.triggered.connect(self.save_project)
        
        if hasattr(self.view, 'actionOpen'):
            self.view.actionOpen.triggered.connect(self.load_project)

        if hasattr(self.view, 'actionImportDB'):
            self.view.actionImportDB.triggered.connect(self.import_database)
            
        if hasattr(self.view, 'actionExportSQL'):
            self.view.actionExportSQL.triggered.connect(self.export_sql)
            
        if hasattr(self.view, 'actionRefresh'):
            self.view.actionRefresh.triggered.connect(self.refresh_full_view)
            
        if hasattr(self.view, 'actionSaveToDB'):
            self.view.actionSaveToDB.triggered.connect(self.save_changes_to_db)
            
        if hasattr(self.view, 'actionSaveProject'):
            self.view.actionSaveProject.triggered.connect(self.save_project)
            
        if hasattr(self.view, 'actionOpenProject'):
            self.view.actionOpenProject.triggered.connect(self.load_project)
            
        if hasattr(self.view, 'actionSaveAsDB'):
            self.view.actionSaveAsDB.triggered.connect(self.save_as_new_db)

        # -------------------------------------------------------
        # B. Table Operations
        # -------------------------------------------------------
        # Toolbar: Add Table
        if hasattr(self.view, 'btn_add_table'): 
            self.view.btn_add_table.triggered.connect(self.table_ctrl.add_new_table)
        
        # Canvas Signals (Forwarded from TableBlock)
        if hasattr(self.view, 'canvas'):
            # Edit Table (Right Click -> Edit)
            self.view.canvas.edit_table_requested.connect(self.table_ctrl.edit_table)
            # Delete Table (Right Click -> Delete)
            self.view.canvas.delete_table_requested.connect(self.table_ctrl.delete_table)
            # View Data (Right Click -> View Data) -> Goes to SQL Controller
            self.view.canvas.view_data_requested.connect(self.sql_ctrl.view_table_data)

        # -------------------------------------------------------
        # C. Relationship Operations
        # -------------------------------------------------------
        if hasattr(self.view, 'canvas'):
            # Created via Drag & Drop
            self.view.canvas.relationship_created.connect(self.rel_ctrl.create_relationship)
            # Deleted (if implemented in UI)
            if hasattr(self.view.canvas, 'relationship_deleted'):
                self.view.canvas.relationship_deleted.connect(self.rel_ctrl.delete_relationship)

        # -------------------------------------------------------
        # D. SQL & Query Operations (Toolbar Buttons)
        # -------------------------------------------------------
        # Toolbar: View SQL Code
        if hasattr(self.view, 'btn_view_sql'):
            self.view.btn_view_sql.triggered.connect(self.sql_ctrl.show_sql_dialog)

        # Toolbar: Run Query
        if hasattr(self.view, 'btn_run_query'):
            self.view.btn_run_query.triggered.connect(self.sql_ctrl.show_query_dialog)


    # =====================================================
    # Global Operations (File I/O)
    # =====================================================
    
    def save_changes_to_db(self):
        """Saves changes back to the source SQLite file"""
        if not self.model.source_db_path:
            self.save_as_new_db() # Redirect to Save As if no source
            return

        if self.model.save_to_sqlite():
            self.view.show_status(f"Saved to DB: {self.model.source_db_path}", success=True)
        else:
            self.view.show_error("Failed to save to database.")

    def save_as_new_db(self):
        """Save current memory DB to a new SQLite file"""
        file_path, _ = QFileDialog.getSaveFileName(
            self.view, "Save As New Database", "", "SQLite Files (*.db *.sqlite)"
        )
        if file_path:
            if self.model.save_to_sqlite(file_path):
                self.model.source_db_path = file_path # Update current source
                self.view.show_status(f"Database saved to: {file_path}", success=True)
            else:
                self.view.show_error("Failed to save new database.")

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
            if hasattr(self.view.canvas, 'clear_all'):
                self.view.canvas.clear_all()
            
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
            if hasattr(self.view.canvas, 'clear_all'):
                self.view.canvas.clear_all()

            if self.model.import_from_existing_db(file_path):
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

        # 1. Clear Canvas
        self.view.canvas.clear_all()

        # 2. Draw Tables
        tables = self.model.get_all_tables()
        for table in tables:
            self.view.canvas.add_table_block(table)

        # 3. Draw Relationships (CRITICAL FIX)
        # Explicitly tell canvas about connectors so it paints the lines
        if hasattr(self.view.canvas, 'add_connector'):
            for rel in self.model.relationships:
                self.view.canvas.add_connector(rel)
        
        # 4. Force UI Update
        self.view.canvas.update()
        
        # NOTE: We do NOT call sql_ctrl.refresh_sql() because SQLController 
        # now uses on-demand dialogs, not a persistent side panel.
        
    def save_changes_to_db(self):
        """Saves changes back to the source SQLite file"""
        # 1. Check if we have a source file
        if not self.model.source_db_path:
            # If not, treat as "Save As"
            file_path, _ = QFileDialog.getSaveFileName(
                self.view, "Save As SQLite DB", "", "SQLite Files (*.db *.sqlite)"
            )
            if not file_path:
                return
            self.model.source_db_path = file_path

        # 2. Perform Save
        if self.model.save_to_sqlite():
            self.view.show_status(f"Saved to DB: {self.model.source_db_path}", success=True)
        else:
            self.view.show_error("Failed to save to database.")

    def run(self):
        """Starts the application window"""
        self.view.show()
        