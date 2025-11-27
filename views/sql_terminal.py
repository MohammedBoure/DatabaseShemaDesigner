# views/sql_terminal.py
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QPlainTextEdit, QApplication, QMessageBox, 
                               QWidget, QMenu, QHBoxLayout)
from PySide6.QtGui import QAction, QFont, QColor, QTextCursor, QPalette, QKeySequence 
from PySide6.QtCore import Qt, Signal, Slot

class TerminalWidget(QPlainTextEdit):
    """
    A custom widget acting like a real command line interface,
    supporting multi-line input and immediate commands.
    """
    command_entered = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.base_prompt = "SQL> "
        self.continuation_prompt = "  -> "
        self.block_start_index = 0 

        # --- Enable Copy (Ctrl+C and Right Click) ---
        self.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard | Qt.TextEditorInteraction)
        
        # Terminal Styling
        font = QFont("Consolas", 11)
        font.setStyleHint(QFont.Monospace)
        self.setFont(font)
        
        p = self.palette()
        p.setColor(QPalette.Base, QColor("#0c0c0c")) 
        p.setColor(QPalette.Text, QColor("#cccccc")) 
        self.setPalette(p)
        
        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #0c0c0c;
                color: #cccccc;
                border: none;
            }
        """)
        
        # --- Context Menu Actions ---
        # FIX: QAction is now defined
        self.action_copy = QAction("Copy", self, shortcut=QKeySequence.Copy, triggered=self.copy)
        self.action_paste = QAction("Paste", self, shortcut=QKeySequence.Paste, triggered=self.paste)
        
        self.insert_prompt()

    def insert_prompt(self):
        """Inserts the main prompt and updates the block starting index."""
        self.moveCursor(QTextCursor.End)
        self.insertPlainText(self.base_prompt)
        self.block_start_index = self.textCursor().position()

    def append_output(self, text):
        """Writes result text to terminal and inserts a new prompt."""
        self.moveCursor(QTextCursor.End)
        if not self.toPlainText().endswith('\n'):
            self.insertPlainText('\n')
        self.insertPlainText(text + "\n")
        self.insert_prompt()

    # --- Override Context Menu for Copy/Paste ---
    def contextMenuEvent(self, event):
        menu = QMenu(self)
        
        # Copy action
        if self.textCursor().hasSelection():
            menu.addAction(self.action_copy)
        
        # Paste action
        menu.addAction(self.action_paste)

        menu.exec(event.globalPos())

    def paste(self):
        """Only pastes at the end of the text block."""
        if self.textCursor().position() < self.block_start_index:
            self.moveCursor(QTextCursor.End)
        super().paste()

    # --- Key Events and Command Processing ---
    def keyPressEvent(self, event):
        # 1. Prevent cursor movement/editing in the history area
        cursor_pos = self.textCursor().position()
        if cursor_pos < self.block_start_index:
            self.moveCursor(QTextCursor.End)

        # 2. Prevent backspacing over the current prompt start
        if event.key() == Qt.Key_Backspace and cursor_pos <= self.block_start_index:
            return 

        # 3. Handle Enter Execution
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            full_text = self.toPlainText()
            command_block = full_text[self.block_start_index:]
            
            # Priority Check: Clear/Cls (no semicolon needed)
            command_check = command_block.lower().strip()
            if command_check in ['clear', 'cls']:
                self.clear()
                self.insert_prompt()
                return 

            # Multi-line Check
            is_complete = command_block.rstrip().endswith(';')
            
            super().keyPressEvent(event) # Move cursor down visually

            if is_complete:
                self.command_entered.emit(command_block.strip())
            else:
                # Continue prompt
                self.moveCursor(QTextCursor.End, QTextCursor.MoveAnchor)
                self.insertPlainText(self.continuation_prompt)
                self.block_start_index = self.textCursor().position()
            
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