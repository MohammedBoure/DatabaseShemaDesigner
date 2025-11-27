# tests/test_relationship_controller.py
import unittest
from unittest.mock import MagicMock
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.append(project_root)

from models.database_schema import DatabaseSchema
from controllers.relationship_controller import RelationshipController

class TestRelationshipController(unittest.TestCase):
    
    def setUp(self):
        self.model = DatabaseSchema()
        self.mock_view = MagicMock()
        self.mock_view.canvas = MagicMock()
        self.controller = RelationshipController(self.model, self.mock_view)
        
        # Create two tables for testing relationships
        self.t_source = self.model.create_table("Authors")
        self.t_target = self.model.create_table("Books")

    def test_create_relationship_one_to_many(self):
        """Test creating 1-N relationship triggers view updates"""
        # Action
        self.controller.create_relationship(self.t_source.id, self.t_target.id, "1-N")
        
        # Assert Model
        self.assertEqual(len(self.model.relationships), 1)
        
        # Assert View: Connector drawn
        self.mock_view.canvas.add_connector.assert_called_once()
        
        # Assert View: Target table refreshed (because FK column was added)
        self.mock_view.canvas.refresh_table_block.assert_called_with(self.t_target.id)

    def test_create_relationship_many_to_many(self):
        """Test creating N-N relationship adds junction table to view"""
        # Action
        self.controller.create_relationship(self.t_source.id, self.t_target.id, "N-N")
        
        # Assert Model: Junction table exists
        junction_name = "Authors_Books"
        self.assertIsNotNone(self.model.find_table_by_name(junction_name))
        
        # Assert View: Junction table added to canvas
        self.mock_view.canvas.add_table_block.assert_called()
        
        # Verify call args to ensure it was the junction table
        args, _ = self.mock_view.canvas.add_table_block.call_args
        added_table = args[0]
        self.assertEqual(added_table.name, junction_name)

    def test_delete_relationship(self):
        """Test deleting a relationship removes connector"""
        # Setup: Create rel manually
        from models.database_schema import RelationshipType
        rel = self.model.create_relationship(self.t_source.id, self.t_target.id, RelationshipType.ONE_TO_ONE)
        
        # Action
        self.controller.delete_relationship(rel.id)
        
        # Assert
        self.assertEqual(len(self.model.relationships), 0)
        self.mock_view.canvas.remove_connector.assert_called_with(rel.id)

if __name__ == "__main__":
    unittest.main()