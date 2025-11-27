# views/query_panel.py
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTextEdit, QPushButton, 
                               QTableWidget, QTableWidgetItem, QSplitter, QLabel, 
                               QMessageBox, QHeaderView)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor

class QueryPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        
        # Splitter Vertical
        splitter = QSplitter(Qt.Vertical)
        
        # 1. Input Area
        input_container = QWidget()
        in_layout = QVBoxLayout(input_container)
        in_layout.setContentsMargins(0,0,0,0)
        
        lbl_in = QLabel("Write Query:")
        lbl_in.setStyleSheet("font-weight: bold; color: #555;")
        in_layout.addWidget(lbl_in)
        
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("SELECT * FROM Users WHERE ...")
        self.editor.setFont(QFont("Consolas", 11))
        in_layout.addWidget(self.editor)
        
        self.run_button = QPushButton("Run Query")
        self.run_button.setStyleSheet("background-color: #27ae60; color: white; padding: 6px; font-weight: bold;")
        in_layout.addWidget(self.run_button)
        
        splitter.addWidget(input_container)
        
        # 2. Results Table
        self.table_results = QTableWidget()
        self.table_results.setAlternatingRowColors(True) # Zebra striping
        self.table_results.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table_results.horizontalHeader().setStretchLastSection(True)
        splitter.addWidget(self.table_results)
        
        layout.addWidget(splitter)
        
        # Set initial sizes
        splitter.setSizes([150, 400])

    def get_query_text(self):
        return self.editor.toPlainText()

    def show_results(self, rows: list):
        self.table_results.clear()
        
        if not rows:
            self.table_results.setRowCount(0)
            self.table_results.setColumnCount(0)
            return

        # Setup Headers
        headers = list(rows[0].keys())
        self.table_results.setColumnCount(len(headers))
        self.table_results.setHorizontalHeaderLabels(headers)
        
        # Populate
        self.table_results.setRowCount(len(rows))
        for r_idx, row_data in enumerate(rows):
            for c_idx, header in enumerate(headers):
                val = row_data.get(header)
                item = QTableWidgetItem(str(val) if val is not None else "NULL")
                
                # Make NULLs appear gray/italic
                if val is None:
                    item.setForeground(QColor("gray"))
                    font = item.font()
                    font.setItalic(True)
                    item.setFont(font)
                
                self.table_results.setItem(r_idx, c_idx, item)

    def show_error(self, message):
        QMessageBox.critical(self, "Query Failed", message)