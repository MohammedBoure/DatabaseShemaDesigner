# views/sql_panel.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLabel
from PySide6.QtGui import QFont, QColor, QPalette

class SQLPanel(QWidget):
    """
    Read-only panel to display the generated SQL code.
    Styled to look like a code editor.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title Label
        title = QLabel(" Generated SQL Script")
        title.setStyleSheet("background-color: #333; color: white; font-weight: bold; padding: 5px;")
        layout.addWidget(title)
        
        # Editor Area
        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        
        # Code Style Font
        font = QFont("Consolas", 10)
        font.setStyleHint(QFont.Monospace)
        self.text_area.setFont(font)
        
        # Styling (Dark Theme for Code)
        self.text_area.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: none;
            }
        """)
        
        layout.addWidget(self.text_area)

    def set_text(self, sql_code: str):
        """Updates the displayed SQL"""
        self.text_area.setText(sql_code)