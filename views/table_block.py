# views/table_block.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel

class TableBlock(QWidget):
    def __init__(self, table_name: str):
        super().__init__()
        self.setWindowTitle(table_name)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(table_name))
        # TODO: Display attributes, make draggable, clickable