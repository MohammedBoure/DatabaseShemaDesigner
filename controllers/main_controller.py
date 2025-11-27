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
        
        # 3. Initial Stats Update
        self.update_footer_stats()

    def connect_signals(self):
        """Connects UI events to the specific sub-controllers"""
        
        # -------------------------------------------------------
        # A. File Operations (Menu Bar & Toolbar)
        # -------------------------------------------------------
        if hasattr(self.view, 'actionSaveProject'):
            self.view.actionSaveProject.triggered.connect(self.save_project)
        
        if hasattr(self.view, 'actionOpenProject'):
            self.view.actionOpenProject.triggered.connect(self.load_project)

        if hasattr(self.view, 'actionImportDB'):
            self.view.actionImportDB.triggered.connect(self.import_database)
            
        if hasattr(self.view, 'actionExportSQL'):
            self.view.actionExportSQL.triggered.connect(self.export_sql)
            
        if hasattr(self.view, 'actionRefresh'):
            self.view.actionRefresh.triggered.connect(self.refresh_full_view)
            
        if hasattr(self.view, 'actionSaveToDB'):
            self.view.actionSaveToDB.triggered.connect(self.save_changes_to_db)
            
        if hasattr(self.view, 'actionSaveAsDB'):
            self.view.actionSaveAsDB.triggered.connect(self.save_as_new_db)

        # -------------------------------------------------------
        # B. Table Operations (Intercept to update stats)
        # -------------------------------------------------------
        # Toolbar: Add Table (Connect to wrapper to update stats)
        if hasattr(self.view, 'btn_add_table'): 
            self.view.btn_add_table.triggered.connect(self.handle_add_table)
        
        # Canvas Signals (Forwarded from TableBlock)
        if hasattr(self.view, 'canvas'):
            # Edit Table
            self.view.canvas.edit_table_requested.connect(self.table_ctrl.edit_table)
            # Delete Table (Connect to wrapper)
            self.view.canvas.delete_table_requested.connect(self.handle_delete_table)
            # View Data
            self.view.canvas.view_data_requested.connect(self.sql_ctrl.view_table_data)

        # -------------------------------------------------------
        # C. Relationship Operations
        # -------------------------------------------------------
        if hasattr(self.view, 'canvas'):
            # Created via Drag & Drop (Connect to wrapper)
            self.view.canvas.relationship_created.connect(self.handle_create_rel)
            
            # Deleted (if implemented in UI)
            if hasattr(self.view.canvas, 'relationship_deleted'):
                self.view.canvas.relationship_deleted.connect(self.rel_ctrl.delete_relationship)

        # -------------------------------------------------------
        # D. SQL & Query Operations (Toolbar & Footer)
        # -------------------------------------------------------
        # Toolbar: View SQL Code
        if hasattr(self.view, 'btn_view_sql'):
            self.view.btn_view_sql.triggered.connect(self.sql_ctrl.show_sql_dialog)

        # Toolbar: Run Query
        if hasattr(self.view, 'btn_run_query'):
            self.view.btn_run_query.triggered.connect(self.sql_ctrl.show_query_dialog)
            
        # Footer: SQL Terminal Button
        if hasattr(self.view, 'btn_toggle_sql'):
            self.view.btn_toggle_sql.clicked.connect(self.sql_ctrl.show_terminal)
            
        self.sql_ctrl.schema_changed.connect(self.refresh_full_view)
        self.sql_ctrl.schema_changed.connect(self.update_footer_stats)

    # =====================================================
    # State & Stats Management (Wrappers)
    # =====================================================
    
    def handle_add_table(self):
        self.table_ctrl.add_new_table()
        self.update_footer_stats()

    def handle_delete_table(self, table_id):
        self.table_ctrl.delete_table(table_id)
        self.update_footer_stats()

    def handle_create_rel(self, source, target, rtype):
        self.rel_ctrl.create_relationship(source, target, rtype)
        self.update_footer_stats()

    def update_footer_stats(self):
        """Calculates stats and sends to View"""
        t_count = len(self.model.tables)
        r_count = len(self.model.relationships)
        
        # Determine current active file path (JSON or SQLite)
        current_path = self.model.file_path if self.model.file_path else self.model.source_db_path
        
        if hasattr(self.view, 'update_stats_display'):
            self.view.update_stats_display(t_count, r_count, current_path)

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
            self.update_footer_stats()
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
                self.update_footer_stats()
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
                self.update_footer_stats()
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
                self.update_footer_stats()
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
                self.update_footer_stats()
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
        Called after Load, Import, or Terminal DDL execution.
        """
        if not hasattr(self.view, 'canvas'):
            return

        # 1. Clear Canvas (removes all old blocks and connectors)
        self.view.canvas.clear_all()

        # 2. Draw Tables
        tables = self.model.get_all_tables()
        for table in tables:
            # This call must properly initialize the TableBlock with the current zoom level
            self.view.canvas.add_table_block(table)

        # 3. Draw Relationships 
        # This draws the lines between the tables that now exist
        if hasattr(self.view.canvas, 'add_connector'):
            for rel in self.model.relationships:
                self.view.canvas.add_connector(rel)
        
        # 4. Force UI Update
        self.view.canvas.update()
        
        # Update statistics in the status bar
        self.update_footer_stats() # Assuming this is also called or should be called here
    def run(self):
        """Starts the application window"""
        self.view.show()