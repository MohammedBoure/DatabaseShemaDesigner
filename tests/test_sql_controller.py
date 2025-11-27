# tests/test_sql_controller.py
import unittest
from unittest.mock import MagicMock
import sys
import os

# Ensure we can import from 'models' and 'controllers'
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.append(project_root)

from models.database_schema import DatabaseSchema, Attribute, DataType
from controllers.sql_controller import SQLController

class TestSQLController(unittest.TestCase):
    
    def setUp(self):
        """Set up the test environment before each test"""
        # 1. Create a real Model
        self.model = DatabaseSchema()
        
        # 2. Create a Mock View (Simulating the GUI)
        self.mock_view = MagicMock()
        
        # Mock the sub-components of the view (SQLPanel and QueryPanel)
        self.mock_view.sql_panel = MagicMock()
        self.mock_view.query_panel = MagicMock()
        
        # 3. Create the Controller
        self.controller = SQLController(self.model, self.mock_view)

    def test_refresh_sql_updates_view(self):
        """Test if refresh_sql gets script from model and sends it to view"""
        # Setup: Add a table to the model so SQL isn't empty
        t = self.model.create_table("TestUsers")
        t.add_attribute(Attribute("id", DataType.INTEGER, is_primary_key=True))
        
        # Action
        self.controller.refresh_sql()
        
        # Assert: Check if view.sql_panel.set_text() was called
        self.mock_view.sql_panel.set_text.assert_called_once()
        
        # Check if the argument contained "CREATE TABLE"
        args, _ = self.mock_view.sql_panel.set_text.call_args
        self.assertIn("CREATE TABLE IF NOT EXISTS TestUsers", args[0])

    def test_execute_query_success(self):
        """Test executing a valid query"""
        # Setup: Mock the user typing a query
        self.mock_view.query_panel.get_query_text.return_value = "SELECT 1 as val"
        
        # Action
        self.controller.execute_query_from_ui()
        
        # Assert
        # 1. Schema sync should be called
        # (We can't easily mock the internal model call without mocking the model itself, 
        # but we can check if results were sent to view)
        
        # 2. Check if show_results was called with correct data
        self.mock_view.query_panel.show_results.assert_called_once()
        args, _ = self.mock_view.query_panel.show_results.call_args
        result_data = args[0]
        self.assertEqual(result_data[0]['val'], 1) # Confirm we got [{'val': 1}]

    def test_execute_query_empty_input(self):
        """Test that empty input triggers an error message"""
        # Setup: Empty text
        self.mock_view.query_panel.get_query_text.return_value = "   "
        
        # Action
        self.controller.execute_query_from_ui()
        
        # Assert: Error shown, Execute NOT called
        self.mock_view.query_panel.show_error.assert_called_with("Please enter a SQL query.")
        self.mock_view.query_panel.show_results.assert_not_called()

    def test_execute_query_sql_error(self):
        """Test that invalid SQL triggers an error message in UI"""
        # Setup: Invalid SQL
        self.mock_view.query_panel.get_query_text.return_value = "SELECT * FROM NonExistentTable"
        
        # Action
        self.controller.execute_query_from_ui()
        
        # Assert: show_error called
        self.mock_view.query_panel.show_error.assert_called_once()
        args, _ = self.mock_view.query_panel.show_error.call_args
        self.assertIn("no such table", args[0])

if __name__ == "__main__":
    unittest.main()