import tkinter as tk
from tkinter import messagebox
import pandas as pd

class DragDropHandler:
    def __init__(self, ui, data, canvas_manager):
        self.ui = ui
        self.data = data
        self.canvas_manager = canvas_manager
        self.drag_product = None
        self.drag_photo = None
        self.drag_item_id = None
        self.drag_window = None
        self.drag_start_x = 0
        self.drag_start_y = 0

    def start_drag(self, product, photo):
        """Start dragging a product from the product list."""
        self.drag_product = product
        self.drag_photo = photo
        self.drag_item_id = None
        self.drag_start_x = self.ui.root.winfo_pointerx()
        self.drag_start_y = self.ui.root.winfo_pointery()

        self.drag_window = tk.Toplevel(self.ui.root)
        self.drag_window.overrideredirect(True)
        self.drag_window.attributes('-alpha', 0.7)
        drag_label = tk.Label(self.drag_window, image=photo)
        drag_label.pack()
        x = self.ui.root.winfo_pointerx()
        y = self.ui.root.winfo_pointery()
        self.drag_window.geometry(f"+{x}+{y}")

    def start_reposition(self, product_id, item_id):
        """Start repositioning an item on the shelf canvas."""
        self.drag_product = product_id
        self.drag_item_id = item_id
        self.drag_photo = self.canvas_manager.product_photos.get(product_id)
        self.drag_start_x = self.ui.root.winfo_pointerx()
        self.drag_start_y = self.ui.root.winfo_pointery()

        self.drag_window = tk.Toplevel(self.ui.root)
        self.drag_window.overrideredirect(True)
        self.drag_window.attributes('-alpha', 0.7)
        drag_label = tk.Label(self.drag_window, image=self.drag_photo)
        drag_label.pack()
        x = self.ui.root.winfo_pointerx()
        y = self.ui.root.winfo_pointery()
        self.drag_window.geometry(f"+{x}+{y}")

    def drag_motion(self, event):
        """Handle mouse motion during drag."""
        if self.drag_window:
            x = self.ui.root.winfo_pointerx()
            y = self.ui.root.winfo_pointery()
            self.drag_window.geometry(f"+{x}+{y}")

    def drop_global(self, event):
        """Handle drop event."""
        if self.drag_product and self.drag_window:
            self.drag_window.destroy()
            self.drag_window = None

            drop_widget = self.ui.shelf_canvas.winfo_containing(event.x_root, event.y_root)
            if drop_widget == self.ui.shelf_canvas and self.canvas_manager.current_shelf is not None:
                if self.drag_item_id:
                    self.reposition_item(event, self.drag_product, self.drag_item_id)
                else:
                    self.drop(event)
            elif self.ui.product_canvas.winfo_containing(event.x_root, event.y_root) and self.drag_item_id:
                self.remove_item_from_canvas(self.drag_product, self.drag_item_id)
            self.drag_product = None
            self.drag_item_id = None

    def drop(self, event):
        """Handle dropping a new item on the shelf canvas."""
        if self.drag_product and self.canvas_manager.current_shelf is not None:
            product = self.drag_product
            family = self.canvas_manager.current_shelf['Family']
            category = self.canvas_manager.current_shelf['Category']
            prod_row = self.data.products[self.data.products['upc'] == product].iloc[0]
            prod_family = prod_row['family']
            prod_category = prod_row['category']

            match = True
            if not pd.isna(family) and family != '' and family != prod_family:
                match = False
            if not pd.isna(category) and category != '' and category != prod_category:
                match = False

            if not match:
                messagebox.showwarning("Warning", "Product does not match shelf family/category. Drop cancelled.")
                self.drag_product = None
                return

            canvas_x = event.x_root - self.ui.shelf_canvas.winfo_rootx()
            canvas_x = max(0, min(canvas_x, self.ui.shelf_canvas.winfo_width()))
            slot_index = min(max(int(canvas_x / self.canvas_manager.slot_width), 0), self.canvas_manager.num_slots - 1)
            x = slot_index * self.canvas_manager.slot_width + self.canvas_manager.slot_width / 2
            img_width = self.canvas_manager.product_photos[product].width()
            if slot_index == self.canvas_manager.num_slots - 1:
                x = min(x, 1200 - img_width / 2)
            y = 150
            print(f"Drop at event.x_root: {event.x_root}, canvas_rootx: {self.ui.shelf_canvas.winfo_rootx()}, canvas_x: {canvas_x}, slot_index: {slot_index}, x: {x}")

            for item in self.canvas_manager.placed_items[:]:
                try:
                    item_x, _ = self.ui.shelf_canvas.coords(item['id'])
                    if abs(item_x - x) < self.canvas_manager.slot_width / 2:
                        self.ui.shelf_canvas.delete(item['id'])
                        self.canvas_manager.placed_items.remove(item)
                except Exception as e:
                    print(f"Error checking item {item['product']}: {e}")
                    self.canvas_manager.placed_items.remove(item)

            photo = self.canvas_manager.product_photos[product]
            item_id = self.ui.shelf_canvas.create_image(x, y, image=photo, anchor='center', tags='image')
            self.canvas_manager.placed_items.append({'id': item_id, 'product': product})
            if self.canvas_manager.drag_drop:
                self.ui.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=product, iid=item_id: self.start_reposition(pid, iid))
                self.ui.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=product, iid=item_id: self.handle_release(pid, iid))
            self.canvas_manager.save_current()
            self.drag_product = None
            self.canvas_manager.load_overview()

    def reposition_item(self, event, product_id, item_id):
        """Reposition an item on the shelf canvas."""
        canvas_x = event.x_root - self.ui.shelf_canvas.winfo_rootx()
        canvas_x = max(0, min(canvas_x, self.ui.shelf_canvas.winfo_width()))
        slot_index = min(max(int(canvas_x / self.canvas_manager.slot_width), 0), self.canvas_manager.num_slots - 1)
        new_x = slot_index * self.canvas_manager.slot_width + self.canvas_manager.slot_width / 2
        img_width = self.canvas_manager.product_photos[product_id].width()
        if slot_index == self.canvas_manager.num_slots - 1:
            new_x = min(new_x, 1200 - img_width / 2)
        y = 150
        print(f"Reposition at event.x_root: {event.x_root}, canvas_rootx: {self.ui.shelf_canvas.winfo_rootx()}, canvas_x: {canvas_x}, slot_index: {slot_index}, new_x: {new_x}")

        for item in self.canvas_manager.placed_items[:]:
            if item['id'] != item_id:
                try:
                    item_x, _ = self.ui.shelf_canvas.coords(item['id'])
                    if abs(item_x - new_x) < self.canvas_manager.slot_width / 2:
                        self.ui.shelf_canvas.delete(item['id'])
                        self.canvas_manager.placed_items.remove(item)
                except Exception as e:
                    print(f"Error checking item {item['product']}: {e}")
                    self.canvas_manager.placed_items.remove(item)

        self.ui.shelf_canvas.coords(item_id, new_x, y)
        self.canvas_manager.save_current()
        self.canvas_manager.load_overview()

    def handle_release(self, product_id, item_id):
        """Handle release of an item during drag."""
        if self.drag_window:
            self.drag_window.destroy()
            self.drag_window = None
            dx = abs(self.ui.root.winfo_pointerx() - self.drag_start_x)
            dy = abs(self.ui.root.winfo_pointery() - self.drag_start_y)
            if dx < 5 and dy < 5:
                self.remove_item_from_canvas(product_id, item_id)
            self.drag_product = None
            self.drag_item_id = None

    def remove_item_from_canvas(self, product_id, item_id):
        """Remove an item from the shelf canvas."""
        self.ui.shelf_canvas.delete(item_id)
        self.canvas_manager.placed_items = [item for item in self.canvas_manager.placed_items if item['id'] != item_id]
        self.canvas_manager.save_current()
        self.drag_product = None
        self.canvas_manager.load_overview()