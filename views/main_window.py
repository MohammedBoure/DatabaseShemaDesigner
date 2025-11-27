# views/main_window.py
import os # Needed for file size calculation logic if done in view helper (optional)
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QToolBar, QStatusBar, QMessageBox, QScrollArea, QGridLayout, 
                               QLabel, QPushButton, QFrame)
from PySide6.QtGui import QAction, QIcon
from PySide6.QtCore import Qt

from .canvas_widget import CanvasWidget
from .ruler_widget import RulerWidget 

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Schema Designer - Pro")
        self.resize(1280, 800)

        # 1. Setup Central Widget & Layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.grid_layout = QGridLayout(self.central_widget)
        self.grid_layout.setSpacing(0)
        self.grid_layout.setContentsMargins(0,0,0,0)

        self.top_ruler = RulerWidget(Qt.Horizontal)
        self.side_ruler = RulerWidget(Qt.Vertical)
        self.corner_box = QWidget() 
        self.corner_box.setStyleSheet("background-color: #f0f0f0; border-right: 1px solid #aaa; border-bottom: 1px solid #aaa;")
        self.corner_box.setFixedSize(25, 25)

        self.scroll_area = QScrollArea()
        self.canvas = CanvasWidget()
        self.scroll_area.setWidget(self.canvas)
        self.scroll_area.setWidgetResizable(False) 
        self.scroll_area.setFrameShape(QScrollArea.NoFrame)

        self.grid_layout.addWidget(self.corner_box, 0, 0)
        self.grid_layout.addWidget(self.top_ruler, 0, 1)
        self.grid_layout.addWidget(self.side_ruler, 1, 0)
        self.grid_layout.addWidget(self.scroll_area, 1, 1)

        # 2. Setup Actions & Bars
        self.create_actions()
        self.create_menu_bar()
        self.create_toolbar()
        self.create_status_bar() # <--- Updated Method Below

        # 3. Connect Rulers
        self.scroll_area.horizontalScrollBar().valueChanged.connect(self.top_ruler.set_offset)
        self.scroll_area.verticalScrollBar().valueChanged.connect(self.side_ruler.set_offset)
        self.canvas.mouse_moved.connect(self.update_ruler_markers)
        self.canvas.zoom_changed.connect(self.update_zoom_ui)
        self.canvas.scroll_requested.connect(self.scroll_canvas)

    # ... (scroll_canvas, update_ruler_markers, update_zoom_ui SAME as before) ...
    def scroll_canvas(self, dx, dy):
        h_bar = self.scroll_area.horizontalScrollBar()
        v_bar = self.scroll_area.verticalScrollBar()
        h_bar.setValue(h_bar.value() + dx)
        v_bar.setValue(v_bar.value() + dy)

    def update_ruler_markers(self, x, y):
        self.top_ruler.update_marker(x)
        self.side_ruler.update_marker(y)

    def update_zoom_ui(self, zoom):
        self.top_ruler.set_zoom(zoom)
        self.side_ruler.set_zoom(zoom)
        # We update the label inside create_status_bar logic now

    # ... (create_actions, create_menu_bar, create_toolbar SAME as before) ...
    def create_actions(self):
        self.actionSaveProject = QAction("Save Project (JSON)", self)
        self.actionSaveProject.setShortcut("Ctrl+S")
        self.actionOpenProject = QAction("Open Project (JSON)", self)
        self.actionOpenProject.setShortcut("Ctrl+O")
        self.actionImportDB = QAction("Import SQLite DB", self)
        self.actionSaveToDB = QAction("Save Changes to DB", self)
        self.actionSaveToDB.setShortcut("Ctrl+Shift+S")
        self.actionSaveAsDB = QAction("Save As New DB...", self)
        self.actionExportSQL = QAction("Export SQL File", self)
        self.actionExit = QAction("Exit", self)
        self.actionExit.triggered.connect(self.close)
        self.actionRefresh = QAction("Refresh Canvas", self)
        self.btn_add_table = QAction("Add Table", self)
        self.btn_view_sql = QAction("View SQL Code", self)
        self.btn_run_query = QAction("SQL Query Executor", self)
        self.actionZoomIn = QAction("Zoom In (+)", self)
        self.actionZoomIn.setShortcut("Ctrl++")
        self.actionZoomIn.triggered.connect(self.canvas.zoom_in)
        self.actionZoomOut = QAction("Zoom Out (-)", self)
        self.actionZoomOut.setShortcut("Ctrl+-")
        self.actionZoomOut.triggered.connect(self.canvas.zoom_out)

    def create_menu_bar(self):
        menu = self.menuBar()
        file_menu = menu.addMenu("&File")
        file_menu.addAction(self.actionOpenProject)
        file_menu.addAction(self.actionSaveProject)
        file_menu.addSeparator()
        file_menu.addAction(self.actionImportDB)
        file_menu.addAction(self.actionSaveToDB)
        file_menu.addAction(self.actionSaveAsDB)
        file_menu.addSeparator()
        file_menu.addAction(self.actionExportSQL)
        file_menu.addSeparator()
        file_menu.addAction(self.actionExit)
        view_menu = menu.addMenu("&View")
        view_menu.addAction(self.actionZoomIn)
        view_menu.addAction(self.actionZoomOut)
        view_menu.addAction(self.actionRefresh)
        tools_menu = menu.addMenu("&Tools")
        tools_menu.addAction(self.btn_view_sql)
        tools_menu.addAction(self.btn_run_query)

    def create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        toolbar.addAction(self.btn_add_table)
        toolbar.addSeparator()
        toolbar.addAction(self.actionSaveToDB)
        toolbar.addAction(self.actionSaveProject)
        toolbar.addSeparator()
        toolbar.addAction(self.actionZoomIn)
        toolbar.addAction(self.actionZoomOut)
        toolbar.addSeparator()
        toolbar.addAction(self.btn_view_sql)
        toolbar.addAction(self.btn_run_query)

    # --- UPDATED STATUS BAR ---
    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # 1. Standard Message (Left)
        self.status_bar.showMessage("Ready")

        # 2. Permanent Widgets (Right Side)
        
        # Separator line style
        style_border = "border-right: 1px solid #aaa; padding-right: 10px; padding-left: 10px; color: #333;"

        # A. Project Info (Tables count, etc.)
        self.lbl_stats = QLabel("Tables: 0 | Rels: 0")
        self.lbl_stats.setStyleSheet(style_border)
        self.status_bar.addPermanentWidget(self.lbl_stats)

        # B. File Info (Size & Name)
        self.lbl_file_info = QLabel("No File Loaded")
        self.lbl_file_info.setStyleSheet(style_border)
        self.status_bar.addPermanentWidget(self.lbl_file_info)

        # C. SQL Terminal Button
        self.btn_toggle_sql = QPushButton("💻 SQL Terminal")
        self.btn_toggle_sql.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_sql.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border: none;
                padding: 3px 10px;
                border-radius: 3px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #34495e; }
        """)
        self.status_bar.addPermanentWidget(self.btn_toggle_sql)

    def update_stats_display(self, table_count, rel_count, file_path=None):
        """Called by Controller to update footer info"""
        self.lbl_stats.setText(f"Tables: {table_count} | Rels: {rel_count}")
        
        if file_path and os.path.exists(file_path):
            size_bytes = os.path.getsize(file_path)
            # Convert to KB/MB
            if size_bytes < 1024:
                size_str = f"{size_bytes} B"
            elif size_bytes < 1024 * 1024:
                size_str = f"{size_bytes / 1024:.1f} KB"
            else:
                size_str = f"{size_bytes / (1024*1024):.1f} MB"
            
            filename = os.path.basename(file_path)
            self.lbl_file_info.setText(f"File: {filename} ({size_str})")
        else:
            self.lbl_file_info.setText("Unsaved / Memory Only")

    def show_error(self, message: str):
        QMessageBox.critical(self, "Error", message)

    def show_status(self, message: str, success: bool = True):
        self.status_bar.showMessage(message, 5000)
        if not success:
            self.status_bar.setStyleSheet("QStatusBar { color: red; }") # Fix style targeting
        else:
            self.status_bar.setStyleSheet("")