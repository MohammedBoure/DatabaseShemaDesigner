# tests/test_table_controller.py
import unittest
from unittest.mock import MagicMock
import sys
import os

# Adjust path to find modules
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.append(project_root)

from models.database_schema import DatabaseSchema
from controllers.table_controller import TableController

class TestTableController(unittest.TestCase):
    
    def setUp(self):
        self.model = DatabaseSchema()
        self.mock_view = MagicMock()
        self.mock_view.canvas = MagicMock() # Mock the canvas widget
        self.controller = TableController(self.model, self.mock_view)

    def test_add_new_table_success(self):
        """Test adding a table when user inputs a valid name"""
        # Simulate user entering "Users" in dialog
        self.mock_view.show_add_table_dialog.return_value = "Users"
        
        # Action
        self.controller.add_new_table()
        
        # Assert Model
        self.assertIsNotNone(self.model.find_table_by_name("Users"))
        
        # Assert View Update
        # Verify that add_table_block was called on the canvas
        self.mock_view.canvas.add_table_block.assert_called_once()

    def test_add_new_table_cancel(self):
        """Test that nothing happens if user cancels dialog"""
        # Simulate cancel (None or empty string)
        self.mock_view.show_add_table_dialog.return_value = None
        
        # Action
        self.controller.add_new_table()
        
        # Assert
        self.assertEqual(len(self.model.get_all_tables()), 0)
        self.mock_view.canvas.add_table_block.assert_not_called()

    def test_delete_table(self):
        """Test deleting an existing table"""
        # Setup
        t = self.model.create_table("OldTable")
        t_id = t.id
        
        # Action
        self.controller.delete_table(t_id)
        
        # Assert
        self.assertIsNone(self.model.get_table(t_id))
        self.mock_view.canvas.remove_table_block.assert_called_with(t_id)

    def test_rename_table(self):
        """Test renaming a table"""
        # Setup
        t = self.model.create_table("OldName")
        
        # Action
        self.controller.rename_table(t.id, "NewName")
        
        # Assert
        self.assertEqual(t.name, "NewName")
        self.mock_view.canvas.update_table_name.assert_called_with(t.id, "NewName")

if __name__ == "__main__":
    unittest.main()