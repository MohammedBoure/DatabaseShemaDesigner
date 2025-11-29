# views/sql_tools.py
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QTextEdit, QPushButton, 
                               QTableWidget, QTableWidgetItem, QSplitter, QLabel, 
                               QMessageBox, QHeaderView, QWidget, QHBoxLayout, QApplication)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor, QIcon

class SQLViewerDialog(QDialog):
    """
    A large, dedicated window to view and copy the generated SQL script.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Generated SQL Script")
        self.resize(900, 700) 
        
        layout = QVBoxLayout(self)
        
        header = QLabel("Full Database Schema SQL")
        header.setStyleSheet("font-size: 16px; font-weight: bold; color: #333; margin-bottom: 10px;")
        layout.addWidget(header)

        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setFont(QFont("Consolas", 11))
        self.text_area.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #555;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.text_area)

        btn_layout = QHBoxLayout()
        self.btn_copy = QPushButton("📋 Copy to Clipboard")
        self.btn_copy.setMinimumHeight(40)
        self.btn_copy.clicked.connect(self.copy_to_clipboard)
        
        self.btn_close = QPushButton("Close")
        self.btn_close.setMinimumHeight(40)
        self.btn_close.clicked.connect(self.close)

        btn_layout.addWidget(self.btn_copy)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

    def set_sql(self, sql_code: str):
        self.text_area.setText(sql_code)

    def copy_to_clipboard(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.text_area.toPlainText())
        QMessageBox.information(self, "Copied", "SQL script copied to clipboard!")


class QueryExecutorDialog(QDialog):
    """
    A professional SQL Query Runner and Data Editor.
    Supports CRUD operations when in 'Edit Mode'.
    """
    save_requested = Signal()   # Triggered when user clicks Save Changes

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SQL Query Executor & Data Editor")
        self.resize(1100, 800)
        
        # State tracking for editing
        self.edit_mode = False
        self.current_table = None
        self.pk_column = None
        self.pk_col_index = -1
        
        # Track changes
        self.deleted_pks = []    # List of PK values to delete
        self.edited_rows = set() # Set of row indices that were edited
        self.new_rows = []       # List of row indices that are new

        layout = QVBoxLayout(self)
        
        splitter = QSplitter(Qt.Vertical)
        
        # --- Top: Input Area ---
        input_widget = QWidget()
        in_layout = QVBoxLayout(input_widget)
        in_layout.setContentsMargins(0,0,0,0)
        
        lbl_in = QLabel("Write SQL Query:")
        lbl_in.setStyleSheet("font-weight: bold;")
        in_layout.addWidget(lbl_in)
        
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("SELECT * FROM TableName WHERE ...")
        self.editor.setFont(QFont("Consolas", 12))
        self.editor.setStyleSheet("border: 1px solid #ccc; background: white;")
        self.editor.setMinimumHeight(100)
        in_layout.addWidget(self.editor)
        
        self.run_button = QPushButton("▶ Run Query")
        self.run_button.setMinimumHeight(40)
        self.run_button.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; border-radius: 4px;")
        self.run_button.setCursor(Qt.PointingHandCursor)
        in_layout.addWidget(self.run_button)
        
        splitter.addWidget(input_widget)
        
        # --- Middle: Edit Toolbar (Hidden by default) ---
        self.edit_toolbar = QWidget()
        edit_layout = QHBoxLayout(self.edit_toolbar)
        edit_layout.setContentsMargins(0, 5, 0, 5)
        
        self.lbl_table_info = QLabel("Editing Table: None")
        self.lbl_table_info.setStyleSheet("font-weight: bold; color: #d35400;")
        
        self.btn_add_row = QPushButton("➕ Add Row")
        self.btn_add_row.clicked.connect(self.add_empty_row)
        
        self.btn_delete_row = QPushButton("🗑️ Delete Selected Row")
        self.btn_delete_row.clicked.connect(self.mark_row_deleted)
        
        self.btn_save_changes = QPushButton("💾 Save Changes")
        self.btn_save_changes.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold;")
        self.btn_save_changes.clicked.connect(self.emit_save)
        
        edit_layout.addWidget(self.lbl_table_info)
        edit_layout.addStretch()
        edit_layout.addWidget(self.btn_add_row)
        edit_layout.addWidget(self.btn_delete_row)
        edit_layout.addWidget(self.btn_save_changes)
        
        self.edit_toolbar.setVisible(False) # Hidden initially
        layout.addWidget(self.edit_toolbar)
        
        # --- Bottom: Results Table ---
        results_widget = QWidget()
        res_layout = QVBoxLayout(results_widget)
        res_layout.setContentsMargins(0,0,0,0)
        
        lbl_res = QLabel("Results:")
        lbl_res.setStyleSheet("font-weight: bold; margin-top: 5px;")
        res_layout.addWidget(lbl_res)
        
        self.table_results = QTableWidget()
        self.table_results.setAlternatingRowColors(True)
        self.table_results.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table_results.horizontalHeader().setStretchLastSection(True)
        self.table_results.setStyleSheet("QTableWidget { gridline-color: #ddd; selection-background-color: #bdc3c7; selection-color: black; }")
        
        # Connect change signal
        self.table_results.itemChanged.connect(self.on_item_changed)
        
        res_layout.addWidget(self.table_results)
        splitter.addWidget(results_widget)
        layout.addWidget(splitter)
        splitter.setSizes([150, 600])

    def enable_edit_mode(self, table_name, pk_column):
        """Activates the editing UI for a specific table"""
        self.edit_mode = True
        self.current_table = table_name
        self.pk_column = pk_column
        self.edit_toolbar.setVisible(True)
        self.lbl_table_info.setText(f"🛠️ Editing Table: {table_name} (PK: {pk_column})")
        
        # Reset trackers
        self.deleted_pks = []
        self.edited_rows = set()
        self.new_rows = []

    def disable_edit_mode(self):
        """Disables editing UI"""
        self.edit_mode = False
        self.current_table = None
        self.pk_column = None
        self.edit_toolbar.setVisible(False)

    def get_query_text(self) -> str:
        return self.editor.toPlainText()

    def show_results(self, rows: list):
        """Populates the table. If in Edit Mode, finds PK column index."""
        self.table_results.blockSignals(True) # Prevent triggering itemChanged during load
        self.table_results.clear()
        
        if not rows:
            self.table_results.setRowCount(0)
            self.table_results.setColumnCount(0)
            self.table_results.blockSignals(False)
            return

        headers = list(rows[0].keys())
        self.table_results.setColumnCount(len(headers))
        self.table_results.setHorizontalHeaderLabels(headers)
        
        # Identify PK column index if in edit mode
        self.pk_col_index = -1
        if self.edit_mode and self.pk_column:
            if self.pk_column in headers:
                self.pk_col_index = headers.index(self.pk_column)

        self.table_results.setRowCount(len(rows))
        for r_idx, row_data in enumerate(rows):
            for c_idx, header in enumerate(headers):
                val = row_data.get(header)
                item_text = str(val) if val is not None else ""
                item = QTableWidgetItem(item_text)
                
                # Store original value in UserRole for change detection if needed
                item.setData(Qt.UserRole, val) 

                if val is None:
                    item.setForeground(QColor("gray"))
                
                # If editing, PK should usually be read-only to avoid complexity
                if self.edit_mode and header == self.pk_column:
                    item.setFlags(item.flags() ^ Qt.ItemIsEditable) # Make PK Read-only
                    item.setBackground(QColor("#ecf0f1")) # Light gray bg

                self.table_results.setItem(r_idx, c_idx, item)

        self.table_results.blockSignals(False)

    def add_empty_row(self):
        """Adds a blank row for new data and initializes the QTableWidgetItems."""
        if not self.edit_mode: 
            # Optionally show an error message if not in edit mode
            return
        
        self.table_results.blockSignals(True)
        row = self.table_results.rowCount()
        self.table_results.insertRow(row)
        self.new_rows.append(row) # Track this is a new row
        
        # Fill with empty items so they are editable
        num_columns = self.table_results.columnCount() # Get the current number of columns
        
        for c in range(num_columns):
            # 1. Create the QTableWidgetItem
            item = QTableWidgetItem("")
            
            # 2. Set item background (optional, but helpful to highlight new rows)
            # Using a light blue color to clearly distinguish new, unsaved data
            item.setBackground(QColor("#d9e7ff")) 
            
            # 3. Insert the item into the new cell
            self.table_results.setItem(row, c, item)
            
        self.table_results.blockSignals(False)
        
        # Scroll to bottom and set focus to the first cell
        self.table_results.scrollToBottom()
        self.table_results.setCurrentCell(row, 0)
        
    def mark_row_deleted(self):
        """Marks the selected row for deletion"""
        if not self.edit_mode: return
        
        row = self.table_results.currentRow()
        if row < 0: return
        
        # If it's a new row (not saved yet), just remove it from UI
        if row in self.new_rows:
            self.new_rows.remove(row)
            self.table_results.removeRow(row)
            # Adjust indices in new_rows list because rows shifted up
            self.new_rows = [r-1 if r > row else r for r in self.new_rows]
            return

        # If it's an existing row, get PK and store for DB deletion
        if self.pk_col_index != -1:
            pk_item = self.table_results.item(row, self.pk_col_index)
            if pk_item:
                self.deleted_pks.append(pk_item.text())
        
        self.table_results.removeRow(row)
        # Note: We assume row indices in edited_rows might need adjustment,
        # but for simplicity, we rely on PKs for updates. 
        # Ideally, we should refresh after every save.

    def on_item_changed(self, item):
        """Track which rows are edited"""
        if not self.edit_mode: return
        # If it's not a new row, mark it as edited
        row = item.row()
        if row not in self.new_rows:
            self.edited_rows.add(row)
            # Highlight edited cell
            item.setBackground(QColor("#fff3cd")) # Light yellow

    def emit_save(self):
        """Emits signal for controller to handle saving"""
        self.save_requested.emit()

    def show_error(self, message: str):
        QMessageBox.critical(self, "Error", message)

    def show_info(self, message: str):
        QMessageBox.information(self, "Info", message)