# views/main_window.py
from PySide6.QtWidgets import QMainWindow, QSplitter, QWidget, QVBoxLayout
from .canvas_widget import CanvasWidget
from .sql_panel import SQLPanel
from .query_panel import QueryPanel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Schema Designer")
        self.setGeometry(100, 100, 1200, 800)

        # Main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Splitter: Canvas + Right Panels
        splitter = QSplitter()
        self.canvas = CanvasWidget()
        self.sql_panel = SQLPanel()
        self.query_panel = QueryPanel()


    # Methods to be called by controller
    def update_sql_display(self, sql: str):
        pass

    def update_query_results(self, results):
        pass

    def show_error(self, message: str):
        pass