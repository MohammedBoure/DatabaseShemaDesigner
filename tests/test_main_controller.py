# tests/test_main_controller.py
import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Adjust path to find modules
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.append(project_root)

from models.database_schema import DatabaseSchema
from controllers.main_controller import MainController

class TestMainController(unittest.TestCase):
    
    def setUp(self):
        """Set up the test environment"""
        # 1. Mock the Model
        self.mock_model = MagicMock(spec=DatabaseSchema)
        
        # 2. Mock the View
        self.mock_view = MagicMock()
        # Mock sub-components of the view needed for connection logic
        self.mock_view.ui = MagicMock()
        self.mock_view.canvas = MagicMock()
        self.mock_view.query_panel = MagicMock()
        
        # 3. Initialize Controller
        # Note: We need to mock the sub-controllers to isolate MainController logic
        with patch('controllers.main_controller.TableController') as MockTableCtrl, \
             patch('controllers.main_controller.RelationshipController') as MockRelCtrl, \
             patch('controllers.main_controller.SQLController') as MockSQLCtrl:
            
            self.controller = MainController(self.mock_model, self.mock_view)
            
            # Capture the mock instances
            self.mock_table_ctrl = MockTableCtrl.return_value
            self.mock_rel_ctrl = MockRelCtrl.return_value
            self.mock_sql_ctrl = MockSQLCtrl.return_value

    def test_initialization_and_wiring(self):
        """Test that sub-controllers are initialized and signals connected"""
        # Check sub-controllers existence
        self.assertIsNotNone(self.controller.table_ctrl)
        self.assertIsNotNone(self.controller.rel_ctrl)
        self.assertIsNotNone(self.controller.sql_ctrl)
        
        # Check Wiring (Example: Save Action)
        # Verify that actionSave.triggered.connect was called
        self.mock_view.ui.actionSave.triggered.connect.assert_called()

    @patch('controllers.main_controller.QFileDialog.getSaveFileName')
    def test_save_project_success(self, mock_save_dialog):
        """Test saving project flow"""
        # Setup: Simulate user selecting a file path
        mock_save_dialog.return_value = ("/path/to/save.json", "JSON Files (*.json)")
        self.mock_model.save_to_file.return_value = True # Simulate success
        
        # Action
        self.controller.save_project()
        
        # Assert
        self.mock_model.save_to_file.assert_called_with("/path/to/save.json")
        self.mock_view.show_status.assert_called_with("Project saved successfully.", success=True)

    @patch('controllers.main_controller.QFileDialog.getOpenFileName')
    def test_load_project_success(self, mock_open_dialog):
        """Test loading project flow"""
        # Setup: Simulate user selecting a file
        mock_open_dialog.return_value = ("/path/to/project.json", "JSON Files (*.json)")
        self.mock_model.load_from_file.return_value = True
        
        # Mock get_all_tables to return empty list for refresh_full_view
        self.mock_model.get_all_tables.return_value = []
        self.mock_model.relationships = []
        
        # Action
        self.controller.load_project()
        
        # Assert
        self.mock_view.canvas.clear_all.assert_called_once()
        self.mock_model.load_from_file.assert_called_with("/path/to/project.json")
        self.mock_view.show_status.assert_called_with("Project loaded successfully.", success=True)
        # Check if refresh triggered SQL update
        self.controller.sql_ctrl.refresh_sql.assert_called()

    @patch('controllers.main_controller.QFileDialog.getOpenFileName')
    def test_import_database_success(self, mock_open_dialog):
        """Test importing legacy database flow"""
        # Setup
        mock_open_dialog.return_value = ("/path/to/legacy.db", "SQLite Files")
        self.mock_model.import_from_existing_db.return_value = True
        self.mock_model.get_all_tables.return_value = []
        self.mock_model.relationships = []

        # Action
        self.controller.import_database()
        
        # Assert
        self.mock_model.import_from_existing_db.assert_called_with("/path/to/legacy.db")
        self.mock_view.show_status.assert_called()

if __name__ == "__main__":
    unittest.main()