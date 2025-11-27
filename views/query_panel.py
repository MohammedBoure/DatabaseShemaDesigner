# views/query_panel.py

from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QPushButton

class QueryPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        
        # Area to type SQL queries
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("SELECT * FROM ...")
        layout.addWidget(self.editor)
        
        # Button to execute
        self.run_button = QPushButton("Run Query")
        layout.addWidget(self.run_button)