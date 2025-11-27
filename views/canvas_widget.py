# views/canvas_widget.py
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtGui import QPainter, QPen, QColor, QCursor, QTransform
from PySide6.QtCore import Qt, Signal, QPoint, QRect

from .table_block import TableBlock

class CanvasWidget(QWidget):
    # Signals
    relationship_created = Signal(str, str, str)
    relationship_deleted = Signal(str)
    edit_table_requested = Signal(str)
    delete_table_requested = Signal(str)
    view_data_requested = Signal(str)
    
    # UI Signals
    mouse_moved = Signal(int, int) 
    zoom_changed = Signal(float)
    scroll_requested = Signal(int, int)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus) 
        
        # Zoom & Pan Settings
        self.zoom_level = 1.0
        self.grid_size = 20
        self.logical_width = 4000
        self.logical_height = 4000
        
        # Panning State
        self.panning_active = False
        self.space_pressed = False  # <--- NEW: Track Space Key separately
        self.last_pan_pos = QPoint()

        self.update_canvas_size()

        self.blocks = {} 
        self.connectors = [] 
        
        # Linking State
        self.linking_mode = False
        self.temp_line_start = None
        self.temp_line_end = None
        self.source_block_id = None

    def update_canvas_size(self):
        w = int(self.logical_width * self.zoom_level)
        h = int(self.logical_height * self.zoom_level)
        self.setFixedSize(w, h)

    # ==========================
    # Zoom Logic (Wheel + Ctrl)
    # ==========================
    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
        else:
            super().wheelEvent(event)

    def set_zoom(self, zoom):
        if zoom < 0.2 or zoom > 3.0: return
        self.zoom_level = zoom
        self.update_canvas_size()
        
        for block in self.blocks.values():
            block.update_zoom(self.zoom_level)
            
        self.zoom_changed.emit(self.zoom_level)
        self.update()

    def zoom_in(self):
        self.set_zoom(self.zoom_level + 0.1)

    def zoom_out(self):
        self.set_zoom(self.zoom_level - 0.1)

    # ==========================
    # Pan Logic (Space + Drag)
    # ==========================
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            if not self.space_pressed:
                self.space_pressed = True
                self.panning_active = True
                self.setCursor(Qt.OpenHandCursor)
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key_Space:
            self.space_pressed = False
            self.panning_active = False
            self.setCursor(Qt.ArrowCursor)
        super().keyReleaseEvent(event)

    # ==========================
    # Mouse Events
    # ==========================
    def mousePressEvent(self, event):
        # 1. Panning Mode
        if self.panning_active or (event.button() == Qt.MiddleButton):
            self.last_pan_pos = event.globalPos()
            self.setCursor(Qt.ClosedHandCursor)
            self.panning_active = True
            return

        # 2. Linking Mode (Right Click)
        if event.button() == Qt.RightButton:
            child = self.childAt(event.pos())
            block = None
            curr = child
            while curr:
                if isinstance(curr, TableBlock):
                    block = curr
                    break
                curr = curr.parent()
            
            if block:
                self.linking_mode = True
                self.source_block_id = block.id
                self.temp_line_start = block.pos() + QPoint(block.width()//2, block.height()//2)
                self.temp_line_end = event.pos()
                self.setCursor(Qt.CrossCursor)

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        self.mouse_moved.emit(event.pos().x(), event.pos().y())

        # 1. Handle Panning
        if self.panning_active and (event.buttons() & (Qt.LeftButton | Qt.MiddleButton)):
            delta = event.globalPos() - self.last_pan_pos
            self.last_pan_pos = event.globalPos()
            self.scroll_requested.emit(-delta.x(), -delta.y())
            return

        # 2. Handle Linking
        if self.linking_mode:
            self.temp_line_end = event.pos()
            self.update()

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        # 1. Panning Release
        if self.panning_active:
            # FIX: Check internal state `space_pressed` instead of `event.key()`
            if self.space_pressed:
                self.setCursor(Qt.OpenHandCursor) # Revert to hover hand
            else:
                self.panning_active = False
                self.setCursor(Qt.ArrowCursor)
            return

        # 2. Linking Release
        if self.linking_mode and event.button() == Qt.RightButton:
            child = self.childAt(event.pos())
            target_block = None
            curr = child
            while curr:
                if isinstance(curr, TableBlock):
                    target_block = curr
                    break
                curr = curr.parent()

            if target_block and target_block.id != self.source_block_id:
                self.relationship_created.emit(self.source_block_id, target_block.id, "1-N")

            self.linking_mode = False
            self.temp_line_start = None
            self.setCursor(Qt.ArrowCursor)
            self.update()

        super().mouseReleaseEvent(event)

    # ... (Rest of drawing logic remains the same) ...
    def add_table_block(self, table_obj):
        if table_obj.id in self.blocks:
            self.remove_table_block(table_obj.id)
        block = TableBlock(table_obj, self)
        block.update_zoom(self.zoom_level)
        block.position_changed.connect(self.update_lines)
        block.edit_requested.connect(self.edit_table_requested.emit)
        block.delete_requested.connect(self.delete_table_requested.emit)
        block.view_data_requested.connect(self.view_data_requested.emit)
        self.blocks[table_obj.id] = block
        block.show()
        self.update()

    def remove_table_block(self, table_id):
        if table_id in self.blocks:
            self.blocks[table_id].close()
            del self.blocks[table_id]
            self.update()

    def update_table_name(self, table_id, new_name):
        if table_id in self.blocks:
            self.blocks[table_id].header.setText(f" {new_name}")

    def refresh_table_block(self, table_id):
        if table_id in self.blocks:
            self.blocks[table_id].refresh_attributes()

    def clear_all(self):
        for block in self.blocks.values():
            block.close()
        self.blocks.clear()
        self.connectors.clear()
        self.update()
        
    def add_connector(self, relationship):
        self.connectors.append(relationship)
        self.update()
        
    def remove_connector(self, rel_id):
        self.connectors = [r for r in self.connectors if r.id != rel_id]
        self.update()

    def update_lines(self, tid):
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        self.draw_grid(painter)
        
        pen = QPen(QColor("#555"), 2 * self.zoom_level)
        painter.setPen(pen)
        for rel in self.connectors:
            if rel.source_table.id in self.blocks and rel.target_table.id in self.blocks:
                s = self.blocks[rel.source_table.id]
                t = self.blocks[rel.target_table.id]
                start = s.pos() + QPoint(s.width()//2, s.height()//2)
                end = t.pos() + QPoint(t.width()//2, t.height()//2)
                painter.drawLine(start, end)
                mid = (start + end) / 2
                font = painter.font()
                font.setPointSize(max(8, int(10 * self.zoom_level)))
                painter.setFont(font)
                painter.drawText(mid, rel.rel_type.value)

        if self.linking_mode and self.temp_line_start and self.temp_line_end:
            dashed_pen = QPen(QColor("#0066cc"), 2 * self.zoom_level, Qt.DashLine)
            painter.setPen(dashed_pen)
            painter.drawLine(self.temp_line_start, self.temp_line_end)

    def draw_grid(self, painter):
        painter.fillRect(self.rect(), QColor("#e0e0e0"))
        step = int(self.grid_size * self.zoom_level)
        if step < 5: step = 5
        
        pen = QPen(QColor("#d0d0d0"))
        painter.setPen(pen)
        for x in range(0, self.width(), step):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), step):
            painter.drawLine(0, y, self.width(), y)
            
        pen.setColor(QColor("#bfbfbf"))
        painter.setPen(pen)
        major_step = step * 5
        for x in range(0, self.width(), major_step):
            painter.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), major_step):
            painter.drawLine(0, y, self.width(), y)