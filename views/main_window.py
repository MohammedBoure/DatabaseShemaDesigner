# views/main_window.py
import os
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QToolBar, QStatusBar, QMessageBox, QScrollArea, QGridLayout, 
                               QLabel, QPushButton)
from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtCore import Qt, QSize

from .canvas_widget import CanvasWidget
from .ruler_widget import RulerWidget 

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Database Schema Designer - Pro")
        self.resize(1280, 800)

        # 1. Setup Layout & Canvas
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
        self.create_status_bar()

        # 3. Connect Signals
        self.scroll_area.horizontalScrollBar().valueChanged.connect(self.top_ruler.set_offset)
        self.scroll_area.verticalScrollBar().valueChanged.connect(self.side_ruler.set_offset)
        self.canvas.mouse_moved.connect(self.update_ruler_markers)
        self.canvas.zoom_changed.connect(self.update_zoom_ui)
        self.canvas.scroll_requested.connect(self.scroll_canvas)

    # --- Helpers ---
    def create_modern_icon(self, text, overlay=None, color="transparent"):
        """
        Generates a modern icon. 
        If 'overlay' is provided (like '+' or '-'), it draws it in the corner.
        """
        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(QColor(color))
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        # 1. Draw Main Emoji
        font = QFont("Segoe UI Emoji", 36) # Slightly smaller to fit overlay
        if not font.exactMatch():
            font = QFont("Apple Color Emoji", 36)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignCenter, text)
        
        # 2. Draw Overlay (if any)
        if overlay:
            # Draw a small circle background for the overlay
            painter.setBrush(QColor("#2c3e50")) # Dark Blue
            painter.setPen(Qt.NoPen)
            overlay_size = 24
            rect_x = size - overlay_size
            rect_y = size - overlay_size
            painter.drawEllipse(rect_x, rect_y, overlay_size, overlay_size)
            
            # Draw the overlay text (+ or -)
            painter.setPen(QColor("white"))
            font_overlay = QFont("Arial", 16, QFont.Bold)
            painter.setFont(font_overlay)
            painter.drawText(rect_x, rect_y, overlay_size, overlay_size, Qt.AlignCenter, overlay)
            
        painter.end()
        return QIcon(pixmap)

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
        # Update logic handled in status bar usually

    # --- Actions ---
    def create_actions(self):
        # ... (File Operations same as before) ...
        # (Other icons remain simple)
        self.actionOpenProject = QAction(self.create_modern_icon("📂"), "Open Project", self)
        self.actionSaveProject = QAction(self.create_modern_icon("💾"), "Save Project", self)
        self.actionImportDB = QAction(self.create_modern_icon("📥"), "Import DB", self)
        self.actionSaveToDB = QAction(self.create_modern_icon("💿"), "Save to DB", self)
        self.actionSaveAsDB = QAction(self.create_modern_icon("📀"), "Save As DB...", self)
        self.actionExportSQL = QAction(self.create_modern_icon("📤"), "Export SQL", self)
        self.actionExit = QAction(self.create_modern_icon("❌"), "Exit", self)
        self.actionRefresh = QAction(self.create_modern_icon("🔄"), "Refresh", self)
        self.btn_add_table = QAction(self.create_modern_icon("➕"), "Add Table", self)
        self.btn_view_sql = QAction(self.create_modern_icon("📜"), "View SQL", self)
        self.btn_run_query = QAction(self.create_modern_icon("▶️"), "Run Query", self)

        # --- FIX: Pass overlay separately for Zoom ---
        self.actionZoomIn = QAction(self.create_modern_icon("🔍", "+"), "Zoom In", self)
        self.actionZoomIn.setShortcut("Ctrl++")
        self.actionZoomIn.triggered.connect(self.canvas.zoom_in)
        
        self.actionZoomOut = QAction(self.create_modern_icon("🔍", "-"), "Zoom Out", self)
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
        # --- FIX: Use QSize directly ---
        toolbar.setIconSize(QSize(24, 24)) 
        
        # Show Text beside Icon
        toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        
        self.addToolBar(toolbar)
        
        toolbar.addAction(self.btn_add_table)
        toolbar.addSeparator()
        toolbar.addAction(self.actionSaveToDB)
        toolbar.addSeparator()
        toolbar.addAction(self.btn_view_sql)
        toolbar.addAction(self.btn_run_query)
        toolbar.addSeparator()
        toolbar.addAction(self.actionZoomIn)
        toolbar.addAction(self.actionZoomOut)

    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        # Footer Widgets
        style_border = "border-right: 1px solid #aaa; padding-right: 10px; padding-left: 10px; color: #333;"
        
        self.lbl_stats = QLabel("Tables: 0 | Rels: 0")
        self.lbl_stats.setStyleSheet(style_border)
        self.status_bar.addPermanentWidget(self.lbl_stats)

        self.lbl_file_info = QLabel("No File Loaded")
        self.lbl_file_info.setStyleSheet(style_border)
        self.status_bar.addPermanentWidget(self.lbl_file_info)

        self.btn_toggle_sql = QPushButton("💻 SQL Terminal")
        self.btn_toggle_sql.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_sql.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border: none;
                padding: 4px 12px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #34495e; }
        """)
        self.status_bar.addPermanentWidget(self.btn_toggle_sql)

    def update_stats_display(self, table_count, rel_count, file_path=None):
        self.lbl_stats.setText(f"Tables: {table_count} | Rels: {rel_count}")
        
        if file_path and os.path.exists(file_path):
            size_bytes = os.path.getsize(file_path)
            if size_bytes < 1024: size_str = f"{size_bytes} B"
            elif size_bytes < 1024**2: size_str = f"{size_bytes/1024:.1f} KB"
            else: size_str = f"{size_bytes/1024**2:.1f} MB"
            
            filename = os.path.basename(file_path)
            self.lbl_file_info.setText(f"File: {filename} ({size_str})")
        else:
            self.lbl_file_info.setText("Unsaved / Memory")

    def show_error(self, message: str):
        QMessageBox.critical(self, "Error", message)

    def show_status(self, message: str, success: bool = True):
        self.status_bar.showMessage(message, 5000)
        if not success: self.status_bar.setStyleSheet("QStatusBar{color:red;}")
        else: self.status_bar.setStyleSheet("")