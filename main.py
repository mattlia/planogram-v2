import tkinter as tk
import os
from ui import PlanogramUI
from data import PlanogramData
from canvas_manager import CanvasManager
from drag_drop import DragDropHandler

class PlanogramApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Planogram Designer")
        self.root.state('zoomed')

        # Initialize modules
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.data = PlanogramData(self.script_dir)
        self.ui = PlanogramUI(self.root, self.load_shelf, self.update_slot_size, self.show_all_shelves, self.save_planogram, self.filter_shelves,
                              self.update_product_scale, self.update_shelf_scale, self.update_overview_scale)
        self.canvas_manager = CanvasManager(self.ui, self.data)
        self.drag_drop = DragDropHandler(self.ui, self.data, self.canvas_manager)
        self.canvas_manager.set_drag_drop(self.drag_drop)

        # Populate shelf dropdown with data
        self.ui.update_shelf_dropdown(self.data.get_shelf_locations())

        # Bind drag-and-drop events
        self.root.bind('<Motion>', self.drag_drop.drag_motion)
        self.root.bind('<ButtonRelease-1>', self.drag_drop.drop_global)

    def load_shelf(self, event):
        """Handle shelf selection from dropdown."""
        self.canvas_manager.load_shelf(event)

    def update_slot_size(self, event):
        """Handle slot size change from dropdown."""
        self.canvas_manager.update_slot_size(event)

    def show_all_shelves(self):
        """Open pop-up window with all shelves."""
        self.canvas_manager.show_all_shelves()

    def save_planogram(self):
        """Save the planogram to JSON."""
        self.data.save_planogram()

    def filter_shelves(self, event):
        """Handle filter selection from dropdown."""
        filter_type = self.ui.filter_var.get()
        current_shelf = self.canvas_manager.current_shelf
        filtered_locations = self.data.get_shelf_locations(filter_type=filter_type, current_shelf=current_shelf)
        self.ui.update_shelf_dropdown(filtered_locations)
        # If current shelf is not in filtered list, clear selection
        if current_shelf and current_shelf['shelf_location'] not in filtered_locations:
            self.ui.shelf_var.set('')
            self.canvas_manager.load_shelf(None)

    def update_product_scale(self, event):
        """Handle product scale change from slider."""
        scale_value = self.ui.product_scale_var.get()
        self.canvas_manager.update_product_scale(scale_value)

    def update_shelf_scale(self, event):
        """Handle shelf scale change from slider."""
        scale_value = self.ui.shelf_scale_var.get()
        self.canvas_manager.update_shelf_scale(scale_value)

    def update_overview_scale(self, event):
        """Handle overview scale change from slider."""
        scale_value = self.ui.overview_scale_var.get()
        self.canvas_manager.update_overview_scale(scale_value)

if __name__ == "__main__":
    root = tk.Tk()
    app = PlanogramApp(root)
    root.mainloop()