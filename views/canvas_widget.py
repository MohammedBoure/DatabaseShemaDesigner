# views/canvas_widget.py
from PySide6.QtWidgets import QWidget

class CanvasWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        # TODO: Drag & drop, painting connectors, table blocks