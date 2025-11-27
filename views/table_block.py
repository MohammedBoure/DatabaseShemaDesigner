# views/table_block.py
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QWidget, QHBoxLayout, QMenu, QGraphicsDropShadowEffect, QSizePolicy)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QFont, QColor

class TableBlock(QFrame):
    position_changed = Signal(str)
    edit_requested = Signal(str)
    delete_requested = Signal(str)
    view_data_requested = Signal(str)

    def __init__(self, table_obj, parent=None):
        super().__init__(parent)
        self.table = table_obj
        self.id = table_obj.id
        
        # Internal State
        self.current_zoom = 1.0
        self.base_width = 200
        self.base_font_size = 10
        self.header_height = 30

        self.setMouseTracking(True)
        self.dragging = False
        self.offset = QPoint()

        # Styling
        self.setFrameShape(QFrame.StyledPanel)
        self.setLineWidth(1)
        
        # Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(10)
        shadow.setOffset(3, 3)
        shadow.setColor(QColor(0, 0, 0, 60))
        self.setGraphicsEffect(shadow)

        # Main Layout
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # 1. Header
        self.header = QLabel(f" {self.table.name}")
        self.header.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.layout.addWidget(self.header)

        # 2. Attributes Container
        self.attr_container = QWidget()
        self.attr_layout = QVBoxLayout(self.attr_container)
        self.layout.addWidget(self.attr_container)

        # Initial Render
        self.refresh_attributes()
        
        # Set Position
        self.move(int(self.table.position_x), int(self.table.position_y))
        self.show()

    def refresh_attributes(self):
        """Re-populates the attributes list cleanly"""
        # 1. CLEANUP: Remove old widgets immediately
        while self.attr_layout.count():
            item = self.attr_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None) # Force removal from layout system
                widget.deleteLater()   # Schedule memory cleanup

        # 2. REBUILD: Add rows
        for attr in self.table.attributes:
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(5)
            
            icon_lbl = QLabel()
            if attr.is_primary_key: icon_lbl.setText("🔑")
            elif attr.is_foreign_key: icon_lbl.setText("🔗")
            else: icon_lbl.setText("🔹")
            
            name_lbl = QLabel(attr.name)
            type_lbl = QLabel(attr.data_type.name)
            type_lbl.setAlignment(Qt.AlignRight)
            
            # Store refs for zooming scaling
            row_widget.icon = icon_lbl
            row_widget.name = name_lbl
            row_widget.type = type_lbl

            row_layout.addWidget(icon_lbl)
            row_layout.addWidget(name_lbl)
            row_layout.addStretch()
            row_layout.addWidget(type_lbl)
            
            self.attr_layout.addWidget(row_widget)
        
        # 3. APPLY ZOOM & SIZE
        self.update_zoom(self.current_zoom)

    def update_zoom(self, zoom):
        """
        Applies zoom and handles Level of Detail (LOD).
        Ensures size constraints are reset correctly.
        """
        self.current_zoom = zoom
        
        # 1. Update Position
        screen_x = int(self.table.position_x * zoom)
        screen_y = int(self.table.position_y * zoom)
        self.move(screen_x, screen_y)

        # 2. Handle LOD
        if zoom < 0.6:
            # --- COLLAPSED VIEW ---
            self.attr_container.hide()
            
            # Lock Size
            target_w = int(150 * zoom)
            target_h = int(40 * zoom)
            self.setFixedSize(target_w, target_h)
            
            # Header Style
            font = self.header.font()
            font.setPointSizeF(max(6, 12 * zoom))
            self.header.setFont(font)
            self.header.setFixedHeight(target_h)
            
            self.setStyleSheet("""
                TableBlock {
                    background-color: #2c3e50; 
                    border: 1px solid black; 
                    border-radius: 2px;
                }
            """)
            self.header.setStyleSheet("background: transparent; color: white; border: none;")
            self.header.setAlignment(Qt.AlignCenter)
            
        else:
            # --- DETAILED VIEW ---
            self.attr_container.show()
            
            # Reset Styles
            self.setStyleSheet("""
                TableBlock {
                    background-color: #ffffff;
                    border: 1px solid #7f8c8d;
                    border-radius: 4px;
                }
            """)
            self.header.setStyleSheet("""
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c3e50, stop:1 #34495e);
                color: white;
                font-weight: bold;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
                padding-left: 4px;
            """)
            self.header.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

            # --- CRITICAL SIZE RESET ---
            # 1. Unlock Height Constraints
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215) 
            
            # 2. Set Width based on zoom
            new_width = int(self.base_width * zoom)
            self.setFixedWidth(new_width)

            # 3. Scale Header Font/Height
            h_font = self.header.font()
            h_font_size = max(8, self.base_font_size * zoom + 1)
            h_font.setPointSizeF(h_font_size)
            self.header.setFont(h_font)
            self.header.setFixedHeight(int(self.header_height * zoom))

            # 4. Scale Attribute Rows
            margin = int(5 * zoom)
            spacing = int(2 * zoom)
            self.attr_layout.setContentsMargins(margin, margin, margin, margin)
            self.attr_layout.setSpacing(spacing)

            row_font_size = max(6, self.base_font_size * zoom)
            
            for i in range(self.attr_layout.count()):
                widget = self.attr_layout.itemAt(i).widget()
                if widget:
                    # Icon
                    f_icon = widget.icon.font()
                    f_icon.setPointSizeF(row_font_size)
                    widget.icon.setFont(f_icon)
                    widget.icon.setFixedWidth(int(20 * zoom))
                    # Name
                    f_name = widget.name.font()
                    f_name.setPointSizeF(row_font_size)
                    if "bold" in widget.name.styleSheet(): f_name.setBold(True)
                    widget.name.setFont(f_name)
                    # Type
                    f_type = widget.type.font()
                    f_type.setPointSizeF(row_font_size * 0.9)
                    widget.type.setFont(f_type)

            # 5. Force Size Recalculation
            self.attr_container.adjustSize()
            self.adjustSize()

    # --- Interaction (Same as before) ---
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
            z = self.current_zoom if self.current_zoom > 0 else 1.0
            self.table.position_x = new_pos.x() / z
            self.table.position_y = new_pos.y() / z
            self.position_changed.emit(self.id)

    def mouseReleaseEvent(self, event):
        self.dragging = False

    def show_context_menu(self, pos):
        menu = QMenu(self)
        action_view = menu.addAction("📄 View Data")
        menu.addSeparator()
        action_edit = menu.addAction("✏️ Edit Table")
        action_delete = menu.addAction("🗑️ Delete Table")
        action = menu.exec(pos)
        if action == action_view: self.view_data_requested.emit(self.id)
        elif action == action_edit: self.edit_requested.emit(self.id)
        elif action == action_delete: self.delete_requested.emit(self.id)