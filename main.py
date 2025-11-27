# main.py
import sys
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow
from models.database_schema import DatabaseSchema
from controllers.main_controller import MainController

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # MVC Setup
    model = DatabaseSchema()
    view = MainWindow()
    controller = MainController(model, view)
    
    view.showMaximized()
    
    sys.exit(app.exec())