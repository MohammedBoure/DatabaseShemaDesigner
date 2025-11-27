# views/sql_terminal.py
from PySide6.QtWidgets import QDialog, QVBoxLayout, QPlainTextEdit
from PySide6.QtGui import QFont, QColor, QTextCursor, QPalette
from PySide6.QtCore import Qt, Signal

class TerminalWidget(QPlainTextEdit):
    """
    A custom widget acting like a real command line interface.
    """
    command_entered = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.prompt = "SQL> "
        self.history_read_only_index = 0
        
        # 1. Terminal Styling (Hacker Style)
        font = QFont("Consolas", 11)
        font.setStyleHint(QFont.Monospace)
        self.setFont(font)
        
        p = self.palette()
        p.setColor(QPalette.Base, QColor("#0c0c0c")) # Almost Black
        p.setColor(QPalette.Text, QColor("#cccccc")) # Light Gray
        self.setPalette(p)
        
        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #0c0c0c;
                color: #cccccc;
                border: none;
                selection-background-color: #cccccc;
                selection-color: #0c0c0c;
            }
        """)
        
        self.insert_prompt()

    def insert_prompt(self):
        self.moveCursor(QTextCursor.End)
        self.insertPlainText(self.prompt)
        self.history_read_only_index = self.textCursor().position()

    def append_output(self, text):
        """Writes result text to terminal"""
        self.moveCursor(QTextCursor.End)
        # Ensure we are on a new line
        if not self.toPlainText().endswith('\n'):
            self.insertPlainText('\n')
        self.insertPlainText(text + "\n")
        self.insert_prompt()

    def keyPressEvent(self, event):
        # Prevent backspacing over the prompt
        if event.key() == Qt.Key_Backspace:
            if self.textCursor().position() <= self.history_read_only_index:
                return # Do nothing

        # Prevent moving cursor/editing history area
        if self.textCursor().position() < self.history_read_only_index:
            self.moveCursor(QTextCursor.End)

        # Handle Enter Execution
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # Get the command
            full_text = self.toPlainText()
            command = full_text[self.history_read_only_index:].strip()
            
            # Move to next line visual
            super().keyPressEvent(event) 
            
            if command:
                if command.lower() in ['cls', 'clear']:
                    self.clear()
                    self.insert_prompt()
                elif command.lower() in ['exit', 'quit']:
                    self.parent().close()
                else:
                    self.command_entered.emit(command)
            else:
                self.insert_prompt()
            return

        super().keyPressEvent(event)


class SQLTerminalDialog(QDialog):
    """
    The container dialog for the terminal widget.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SQL Console")
        self.resize(800, 500)
        self.setStyleSheet("background-color: #0c0c0c;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.terminal = TerminalWidget()
        layout.addWidget(self.terminal)

    def write(self, text):
        self.terminal.append_output(text)