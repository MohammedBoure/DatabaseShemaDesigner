# views/ruler_widget.py
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtCore import Qt

class RulerWidget(QWidget):
    """
    Ruler widget to display coordinates (Horizontal or Vertical).
    """
    def __init__(self, orientation=Qt.Horizontal, parent=None):
        super().__init__(parent)
        self.orientation = orientation
        self.zoom_factor = 1.0
        self.offset = 0
        self.mouse_pos = -100 # Track mouse position marker
        
        # Settings
        if self.orientation == Qt.Horizontal:
            self.setFixedHeight(25)
        else:
            self.setFixedWidth(25)
            
        self.setStyleSheet("background-color: #f0f0f0; border-right: 1px solid #aaa; border-bottom: 1px solid #aaa;")

    def set_zoom(self, zoom):
        self.zoom_factor = zoom
        self.update()

    def set_offset(self, value):
        self.offset = value
        self.update()

    def update_marker(self, pos):
        """Updates the small line indicating mouse position"""
        self.mouse_pos = pos
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        # Background
        painter.fillRect(self.rect(), QColor("#f0f0f0"))
        
        # Border
        pen = QPen(QColor("#888"))
        pen.setWidth(1)
        painter.setPen(pen)
        
        if self.orientation == Qt.Horizontal:
            painter.drawLine(0, self.height()-1, self.width(), self.height()-1)
        else:
            painter.drawLine(self.width()-1, 0, self.width()-1, self.height())

        # Ticks & Numbers
        painter.setPen(QColor("#333"))
        font = QFont("Arial", 8)
        painter.setFont(font)

        # Logic for steps (adaptive based on zoom)
        step_base = 50
        step = step_base * self.zoom_factor
        
        # Avoid too cluttering
        while step < 40:
            step_base *= 2
            step = step_base * self.zoom_factor

        start_pixel = 0
        end_pixel = self.width() if self.orientation == Qt.Horizontal else self.height()
        
        # Calculate first tick
        first_tick_val = (self.offset // step) * step
        if first_tick_val < self.offset:
            first_tick_val += step
            
        current_pixel = (first_tick_val - self.offset) # This is wrong logic for offset
        
        # Correct Logic: iterate logical units
        start_logical = self.offset / self.zoom_factor
        end_logical = (self.offset + end_pixel) / self.zoom_factor
        
        # Round to nearest step
        curr_logical = (int(start_logical) // step_base) * step_base
        
        while curr_logical < end_logical:
            # Map back to screen
            screen_pos = (curr_logical * self.zoom_factor) - self.offset
            
            val_str = str(int(curr_logical))
            
            if self.orientation == Qt.Horizontal:
                # Big Tick
                painter.drawLine(int(screen_pos), 15, int(screen_pos), 25)
                # Text
                painter.drawText(int(screen_pos) + 2, 12, val_str)
                # Small Ticks
                sub_step = step / 5
                for i in range(1, 5):
                    sub_pos = screen_pos + (i * sub_step)
                    painter.drawLine(int(sub_pos), 20, int(sub_pos), 25)
            else:
                # Vertical
                # Big Tick
                painter.drawLine(15, int(screen_pos), 25, int(screen_pos))
                # Text (Vertical text is tricky, drawing horizontal)
                # Save painter state
                painter.save()
                painter.translate(12, int(screen_pos) + 2)
                painter.rotate(-90)
                painter.drawText(0, 0, val_str)
                painter.restore()
                
                # Small Ticks
                sub_step = step / 5
                for i in range(1, 5):
                    sub_pos = screen_pos + (i * sub_step)
                    painter.drawLine(20, int(sub_pos), 25, int(sub_pos))
            
            curr_logical += step_base

        # Draw Mouse Marker (Red Line)
        painter.setPen(QPen(QColor("red"), 1))
        if self.orientation == Qt.Horizontal:
            painter.drawLine(self.mouse_pos, 0, self.mouse_pos, 25)
        else:
            painter.drawLine(0, self.mouse_pos, 25, self.mouse_pos)