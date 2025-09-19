import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os
import pandas as pd
import math

class CanvasManager:
    def __init__(self, ui, data):
        self.ui = ui
        self.data = data
        self.drag_drop = None
        self.current_shelf = None
        self.num_slots = 6
        self.slot_width = 1200 / self.num_slots
        self.image_width = int(self.slot_width * 0.9)
        self.product_scale = 1.0  # Scale for Product List canvas
        self.shelf_scale = 1.0   # Scale for Current Shelf canvas
        self.overview_scale = 1.0 # Scale for Shelf Overview canvas
        self.all_shelves_scale = 1.0 # Scale for All Shelves View canvas
        self.shelf_slot_sizes = {}
        self.placed_items = []
        self.product_photos = {}
        self.all_shelves_photos = []  # Store photos for All Shelves View
        self.mini_photos = []  # Store photos for Shelf Overview canvas
        self.image_cache = {}  # Cache for ImageTk.PhotoImage objects
        self.update_grid()

    def set_drag_drop(self, drag_drop):
        """Set the drag_drop handler after initialization."""
        self.drag_drop = drag_drop

    def update_grid(self):
        """Update grid lines on the Current Shelf canvas."""
        self.ui.shelf_canvas.delete('grid')
        for i in range(1, self.num_slots):
            x = i * self.slot_width
            self.ui.shelf_canvas.create_line(x, 0, x, 300, fill='gray', dash=(2, 2), tags='grid')

    def load_image(self, img_path, width, max_height, scale_type):
        """Load and resize an image, using cache if available."""
        # Apply appropriate scale based on canvas type
        scale = {
            'product': self.product_scale,
            'shelf': self.shelf_scale,
            'overview': self.overview_scale,
            'all_shelves': self.all_shelves_scale
        }.get(scale_type, 1.0)
        scaled_width = int(width * scale)
        scaled_max_height = int(max_height * scale)
        cache_key = (img_path, scaled_width, scaled_max_height, scale_type)
        if cache_key in self.image_cache:
            return self.image_cache[cache_key]

        try:
            if not os.path.isabs(img_path):
                img_path = os.path.join(self.data.script_dir, img_path)
            img = Image.open(img_path)
            orig_width, orig_height = img.size
            aspect_ratio = orig_height / orig_width
            img_width = scaled_width
            img_height = int(img_width * aspect_ratio)
            if img_height > scaled_max_height:
                img_height = scaled_max_height
                img_width = int(img_height / aspect_ratio)
            img = img.resize((int(img_width), int(img_height)), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.image_cache[cache_key] = photo
            return photo
        except Exception as e:
            print(f"Error loading image {img_path}: {e}")
            return None

    def update_slot_size(self, event):
        """Handle Slot Count change."""
        new_num_slots = int(self.ui.slot_size_var.get())
        if new_num_slots == self.num_slots:
            return

        self.num_slots = new_num_slots
        self.slot_width = 1200 / self.num_slots
        self.image_width = int(self.slot_width * 0.9)

        if self.current_shelf is not None:
            shelf_loc = self.current_shelf['shelf_location']
            self.shelf_slot_sizes[shelf_loc] = self.num_slots

            new_placed_items = []
            self.ui.shelf_canvas.delete('image')
            for item in self.placed_items:
                try:
                    coords = self.ui.shelf_canvas.coords(item['id'])
                    if not coords:
                        continue
                    x, _ = coords
                    slot_index = int(x / self.slot_width)
                    if slot_index < self.num_slots:
                        new_x = slot_index * self.slot_width + self.slot_width / 2
                        # Reload image with updated scale
                        img_path = self.data.get_product_image_path(item['product'])
                        photo = self.load_image(img_path, self.image_width, 300 * 0.8, 'shelf')
                        if photo:
                            self.product_photos[item['product']] = photo
                            item_id = self.ui.shelf_canvas.create_image(new_x, 150, image=photo, anchor='center', tags='image')
                            if self.drag_drop:
                                self.ui.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=item['product'], iid=item_id: self.drag_drop.start_reposition(pid, iid))
                                self.ui.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=item['product'], iid=item_id: self.drag_drop.handle_release(pid, iid))
                            new_placed_items.append({'id': item_id, 'product': item['product']})
                except Exception as e:
                    print(f"Error updating item {item['product']}: {e}")
            self.placed_items = new_placed_items

            self.save_current()

        self.update_grid()
        self.load_overview()

    def save_current(self):
        """Save current shelf state to planogram."""
        if self.current_shelf is not None:
            shelf_loc = self.current_shelf['shelf_location']
            save_list = []
            for item in self.placed_items[:]:
                try:
                    pos = self.ui.shelf_canvas.coords(item['id'])
                    if pos:
                        save_list.append({'product': item['product'], 'x': pos[0], 'y': pos[1]})
                except Exception as e:
                    print(f"Error saving item {item['product']}: {e}")
            self.data.planogram[shelf_loc] = save_list
            self.data.planogram[shelf_loc + '_slot_size'] = self.num_slots

    def update_product_scale(self, scale_value):
        """Update Product List canvas scale and refresh."""
        self.product_scale = float(scale_value)
        if self.current_shelf is not None:
            shelf_loc = self.current_shelf['shelf_location']
            family = self.current_shelf['Family']
            category = self.current_shelf['Category']

            # Refresh Product List canvas
            for widget in self.ui.product_inner.winfo_children():
                widget.destroy()
            self.product_photos = {}
            if not (pd.isna(family) or family == '') or not (pd.isna(category) or category == ''):
                matching_products = self.data.get_matching_products(family, category)
                # Use a fixed base width for product images, independent of slot width
                base_image_width = 90  # Fixed base width for product images
                left_image_width = base_image_width
                max_height = int(300 * 0.8 / 2)
                canvas_width = self.ui.product_canvas.winfo_width() or 400
                canvas_border = 2
                scrollbar_width = 20
                padx = 5
                scaled_image_width = left_image_width * self.product_scale
                max_cols = max(1, math.floor((canvas_width - 2 * canvas_border - scrollbar_width) / (scaled_image_width + 2 * padx)))
                print(f"Product scale: {self.product_scale}, scaled_image_width: {scaled_image_width}, max_cols: {max_cols}")
                row, col = 0, 0
                for idx, prod_row in matching_products.iterrows():
                    img_path = prod_row['image path']
                    product_id = prod_row['upc']
                    photo = self.load_image(img_path, left_image_width, max_height, 'product')
                    if photo:
                        self.product_photos[product_id] = photo
                        lbl = tk.Label(self.ui.product_inner, image=photo, text=f"{prod_row['brand']} ({prod_row['upc']})", compound='top', bg=self.ui.accent_color, fg=self.ui.text_color, font=self.ui.font)
                        lbl.grid(row=row, column=col, padx=5, pady=5)
                        if self.drag_drop:
                            lbl.bind('<ButtonPress-1>', lambda e, p=product_id, ph=photo: self.drag_drop.start_drag(p, ph))
                        col += 1
                        if col >= max_cols:
                            col = 0
                            row += 1
                    self.ui.root.update()
                self.ui.product_inner.update_idletasks()
                self.ui.product_canvas.configure(scrollregion=self.ui.product_canvas.bbox("all"))

    def update_shelf_scale(self, scale_value):
        """Update Current Shelf canvas scale and refresh."""
        self.shelf_scale = float(scale_value)
        self.image_width = int((1200 / self.num_slots) * 0.9)

        if self.current_shelf is not None:
            shelf_loc = self.current_shelf['shelf_location']
            # Refresh Current Shelf canvas
            new_placed_items = []
            self.ui.shelf_canvas.delete('image')
            if shelf_loc in self.data.planogram:
                for item in self.data.planogram[shelf_loc]:
                    product = item['product']
                    x, y = item['x'], item['y']
                    img_path = self.data.get_product_image_path(product)
                    photo = self.load_image(img_path, self.image_width, 300 * 0.8, 'shelf')
                    if photo:
                        self.product_photos[product] = photo
                        slot_index = min(max(int(x / self.slot_width), 0), self.num_slots - 1)
                        x = slot_index * self.slot_width + self.slot_width / 2
                        img_width = photo.width()
                        if slot_index == self.num_slots - 1:
                            x = min(x, 1200 - img_width / 2)
                        y = 150
                        item_id = self.ui.shelf_canvas.create_image(x, y, image=photo, anchor='center', tags='image')
                        new_placed_items.append({'id': item_id, 'product': product})
                        if self.drag_drop:
                            self.ui.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=product, iid=item_id: self.drag_drop.start_reposition(pid, iid))
                            self.ui.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=product, iid=item_id: self.drag_drop.handle_release(pid, iid))
            self.placed_items = new_placed_items

    def update_overview_scale(self, scale_value):
        """Update Shelf Overview canvas scale and refresh."""
        self.overview_scale = float(scale_value)
        if self.current_shelf is not None:
            # Refresh Shelf Overview canvas
            self.load_overview()

    def load_shelf(self, event):
        """Load selected shelf and its products."""
        self.save_current()
        # Clear both Current Shelf and Shelf Overview canvases
        self.ui.shelf_canvas.delete('all')
        self.ui.overview_canvas.delete('all')
        self.placed_items = []
        self.mini_photos = []  # Clear Shelf Overview photos
        self.image_cache = {}  # Clear image cache when switching shelves
        shelf_loc = self.ui.shelf_var.get() if event else ""
        if not shelf_loc:
            self.current_shelf = None
            for widget in self.ui.product_inner.winfo_children():
                widget.destroy()
            self.ui.product_inner.update_idletasks()
            self.ui.product_canvas.configure(scrollregion=self.ui.product_canvas.bbox("all"))
            self.ui.slot_size_var.set('6')
            self.num_slots = 6
            self.slot_width = 1200 / self.num_slots
            self.image_width = int(self.slot_width * 0.9)
            self.update_grid()
            self.load_overview()
            return

        self.current_shelf = self.data.get_shelf_info(shelf_loc)
        family = self.current_shelf['Family']
        category = self.current_shelf['Category']

        # Set slot size
        if shelf_loc + '_slot_size' in self.data.planogram:
            self.num_slots = self.data.planogram[shelf_loc + '_slot_size']
        elif shelf_loc in self.data.planogram:
            self.num_slots = min(max(len(self.data.planogram[shelf_loc]), 1), 10)
        else:
            self.num_slots = 6
        self.ui.slot_size_var.set(str(self.num_slots))
        self.slot_width = 1200 / self.num_slots
        self.image_width = int(self.slot_width * 0.9)
        self.shelf_slot_sizes[shelf_loc] = self.num_slots
        self.update_grid()

        # Load products
        if (pd.isna(family) or family == '') and (pd.isna(category) or category == ''):
            self.product_photos = {}
            for widget in self.ui.product_inner.winfo_children():
                widget.destroy()
            self.ui.product_inner.update_idletasks()
            self.ui.product_canvas.configure(scrollregion=self.ui.product_canvas.bbox("all"))
        else:
            matching_products = self.data.get_matching_products(family, category)
            for widget in self.ui.product_inner.winfo_children():
                widget.destroy()

            self.product_photos = {}
            # Use a fixed base width for product images, independent of slot width
            base_image_width = 90  # Fixed base width for product images
            left_image_width = base_image_width
            max_height = int(300 * 0.8 / 2)
            canvas_width = self.ui.product_canvas.winfo_width() or 400
            canvas_border = 2  # Canvas border width
            scrollbar_width = 20  # Estimated scrollbar width
            padx = 5  # Horizontal padding
            scaled_image_width = left_image_width * self.product_scale
            max_cols = max(1, math.floor((canvas_width - 2 * canvas_border - scrollbar_width) / (scaled_image_width + 2 * padx)))
            print(f"Product scale: {self.product_scale}, scaled_image_width: {scaled_image_width}, max_cols: {max_cols}")
            row, col = 0, 0
            for idx, prod_row in matching_products.iterrows():
                img_path = prod_row['image path']
                product_id = prod_row['upc']
                photo = self.load_image(img_path, left_image_width, max_height, 'product')
                if photo:
                    self.product_photos[product_id] = photo
                    lbl = tk.Label(self.ui.product_inner, image=photo, text=f"{prod_row['brand']} ({prod_row['upc']})", compound='top', bg=self.ui.accent_color, fg=self.ui.text_color, font=self.ui.font)
                    lbl.grid(row=row, column=col, padx=5, pady=5)
                    if self.drag_drop:
                        lbl.bind('<ButtonPress-1>', lambda e, p=product_id, ph=photo: self.drag_drop.start_drag(p, ph))
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                self.ui.root.update()

            self.ui.product_inner.update_idletasks()
            self.ui.product_canvas.configure(scrollregion=self.ui.product_canvas.bbox("all"))

        # Load shelf items
        self.ui.shelf_canvas.delete('image')
        self.placed_items = []
        if shelf_loc in self.data.planogram:
            for item in self.data.planogram[shelf_loc]:
                product = item['product']
                x, y = item['x'], item['y']
                img_path = self.data.get_product_image_path(product)
                photo = self.load_image(img_path, self.image_width, 300 * 0.8, 'shelf')
                if photo:
                    self.product_photos[product] = photo
                    slot_index = min(max(int(x / self.slot_width), 0), self.num_slots - 1)
                    x = slot_index * self.slot_width + self.slot_width / 2
                    img_width = photo.width()
                    if slot_index == self.num_slots - 1:
                        x = min(x, 1200 - img_width / 2)
                    y = 150
                    item_id = self.ui.shelf_canvas.create_image(x, y, image=photo, anchor='center', tags='image')
                    self.placed_items.append({'id': item_id, 'product': item['product']})
                    if self.drag_drop:
                        self.ui.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=product, iid=item_id: self.drag_drop.start_reposition(pid, iid))
                        self.ui.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=product, iid=item_id: self.drag_drop.handle_release(pid, iid))

        self.load_overview()

    def show_all_shelves(self):
        """Open a full-screen window showing All Shelves View."""
        if self.current_shelf is None:
            tk.messagebox.showwarning("Warning", "Please select a shelf first.")
            return

        all_shelves_window = tk.Toplevel(self.ui.root)
        all_shelves_window.title("All Shelves View")
        all_shelves_window.state('zoomed')
        all_shelves_window.configure(bg=self.ui.bg_color)

        # Top frame for scale slider
        top_frame = tk.Frame(all_shelves_window, bg=self.ui.bg_color, padx=10, pady=10)
        top_frame.pack(fill=tk.X)

        # All Shelves Scale slider
        tk.Label(top_frame, text="All Shelves Scale", font=self.ui.font, bg=self.ui.bg_color, fg=self.ui.text_color).pack(side=tk.LEFT, padx=5)
        all_shelves_scale_var = tk.DoubleVar(value=self.all_shelves_scale)
        all_shelves_scale = ttk.Scale(top_frame, from_=0.5, to=2.0, orient=tk.HORIZONTAL, variable=all_shelves_scale_var, style="Custom.Horizontal.TScale")
        all_shelves_scale.pack(side=tk.LEFT, padx=5, pady=5)

        # All Shelves View canvas
        tk.Label(all_shelves_window, text="All Shelves View", font=("Segoe UI", 12, "bold"), bg=self.ui.bg_color, fg=self.ui.text_color).pack(anchor='nw', pady=(5, 5))
        all_shelves_canvas = tk.Canvas(all_shelves_window, bg=self.ui.canvas_bg_color, highlightbackground=self.ui.border_color, highlightthickness=2)
        x_scrollbar = ttk.Scrollbar(all_shelves_window, orient="horizontal", command=all_shelves_canvas.xview, style="Custom.Horizontal.TScrollbar")
        y_scrollbar = ttk.Scrollbar(all_shelves_window, orient="vertical", command=all_shelves_canvas.yview, style="Custom.Vertical.TScrollbar")
        all_shelves_canvas.configure(xscrollcommand=x_scrollbar.set, yscrollcommand=y_scrollbar.set)
        x_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        y_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        all_shelves_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        def refresh_all_shelves(event):
            """Refresh the All Shelves View canvas with the new scale."""
            self.all_shelves_scale = float(all_shelves_scale_var.get())
            # Clear previous photos and canvas
            print(f"Clearing all_shelves_photos, length before: {len(self.all_shelves_photos)}")
            self.all_shelves_photos = []
            all_shelves_canvas.delete('all')
            print(f"Length after: {len(self.all_shelves_photos)}")

            # Redraw the canvas
            section = self.current_shelf['Section']
            aisle = self.current_shelf['Aisle']
            side = self.current_shelf['Side']
            group = self.data.shelves[(self.data.shelves['Section'] == section) & 
                                     (self.data.shelves['Aisle'] == aisle) & 
                                     (self.data.shelves['Side'] == side)]
            group_levels = sorted(group['Level'].unique())
            group_shelves = sorted(group['Shelf'].unique())

            num_levels = len(group_levels)
            num_shelves = len(group_shelves)
            if num_levels == 0 or num_shelves == 0:
                all_shelves_canvas.configure(scrollregion=(0, 0, 0, 0))
                return

            available_height = all_shelves_window.winfo_screenheight() - 100 - top_frame.winfo_height()
            dpi = self.ui.root.winfo_fpixels('1i')
            # Base shelf width and height, increased to accommodate 10 slots
            base_mini_shelf_width = int(5.0 * dpi)  # 5 inches for 10 slots
            base_mini_level_height = max(min(available_height // num_levels, 150), 75)  # Increased base height
            # Scale both width and height with all_shelves_scale
            mini_shelf_width = max(int(base_mini_shelf_width * self.all_shelves_scale), int(2.5 * dpi))  # Minimum 2.5 inches
            mini_level_height = max(int(base_mini_level_height * self.all_shelves_scale), 50)
            overview_width = num_shelves * mini_shelf_width
            overview_height = num_levels * mini_level_height + 20  # Extra padding for label

            # Draw horizontal lines for each level
            for level_index in range(num_levels):
                y = (num_levels - level_index) * mini_level_height
                all_shelves_canvas.create_line(0, y, overview_width, y, fill='gray', dash=(2, 2), tags='shelf_line')

            # Draw vertical lines for each shelf
            for shelf_index in range(1, num_shelves):
                x = shelf_index * mini_shelf_width
                all_shelves_canvas.create_line(x, 0, x, overview_height, fill='gray', dash=(2, 2), tags='shelf_separator')

            # Draw common label
            common_label = f"Section: {section}, Aisle: {aisle}, Side: {side}"
            all_shelves_canvas.create_text(overview_width / 2, overview_height - 10, text=common_label, anchor='s', font=self.ui.font, fill=self.ui.text_color)

            # Draw shelves and items
            for level_index, level in enumerate(group_levels):
                y_start = (num_levels - level_index - 1) * mini_level_height
                for shelf_index, shelf in enumerate(group_shelves):
                    shelf_loc = f"{section}-{aisle}-{side}-{level}-{shelf}"
                    slot_size = self.shelf_slot_sizes.get(shelf_loc, self.data.planogram.get(shelf_loc + '_slot_size', 6))
                    self.shelf_slot_sizes[shelf_loc] = slot_size
                    mini_slot_width = mini_shelf_width / slot_size
                    mini_image_width = int(mini_slot_width * 0.9)
                    x_start = shelf_index * mini_shelf_width

                    # Draw shelf label
                    label_text = f"L:{level} S:{shelf}"
                    all_shelves_canvas.create_text(x_start + 5, y_start + 10, text=label_text, anchor='nw', font=self.ui.font, fill=self.ui.text_color)

                    if shelf_loc in self.data.planogram:
                        for item in self.data.planogram[shelf_loc]:
                            orig_x, orig_y = item['x'], item['y']
                            slot_index = min(max(int(orig_x / (1200 / slot_size)), 0), slot_size - 1)
                            if slot_index >= slot_size:
                                continue
                            mini_x = x_start + slot_index * mini_slot_width + mini_slot_width / 2
                            mini_y = y_start + mini_level_height / 2
                            product = item['product']
                            img_path = self.data.get_product_image_path(product)
                            mini_photo = self.load_image(img_path, mini_image_width, mini_level_height * 0.8, 'all_shelves')
                            if mini_photo:
                                all_shelves_canvas.create_image(mini_x, mini_y, image=mini_photo, anchor='center')
                                self.all_shelves_photos.append(mini_photo)
                                print(f"Image {img_path} at ({mini_x}, {mini_y}) for shelf {shelf_loc}, "
                                      f"image_size=({mini_photo.width()}, {mini_photo.height()}), "
                                      f"shelf=({x_start}, {x_start + mini_shelf_width}, {y_start}, {y_start + mini_level_height})")
                    print(f"Shelf {shelf_loc}: width={mini_shelf_width}, height={mini_level_height}, slot_width={mini_slot_width}, image_width={mini_image_width}")
                self.ui.root.update()

            # Update scroll region
            all_shelves_canvas.configure(scrollregion=(0, 0, overview_width, overview_height))
            print(f"All Shelves scale: {self.all_shelves_scale}, overview_width: {overview_width}, overview_height: {overview_height}")

        # Bind the scale slider to refresh the canvas
        all_shelves_scale.bind('<B1-Motion>', refresh_all_shelves)
        all_shelves_scale.bind('<ButtonRelease-1>', refresh_all_shelves)

        # Initial render
        refresh_all_shelves(None)

    def load_overview(self):
        """Load Shelf Overview canvas for all levels of the selected shelf."""
        if self.current_shelf is None:
            self.ui.overview_canvas.delete('all')
            self.ui.overview_canvas.configure(scrollregion=(0, 0, 0, 0))
            return

        section = self.current_shelf['Section']
        aisle = self.current_shelf['Aisle']
        side = self.current_shelf['Side']
        current_shelf = self.current_shelf['Shelf']

        # Fetch all levels for the selected shelf
        group = self.data.shelves[(self.data.shelves['Section'] == section) & 
                                 (self.data.shelves['Aisle'] == aisle) & 
                                 (self.data.shelves['Side'] == side) & 
                                 (self.data.shelves['Shelf'] == current_shelf)]
        group_levels = sorted(group['Level'].unique())
        num_levels = len(group_levels)
        if num_levels == 0:
            self.ui.overview_canvas.delete('all')
            self.ui.overview_canvas.configure(scrollregion=(0, 0, 0, 0))
            return

        available_height = self.ui.overview_canvas.winfo_height() or 300
        mini_level_height = max(min(available_height // num_levels, 100), 50)
        overview_height = num_levels * mini_level_height
        overview_width = 1200

        # Clear previous photos and canvas
        self.mini_photos = []
        self.ui.overview_canvas.delete('all')

        # Draw horizontal lines for each level (Level 1 at bottom)
        for level_index in range(num_levels):
            y = (num_levels - level_index) * mini_level_height
            self.ui.overview_canvas.create_line(0, y, overview_width, y, fill='gray', dash=(2, 2), tags='shelf_line')

        common_label = f"Section: {section}, Aisle: {aisle}, Side: {side}"
        self.ui.overview_canvas.create_text(overview_width / 2, overview_height - 10, text=common_label, anchor='s', font=self.ui.font, fill=self.ui.text_color)

        for level_index, level in enumerate(group_levels):
            # Place Level 1 at bottom, higher levels above
            y_start = (num_levels - level_index - 1) * mini_level_height
            shelf_loc = f"{section}-{aisle}-{side}-{level}-{current_shelf}"
            slot_size = self.shelf_slot_sizes.get(shelf_loc, self.data.planogram.get(shelf_loc + '_slot_size', 6))
            self.shelf_slot_sizes[shelf_loc] = slot_size
            mini_slot_width = 1200 / slot_size
            mini_image_width = int(mini_slot_width * 0.9)
            label_text = f"L:{level} S:{current_shelf}"
            self.ui.overview_canvas.create_text(5, y_start + 10, text=label_text, anchor='nw', font=self.ui.font, fill=self.ui.text_color)

            if shelf_loc in self.data.planogram:
                for item in self.data.planogram[shelf_loc]:
                    orig_x, orig_y = item['x'], item['y']
                    slot_index = min(max(int(orig_x / (1200 / slot_size)), 0), slot_size - 1)
                    if slot_index >= slot_size:
                        continue
                    mini_x = slot_index * mini_slot_width + mini_slot_width / 2
                    mini_y = y_start + mini_level_height / 2
                    product = item['product']
                    img_path = self.data.get_product_image_path(product)
                    mini_photo = self.load_image(img_path, mini_image_width, mini_level_height * 0.8, 'overview')
                    if mini_photo:
                        self.ui.overview_canvas.create_image(mini_x, mini_y, image=mini_photo, anchor='center')
                        self.mini_photos.append(mini_photo)
            self.ui.root.update()

        self.ui.overview_canvas.configure(scrollregion=(0, 0, overview_width, overview_height))