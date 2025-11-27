# views/dialogs.py
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                               QLabel, QLineEdit, QComboBox, QCheckBox, 
                               QDialogButtonBox, QTableWidget, QTableWidgetItem, 
                               QPushButton, QHeaderView, QMessageBox, QTabWidget, QWidget)
from PySide6.QtCore import Qt
from models.database_schema import DataType, RelationshipType

class TableDialog(QDialog):
    def __init__(self, parent=None, table=None, available_tables=None, current_relationships=None):
        super().__init__(parent)
        self.setWindowTitle("Table Editor")
        self.resize(750, 550)
        
        self.table = table
        self.available_tables = available_tables if available_tables else []
        self.current_relationships = current_relationships if current_relationships else []

        layout = QVBoxLayout(self)

        # 1. Table Name
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Table Name:"))
        self.name_input = QLineEdit()
        if table: self.name_input.setText(table.name)
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)

        # 2. Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Tab 1: Columns
        self.tab_columns = QWidget()
        self.setup_columns_tab()
        self.tabs.addTab(self.tab_columns, "Columns")

        # Tab 2: Relationships
        self.tab_fks = QWidget()
        self.setup_fks_tab()
        self.tabs.addTab(self.tab_fks, "Relationships")

        # Buttons
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.validate_and_accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        # Populate Data if Editing
        if table:
            self.populate_columns()
            self.populate_relationships() # <--- NEW: Now we populate relationships

    def setup_columns_tab(self):
        layout = QVBoxLayout(self.tab_columns)
        
        btn_layout = QHBoxLayout()
        self.btn_add_attr = QPushButton("+ Add Column")
        self.btn_remove_attr = QPushButton("- Remove Selected")
        self.btn_add_attr.clicked.connect(lambda: self.add_attribute_row())
        self.btn_remove_attr.clicked.connect(self.remove_attribute_row)
        btn_layout.addWidget(self.btn_add_attr)
        btn_layout.addWidget(self.btn_remove_attr)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.attr_table = QTableWidget()
        self.attr_table.setColumnCount(5)
        self.attr_table.setHorizontalHeaderLabels(["Name", "Type", "PK", "Not Null", "Default"])
        self.attr_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.attr_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.attr_table)

    def setup_fks_tab(self):
        layout = QVBoxLayout(self.tab_fks)
        lbl = QLabel("Create relationships from THIS table to OTHERS:")
        layout.addWidget(lbl)

        btn_layout = QHBoxLayout()
        self.btn_add_fk = QPushButton("+ Add Relationship")
        self.btn_remove_fk = QPushButton("- Remove")
        self.btn_add_fk.clicked.connect(lambda: self.add_fk_row())
        self.btn_remove_fk.clicked.connect(self.remove_fk_row)
        btn_layout.addWidget(self.btn_add_fk)
        btn_layout.addWidget(self.btn_remove_fk)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.fk_table = QTableWidget()
        self.fk_table.setColumnCount(2)
        self.fk_table.setHorizontalHeaderLabels(["Target Table", "Relationship Type"])
        self.fk_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.fk_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.fk_table)

    # --- Populate Logic ---
    def populate_columns(self):
        for attr in self.table.attributes:
            self.add_attribute_row(attr)

    def populate_relationships(self):
        # Fill the second tab with existing relationships where this table is the Source
        for rel in self.current_relationships:
            self.add_fk_row(rel)

    # --- Row Operations ---
    def add_attribute_row(self, attr=None):
        row = self.attr_table.rowCount()
        self.attr_table.insertRow(row)

        self.attr_table.setItem(row, 0, QTableWidgetItem(attr.name if attr else f"col_{row+1}"))
        
        type_combo = QComboBox()
        for t in DataType: type_combo.addItem(t.name)
        if attr: type_combo.setCurrentText(attr.data_type.name)
        self.attr_table.setCellWidget(row, 1, type_combo)

        pk_cb = QCheckBox()
        if attr and attr.is_primary_key: pk_cb.setChecked(True)
        self.attr_table.setCellWidget(row, 2, self.create_centered(pk_cb))

        nn_cb = QCheckBox()
        is_nn = not attr.is_nullable if attr else False
        if is_nn: nn_cb.setChecked(True)
        self.attr_table.setCellWidget(row, 3, self.create_centered(nn_cb))

        def_val = str(attr.default_value) if attr and attr.default_value is not None else ""
        self.attr_table.setItem(row, 4, QTableWidgetItem(def_val))

    def remove_attribute_row(self):
        curr = self.attr_table.currentRow()
        if curr >= 0: self.attr_table.removeRow(curr)

    def add_fk_row(self, rel=None):
        """Adds a row to FK table. If rel is provided, pre-select values."""
        row = self.fk_table.rowCount()
        self.fk_table.insertRow(row)

        # 1. Target Table Combo
        target_combo = QComboBox()
        target_index = -1
        
        for i, t in enumerate(self.available_tables):
            # If editing, allow selecting current target
            # If creating, avoid self-reference in simple UI
            if self.table and t.id == self.table.id:
                pass # Skip self for simplicity
            
            target_combo.addItem(t.name, t.id)
            
            # Check if this is the target of the existing relationship
            if rel and rel.target_table.id == t.id:
                target_index = target_combo.count() - 1

        self.fk_table.setCellWidget(row, 0, target_combo)
        
        # Pre-select target table if editing
        if target_index >= 0:
            target_combo.setCurrentIndex(target_index)

        # 2. Relationship Type Combo
        type_combo = QComboBox()
        # Data: (Display Name, Enum Value String)
        type_combo.addItem("1-N (One to Many)", "1-N")
        type_combo.addItem("1-1 (One to One)", "1-1")
        type_combo.addItem("N-N (Many to Many)", "N-N")
        
        self.fk_table.setCellWidget(row, 1, type_combo)

        # Pre-select type if editing
        if rel:
            # Map enum value to index
            if rel.rel_type == RelationshipType.ONE_TO_MANY:
                type_combo.setCurrentIndex(0)
            elif rel.rel_type == RelationshipType.ONE_TO_ONE:
                type_combo.setCurrentIndex(1)
            elif rel.rel_type == RelationshipType.MANY_TO_MANY:
                type_combo.setCurrentIndex(2)

    def remove_fk_row(self):
        curr = self.fk_table.currentRow()
        if curr >= 0: self.fk_table.removeRow(curr)

    # --- Helpers ---
    def create_centered(self, widget):
        from PySide6.QtWidgets import QWidget
        w = QWidget()
        l = QHBoxLayout(w)
        l.addWidget(widget)
        l.setAlignment(Qt.AlignCenter)
        l.setContentsMargins(0,0,0,0)
        return w

    def get_checkbox_state(self, table, row, col):
        w = table.cellWidget(row, col)
        if w:
            for child in w.children():
                if isinstance(child, QCheckBox): return child.isChecked()
        return False

    def validate_and_accept(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Error", "Table Name required")
            return
        self.accept()

    def get_data(self):
        # Attributes
        attrs = []
        for i in range(self.attr_table.rowCount()):
            name_item = self.attr_table.item(i, 0)
            name = name_item.text().strip() if name_item else f"col_{i}"
            type_str = self.attr_table.cellWidget(i, 1).currentText()
            is_pk = self.get_checkbox_state(self.attr_table, i, 2)
            is_nn = self.get_checkbox_state(self.attr_table, i, 3)
            def_item = self.attr_table.item(i, 4)
            def_val = def_item.text().strip() if def_item else ""
            if def_val == "": def_val = None

            attrs.append({"name": name, "type": type_str, "pk": is_pk, "nullable": not is_nn, "default": def_val})

        # Relationships
        rels = []
        for i in range(self.fk_table.rowCount()):
            target_combo = self.fk_table.cellWidget(i, 0)
            target_id = target_combo.currentData()
            type_combo = self.fk_table.cellWidget(i, 1)
            rel_type = type_combo.currentData()
            if target_id:
                rels.append({"target_id": target_id, "type": rel_type})

        return {"name": self.name_input.text().strip(), "attributes": attrs, "relationships": rels}