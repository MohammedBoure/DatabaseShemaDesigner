# views/main_window.py
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QToolBar, QStatusBar, QMessageBox, QScrollArea, QGridLayout)
from PySide6.QtGui import QAction, QIcon
from PySide6.QtCore import Qt

from .canvas_widget import CanvasWidget
from .ruler_widget import RulerWidget 

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Schema Designer - Pro")
        self.resize(1280, 800)

        # ============================================================
        # 1. Setup Central Widget & Layout FIRST (Create Canvas Here)
        # ============================================================
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # Use Grid Layout for Rulers structure
        self.grid_layout = QGridLayout(self.central_widget)
        self.grid_layout.setSpacing(0)
        self.grid_layout.setContentsMargins(0,0,0,0)

        # Create UI Elements
        self.top_ruler = RulerWidget(Qt.Horizontal)
        self.side_ruler = RulerWidget(Qt.Vertical)
        self.corner_box = QWidget() 
        self.corner_box.setStyleSheet("background-color: #f0f0f0; border-right: 1px solid #aaa; border-bottom: 1px solid #aaa;")
        self.corner_box.setFixedSize(25, 25)

        self.scroll_area = QScrollArea()
        self.canvas = CanvasWidget() # <--- Created HERE
        self.scroll_area.setWidget(self.canvas)
        self.scroll_area.setWidgetResizable(False) 
        self.scroll_area.setFrameShape(QScrollArea.NoFrame)

        # Add to Layout
        self.grid_layout.addWidget(self.corner_box, 0, 0)
        self.grid_layout.addWidget(self.top_ruler, 0, 1)
        self.grid_layout.addWidget(self.side_ruler, 1, 0)
        self.grid_layout.addWidget(self.scroll_area, 1, 1)

        # ============================================================
        # 2. Setup Actions & Menus (Now self.canvas exists!)
        # ============================================================
        self.create_actions()
        self.create_menu_bar()
        self.create_toolbar()
        self.create_status_bar()

        # ============================================================
        # 3. Connect Rulers Logic
        # ============================================================
        self.scroll_area.horizontalScrollBar().valueChanged.connect(self.top_ruler.set_offset)
        self.scroll_area.verticalScrollBar().valueChanged.connect(self.side_ruler.set_offset)
        
        self.canvas.mouse_moved.connect(self.update_ruler_markers)
        self.canvas.zoom_changed.connect(self.update_zoom_ui)
        
        # Scroll Canvas via Space+Drag
        self.canvas.scroll_requested.connect(self.scroll_canvas)

    def scroll_canvas(self, dx, dy):
        """Scrolls the area programmatically"""
        h_bar = self.scroll_area.horizontalScrollBar()
        v_bar = self.scroll_area.verticalScrollBar()
        h_bar.setValue(h_bar.value() + dx)
        v_bar.setValue(v_bar.value() + dy)

    def update_ruler_markers(self, x, y):
        """Update the red line markers on rulers"""
        self.top_ruler.update_marker(x)
        self.side_ruler.update_marker(y)

    def update_zoom_ui(self, zoom):
        self.top_ruler.set_zoom(zoom)
        self.side_ruler.set_zoom(zoom)
        self.status_bar.showMessage(f"Zoom: {int(zoom*100)}%")

    # --- UI Creation Helpers ---
    def create_actions(self):
        # --- Project JSON Actions ---
        self.actionSaveProject = QAction("Save Project (JSON)", self)
        self.actionSaveProject.setShortcut("Ctrl+S")
        
        self.actionOpenProject = QAction("Open Project (JSON)", self)
        self.actionOpenProject.setShortcut("Ctrl+O")

        # --- Database SQLite Actions ---
        self.actionImportDB = QAction("Import SQLite DB", self)
        
        # Save to existing DB (Update)
        self.actionSaveToDB = QAction("Save Changes to DB", self)
        self.actionSaveToDB.setShortcut("Ctrl+Shift+S")
        
        # Save As new DB
        self.actionSaveAsDB = QAction("Save As New DB...", self)

        # SQL Export
        self.actionExportSQL = QAction("Export SQL File", self)
        
        self.actionExit = QAction("Exit", self)
        self.actionExit.triggered.connect(self.close)
        
        # --- Tools Actions ---
        self.actionRefresh = QAction("Refresh Canvas", self)
        self.btn_add_table = QAction("Add Table", self)
        self.btn_view_sql = QAction("View SQL Code", self)
        self.btn_run_query = QAction("SQL Query Executor", self)

        # --- Zoom Actions ---
        self.actionZoomIn = QAction("Zoom In (+)", self)
        self.actionZoomIn.setShortcut("Ctrl++")
        self.actionZoomIn.triggered.connect(self.canvas.zoom_in)
        
        self.actionZoomOut = QAction("Zoom Out (-)", self)
        self.actionZoomOut.setShortcut("Ctrl+-")
        self.actionZoomOut.triggered.connect(self.canvas.zoom_out)

    def create_menu_bar(self):
        menu = self.menuBar()
        
        file_menu = menu.addMenu("&File")
        
        # Project Section
        file_menu.addAction(self.actionOpenProject)
        file_menu.addAction(self.actionSaveProject)
        file_menu.addSeparator()
        
        # Database Section
        file_menu.addAction(self.actionImportDB)
        file_menu.addAction(self.actionSaveToDB)   # Save changes
        file_menu.addAction(self.actionSaveAsDB)   # Save As new file
        file_menu.addSeparator()
        
        # Export Section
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
        toolbar.addAction(self.actionSaveToDB) # Button to save to DB
        toolbar.addAction(self.actionSaveProject) # Button to save JSON (Corrected name)
        toolbar.addSeparator()
        toolbar.addAction(self.actionZoomIn)
        toolbar.addAction(self.actionZoomOut)
        toolbar.addSeparator()
        toolbar.addAction(self.btn_view_sql)
        toolbar.addAction(self.btn_run_query)

    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def show_error(self, message: str):
        QMessageBox.critical(self, "Error", message)

    def show_status(self, message: str, success: bool = True):
        self.status_bar.showMessage(message, 5000)
        if not success:
            self.status_bar.setStyleSheet("color: red")
        else:
            self.status_bar.setStyleSheet("")