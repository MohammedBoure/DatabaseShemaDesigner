# views/table_block.py
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QWidget, QHBoxLayout, QMenu)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QFont, QAction

class TableBlock(QFrame):
    position_changed = Signal(str)
    edit_requested = Signal(str)
    delete_requested = Signal(str)
    view_data_requested = Signal(str) # <--- NEW SIGNAL

    def __init__(self, table_obj, parent=None):
        super().__init__(parent)
        self.table = table_obj
        self.id = table_obj.id
        self.setMouseTracking(True)
        self.dragging = False
        self.offset = QPoint()

        # Styling
        self.setFrameShape(QFrame.StyledPanel)
        self.setFixedWidth(200)
        self.setStyleSheet("""
            TableBlock {
                background-color: #ffffff;
                border: 1px solid #7f8c8d;
                border-radius: 6px;
                margin: 2px;
            }
        """)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # Header
        self.header = QLabel(f" {self.table.name}")
        self.header.setFixedHeight(30)
        self.header.setStyleSheet("""
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c3e50, stop:1 #34495e);
            color: white;
            font-weight: bold;
            border-top-left-radius: 5px;
            border-top-right-radius: 5px;
            padding-left: 8px;
        """)
        self.layout.addWidget(self.header)

        # Attributes
        self.attr_container = QWidget()
        self.attr_layout = QVBoxLayout(self.attr_container)
        self.attr_layout.setContentsMargins(5, 5, 5, 5)
        self.attr_layout.setSpacing(2)
        self.layout.addWidget(self.attr_container)

        self.refresh_attributes()
        
        # Initial Position
        self.move(int(self.table.position_x), int(self.table.position_y))
        self.show()

    def refresh_attributes(self):
        while self.attr_layout.count():
            child = self.attr_layout.takeAt(0)
            if child.widget(): child.widget().deleteLater()

        for attr in self.table.attributes:
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            icon_lbl = QLabel()
            icon_lbl.setFixedWidth(20)
            if attr.is_primary_key: 
                icon_lbl.setText("🔑")
            elif attr.is_foreign_key: 
                icon_lbl.setText("🔗")
            else: 
                icon_lbl.setText("  ")

            name_lbl = QLabel(attr.name)
            font = QFont()
            if attr.is_primary_key: 
                font.setBold(True)
                name_lbl.setStyleSheet("color: #c0392b; font-weight: bold;")
            
            type_lbl = QLabel(attr.data_type.name)
            type_lbl.setStyleSheet("color: #95a5a6; font-size: 10px;")
            type_lbl.setAlignment(Qt.AlignRight)

            row_layout.addWidget(icon_lbl)
            row_layout.addWidget(name_lbl)
            row_layout.addStretch()
            row_layout.addWidget(type_lbl)
            self.attr_layout.addWidget(row_widget)
        self.adjustSize()

    # --- Mouse Events ---
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.offset = event.pos()
            self.raise_()
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.globalPos())

    def mouseMoveEvent(self, event):
        if self.dragging:
            new_pos = self.mapToParent(event.pos() - self.offset)
            self.move(new_pos)
            self.table.position_x = new_pos.x()
            self.table.position_y = new_pos.y()
            self.position_changed.emit(self.id)

    def mouseReleaseEvent(self, event):
        self.dragging = False

    def show_context_menu(self, pos):
        menu = QMenu(self)
        
        action_view_data = menu.addAction("📄 View Data")
        menu.addSeparator()
        action_edit = menu.addAction("✏️ Edit Table")
        action_delete = menu.addAction("🗑️ Delete Table")
        
        action = menu.exec(pos)
        
        if action == action_view_data:
            self.view_data_requested.emit(self.id) # Trigger View Data
        elif action == action_edit:
            self.edit_requested.emit(self.id)
        elif action == action_delete:
            self.delete_requested.emit(self.id)
            
    def update_zoom(self, zoom):
        """Updates position and size based on zoom level"""
        # Calculate Logic Position -> Screen Position
        screen_x = int(self.table.position_x * zoom)
        screen_y = int(self.table.position_y * zoom)
        
        # Move
        self.move(screen_x, screen_y)
        
        # Scale Size
        base_width = 200
        new_width = int(base_width * zoom)
        self.setFixedWidth(new_width)
        
        # Scale Font
        # Note: We can't easily scale all child widgets font via stylesheet dynamically fast enough
        # But we can try scaling the main container
        # Simple approach: Just scale width/position is usually enough for block diagrams,
        # but let's try to scale header font
        
        font_size = max(8, int(10 * zoom)) # Min size 8
        header_font = self.header.font()
        header_font.setPointSize(font_size)
        self.header.setFont(header_font)
        self.header.setFixedHeight(int(30 * zoom))
        
        # Re-adjust size
        self.adjustSize()