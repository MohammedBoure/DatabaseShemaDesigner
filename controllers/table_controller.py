# controllers/table_controller.py

class TableController:
    def __init__(self, model, view):
        self.model = model
        self.view = view

    def add_new_table(self):
        """Called when user clicks 'Add Table'"""
        # 1. Get name from dialog (Logic in View)
        # table_name = self.view.show_add_table_dialog()
        # if not table_name: return

        # 2. Update Model
        # new_table = self.model.create_table(table_name)

        # 3. Update View (Draw it on canvas)
        # self.view.canvas.add_table_block(new_table)
        pass
    
    def delete_table(self, table_id):
        # self.model.delete_table(table_id)
        # self.view.canvas.remove_table_block(table_id)
        pass