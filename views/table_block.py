# views/table_block.py
from PySide6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QWidget, QHBoxLayout, QMenu, QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QFont, QAction, QColor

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
        self.setStyleSheet("""
            TableBlock {
                background-color: #ffffff;
                border: 1px solid #7f8c8d;
                border-radius: 4px;
            }
        """)
        
        # Shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(10)
        shadow.setOffset(2, 2)
        shadow.setColor(QColor(0, 0, 0, 50))
        self.setGraphicsEffect(shadow)

        # Layouts
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # 1. Header
        self.header = QLabel(f" {self.table.name}")
        self.header.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.header.setStyleSheet("""
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c3e50, stop:1 #34495e);
            color: white;
            font-weight: bold;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            padding-left: 4px;
        """)
        self.layout.addWidget(self.header)

        # 2. Attributes Container
        self.attr_container = QWidget()
        self.attr_layout = QVBoxLayout(self.attr_container)
        self.layout.addWidget(self.attr_container)

        self.refresh_attributes()
        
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
            row_layout.setSpacing(5)
            
            icon_lbl = QLabel()
            if attr.is_primary_key: icon_lbl.setText("🔑")
            elif attr.is_foreign_key: icon_lbl.setText("🔗")
            else: icon_lbl.setText("🔹")
            
            name_lbl = QLabel(attr.name)
            type_lbl = QLabel(attr.data_type.name)
            type_lbl.setAlignment(Qt.AlignRight)
            
            # Store refs for zooming
            row_widget.icon = icon_lbl
            row_widget.name = name_lbl
            row_widget.type = type_lbl

            row_layout.addWidget(icon_lbl)
            row_layout.addWidget(name_lbl)
            row_layout.addStretch()
            row_layout.addWidget(type_lbl)
            
            self.attr_layout.addWidget(row_widget)
        
        self.update_zoom(self.current_zoom)

    def update_zoom(self, zoom):
        """
        Smart Zoom Handling with LOD.
        Fixes height issue when returning from small zoom.
        """
        self.current_zoom = zoom
        
        # 1. Update Position
        screen_x = int(self.table.position_x * zoom)
        screen_y = int(self.table.position_y * zoom)
        self.move(screen_x, screen_y)

        # 2. Level of Detail (LOD)
        if zoom < 0.6:
            # --- SMALL VIEW (Collapsed) ---
            self.attr_container.hide()
            
            # Lock both Width AND Height
            self.setFixedSize(int(150 * zoom), int(40 * zoom))
            
            font = self.header.font()
            font.setPointSizeF(max(6, 12 * zoom))
            self.header.setFont(font)
            self.header.setFixedHeight(int(40 * zoom))
            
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
            # --- DETAILED VIEW (Expanded) ---
            self.attr_container.show()
            
            # Restore Style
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

            # --- CRITICAL FIX START ---
            # Set Fixed Width based on zoom
            new_width = int(self.base_width * zoom)
            self.setFixedWidth(new_width)
            
            # UNLOCK Height: Allow it to expand to fit attributes
            # 16777215 is QWIDGETSIZE_MAX
            self.setMinimumHeight(0) 
            self.setMaximumHeight(16777215) 
            # --- CRITICAL FIX END ---

            # Scale Header
            h_font = self.header.font()
            h_font_size = max(8, self.base_font_size * zoom + 1)
            h_font.setPointSizeF(h_font_size)
            self.header.setFont(h_font)
            self.header.setFixedHeight(int(self.header_height * zoom))

            # Scale Layout
            margin = int(5 * zoom)
            spacing = int(2 * zoom)
            self.attr_layout.setContentsMargins(margin, margin, margin, margin)
            self.attr_layout.setSpacing(spacing)

            # Scale Attributes
            row_font_size = max(6, self.base_font_size * zoom)
            
            for i in range(self.attr_layout.count()):
                widget = self.attr_layout.itemAt(i).widget()
                if widget:
                    f_icon = widget.icon.font()
                    f_icon.setPointSizeF(row_font_size)
                    widget.icon.setFont(f_icon)
                    widget.icon.setFixedWidth(int(20 * zoom))

                    f_name = widget.name.font()
                    f_name.setPointSizeF(row_font_size)
                    if "bold" in widget.name.styleSheet(): f_name.setBold(True)
                    widget.name.setFont(f_name)

                    f_type = widget.type.font()
                    f_type.setPointSizeF(row_font_size * 0.9)
                    widget.type.setFont(f_type)

            # Force recalculation of size
            self.adjustSize()

    # ==========================
    # Mouse Interactions
    # ==========================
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
            
            # Avoid division by zero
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