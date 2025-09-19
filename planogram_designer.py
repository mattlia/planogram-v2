import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
from PIL import Image, ImageTk
import json
import os
import numpy as np

class PlanogramApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Planogram Designer")
        self.root.state('zoomed')  # Maximize the window

        # Get the directory of the script
        self.script_dir = os.path.dirname(os.path.abspath(__file__))

        # Define file paths for .xlsx files
        shelf_file = os.path.join(self.script_dir, 'shelf_assignment.xlsx')
        product_file = os.path.join(self.script_dir, 'product_info.xlsx')

        # Load data with error handling
        try:
            self.shelves = pd.read_excel(shelf_file)
        except FileNotFoundError:
            messagebox.showerror("Error", f"Could not find 'shelf_assignment.xlsx' in {self.script_dir}")
            self.root.quit()
            return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load 'shelf_assignment.xlsx': {str(e)}")
            self.root.quit()
            return

        try:
            self.products = pd.read_excel(product_file)
        except FileNotFoundError:
            messagebox.showerror("Error", f"Could not find 'product_info.xlsx' in {self.script_dir}")
            self.root.quit()
            return
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load 'product_info.xlsx': {str(e)}")
            self.root.quit()
            return

        # Verify required columns with exact case
        required_shelf_cols = ['Section', 'Aisle', 'Side', 'Level', 'Shelf', 'Family', 'Category']
        required_product_cols = ['upc', 'brand', 'country of origin', 'storage', 'packing', 'family', 'category', 'image path']
        if not all(col in self.shelves.columns for col in required_shelf_cols):
            messagebox.showerror("Error", f"'shelf_assignment.xlsx' must contain columns: {', '.join(required_shelf_cols)}")
            self.root.quit()
            return
        if not all(col in self.products.columns for col in required_product_cols):
            messagebox.showerror("Error", f"'product_info.xlsx' must contain columns: {', '.join(required_product_cols)}")
            self.root.quit()
            return

        # Create a unique shelf location identifier
        self.shelves['shelf_location'] = self.shelves.apply(
            lambda row: f"{row['Section']}-{row['Aisle']}-{row['Side']}-{row['Level']}-{row['Shelf']}", axis=1)

        # Load saved planogram if exists
        save_file = os.path.join(self.script_dir, 'planogram_save.json')
        if os.path.exists(save_file):
            try:
                with open(save_file, 'r') as f:
                    self.planogram = json.load(f)
            except Exception as e:
                messagebox.showwarning("Warning", f"Failed to load saved planogram: {str(e)}")
        else:
            self.planogram = {}

        # Top frame for dropdowns and button
        self.top_frame = tk.Frame(root)
        self.top_frame.pack(fill=tk.X, padx=10, pady=5)

        # Shelf dropdown
        self.shelf_var = tk.StringVar()
        self.shelf_dropdown = ttk.Combobox(self.top_frame, textvariable=self.shelf_var, values=list(self.shelves['shelf_location'].unique()))
        self.shelf_dropdown.pack(side=tk.LEFT, padx=5, pady=5)
        self.shelf_dropdown.bind('<<ComboboxSelected>>', self.load_shelf)

        # Slot size dropdown
        self.slot_size_var = tk.StringVar(value='6')  # Default 6 slots
        self.slot_size_dropdown = ttk.Combobox(self.top_frame, textvariable=self.slot_size_var, values=[str(i) for i in range(1, 11)])
        self.slot_size_dropdown.pack(side=tk.LEFT, padx=5, pady=5)
        self.slot_size_dropdown.bind('<<ComboboxSelected>>', self.update_slot_size)

        # Button for full-screen shelves window
        self.all_shelves_button = tk.Button(self.top_frame, text="View All Shelves", command=self.show_all_shelves)
        self.all_shelves_button.pack(side=tk.LEFT, padx=5, pady=5)

        # Main frame for product and canvas
        self.main_frame = tk.Frame(root)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.main_frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=3)

        # Left: Product list with scroll
        self.product_canvas = tk.Canvas(self.main_frame)
        scrollbar = ttk.Scrollbar(self.main_frame, orient="vertical", command=self.product_canvas.yview)
        self.product_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky='ns')
        self.product_canvas.grid(row=0, column=0, sticky='nsew')

        self.product_inner = tk.Frame(self.product_canvas)
        self.product_canvas.create_window((0, 0), window=self.product_inner, anchor='nw')
        self.product_inner.bind("<Configure>", lambda e: self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all")))

        # Right: Overview and shelf canvas
        self.right_frame = tk.Frame(self.main_frame)
        self.right_frame.grid(row=0, column=2, sticky='nsew')
        self.right_frame.rowconfigure(0, weight=1)
        self.right_frame.rowconfigure(1, weight=0)

        # Overview canvas with scrollbars
        self.overview_canvas = tk.Canvas(self.right_frame, bg='white', borderwidth=2, relief='solid')
        self.overview_xscroll = ttk.Scrollbar(self.right_frame, orient="horizontal", command=self.overview_canvas.xview)
        self.overview_yscroll = ttk.Scrollbar(self.right_frame, orient="vertical", command=self.overview_canvas.yview)
        self.overview_canvas.configure(xscrollcommand=self.overview_xscroll.set, yscrollcommand=self.overview_yscroll.set)
        self.overview_xscroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.overview_yscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.overview_canvas.pack(fill=tk.BOTH, expand=True)

        # Shelf canvas at bottom
        self.shelf_canvas = tk.Canvas(self.right_frame, width=1200, height=300, bg='white', borderwidth=2, relief='solid')
        self.shelf_canvas.pack(fill=tk.X)

        # Initialize slot size
        self.num_slots = 6  # Default
        self.slot_width = 1200 / self.num_slots
        self.image_width = int(self.slot_width * 0.9)  # 90% of slot width
        self.shelf_slot_sizes = {}  # Store slot sizes per shelf
        self.update_grid()

        # Save button
        self.save_button = tk.Button(root, text="Save Planogram", command=self.save_planogram)
        self.save_button.pack(pady=10)

        self.current_shelf = None
        self.placed_items = []
        self.product_photos = {}
        self.drag_product = None
        self.drag_window = None
        self.drag_photo = None
        self.drag_item_id = None
        self.drag_start_x = 0
        self.drag_start_y = 0

        # Bind global mouse events for drag
        self.root.bind('<Motion>', self.drag_motion)
        self.root.bind('<ButtonRelease-1>', self.drop_global)

    def update_grid(self):
        """Update the grid lines on the shelf canvas based on num_slots."""
        self.shelf_canvas.delete('grid')
        for i in range(1, self.num_slots):
            x = i * self.slot_width
            self.shelf_canvas.create_line(x, 0, x, 300, fill='gray', dash=(2, 2), tags='grid')

    def update_slot_size(self, event):
        """Handle slot size change from dropdown."""
        new_num_slots = int(self.slot_size_var.get())
        if new_num_slots == self.num_slots:
            return

        self.num_slots = new_num_slots
        self.slot_width = 1200 / self.num_slots
        self.image_width = int(self.slot_width * 0.9)

        # Update slot size for current shelf
        if self.current_shelf is not None:
            shelf_loc = self.current_shelf['shelf_location']
            self.shelf_slot_sizes[shelf_loc] = self.num_slots

            # Remove items in slots beyond new_num_slots
            new_placed_items = []
            self.shelf_canvas.delete('image')
            for item in self.placed_items:
                try:
                    coords = self.shelf_canvas.coords(item['id'])
                    if not coords:
                        continue
                    x, _ = coords
                    slot_index = int(x / self.slot_width)
                    if slot_index < self.num_slots:
                        new_x = slot_index * self.slot_width + self.slot_width / 2
                        img_width = self.product_photos[item['product']].width()
                        if slot_index == self.num_slots - 1:
                            new_x = min(new_x, 1200 - img_width / 2)
                        item_id = self.shelf_canvas.create_image(new_x, 150, image=self.product_photos[item['product']], anchor='center', tags='image')
                        self.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=item['product'], iid=item_id: self.start_reposition(e, pid, iid))
                        self.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=item['product'], iid=item_id: self.handle_release(e, pid, iid))
                        new_placed_items.append({'id': item_id, 'product': item['product']})
                except Exception as e:
                    print(f"Error updating item {item['product']}: {e}")
            self.placed_items = new_placed_items

            # Update planogram
            self.save_current()

        self.update_grid()
        self.load_overview()

    def save_current(self):
        if self.current_shelf is not None:
            shelf_loc = self.current_shelf['shelf_location']
            save_list = []
            for item in self.placed_items[:]:
                try:
                    pos = self.shelf_canvas.coords(item['id'])
                    if pos:
                        save_list.append({'product': item['product'], 'x': pos[0], 'y': pos[1]})
                except Exception as e:
                    print(f"Error saving item {item['product']}: {e}")
            self.planogram[shelf_loc] = save_list
            self.planogram[shelf_loc + '_slot_size'] = self.num_slots

    def load_image(self, img_path, width, max_height):
        try:
            if not os.path.isabs(img_path):
                img_path = os.path.join(self.script_dir, img_path)
            img = Image.open(img_path)
            orig_width, orig_height = img.size
            aspect_ratio = orig_height / orig_width
            img_width = width
            img_height = int(img_width * aspect_ratio)
            if img_height > max_height:
                img_height = max_height
                img_width = int(img_height / aspect_ratio)
            img = img.resize((int(img_width), int(img_height)), Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception as e:
            print(f"Error loading image {img_path}: {e}")
            return None

    def load_shelf(self, event):
        self.save_current()
        shelf_loc = self.shelf_var.get()
        if not shelf_loc:
            self.current_shelf = None
            self.shelf_canvas.delete('image')
            self.placed_items = []
            for widget in self.product_inner.winfo_children():
                widget.destroy()
            self.product_inner.update_idletasks()
            self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all"))
            self.slot_size_var.set('6')  # Reset to default
            self.num_slots = 6
            self.slot_width = 1200 / self.num_slots
            self.image_width = int(self.slot_width * 0.9)
            self.update_grid()
            self.load_overview()
            return

        self.current_shelf = self.shelves[self.shelves['shelf_location'] == shelf_loc].iloc[0]
        family = self.current_shelf['Family']
        category = self.current_shelf['Category']

        # Set slot size based on saved value or number of items
        if shelf_loc + '_slot_size' in self.planogram:
            self.num_slots = self.planogram[shelf_loc + '_slot_size']
        elif shelf_loc in self.planogram:
            self.num_slots = min(max(len(self.planogram[shelf_loc]), 1), 10)  # Count items, clamp to 1–10
        else:
            self.num_slots = 6  # Default
        self.slot_size_var.set(str(self.num_slots))
        self.slot_width = 1200 / self.num_slots
        self.image_width = int(self.slot_width * 0.9)
        self.shelf_slot_sizes[shelf_loc] = self.num_slots
        self.update_grid()

        # Check if both Family and Category are NaN or empty
        if (pd.isna(family) or family == '') and (pd.isna(category) or category == ''):
            self.product_photos = {}
            for widget in self.product_inner.winfo_children():
                widget.destroy()
            self.product_inner.update_idletasks()
            self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all"))
        else:
            # Filter products
            mask = pd.Series([True] * len(self.products))
            if not pd.isna(family) and family != '':
                mask &= (self.products['family'] == family)
            if not pd.isna(category) and category != '':
                mask &= (self.products['category'] == category)
            matching_products = self.products[mask]

            # Clear product inner
            for widget in self.product_inner.winfo_children():
                widget.destroy()

            # Load product images
            self.product_photos = {}
            left_image_width = self.image_width / 2
            max_height = int(300 * 0.8 / 2)
            row, col = 0, 0
            max_cols = 5
            for idx, prod_row in matching_products.iterrows():
                img_path = prod_row['image path']
                product_id = prod_row['upc']
                photo = self.load_image(img_path, left_image_width, max_height)
                if photo:
                    self.product_photos[product_id] = photo
                    lbl = tk.Label(self.product_inner, image=photo, text=f"{prod_row['brand']} ({prod_row['upc']})", compound='top')
                    lbl.grid(row=row, column=col, padx=5, pady=5)
                    lbl.bind('<ButtonPress-1>', lambda e, p=product_id, ph=photo: self.start_drag(e, p, ph))
                    col += 1
                    if col >= max_cols:
                        col = 0
                        row += 1
                self.root.update()  # Keep GUI responsive

            # Update product scroll region
            self.product_inner.update_idletasks()
            self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all"))

        # Clear shelf canvas images
        self.shelf_canvas.delete('image')
        self.placed_items = []
        if shelf_loc in self.planogram:
            for item in self.planogram[shelf_loc]:
                product = item['product']
                x, y = item['x'], item['y']
                photo = self.product_photos.get(product)
                if photo:
                    slot_index = min(max(int(x / self.slot_width), 0), self.num_slots - 1)
                    x = slot_index * self.slot_width + self.slot_width / 2
                    img_width = photo.width()
                    if slot_index == self.num_slots - 1:
                        x = min(x, 1200 - img_width / 2)
                    y = 150
                    item_id = self.shelf_canvas.create_image(x, y, image=photo, anchor='center', tags='image')
                    self.placed_items.append({'id': item_id, 'product': product})
                    self.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=product, iid=item_id: self.start_reposition(e, pid, iid))
                    self.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=product, iid=item_id: self.handle_release(e, pid, iid))

        self.load_overview()

    def show_all_shelves(self):
        """Open a full-screen window showing all shelves for the current Section, Aisle, and Side."""
        if self.current_shelf is None:
            messagebox.showwarning("Warning", "Please select a shelf first.")
            return

        # Create a new full-screen window
        all_shelves_window = tk.Toplevel(self.root)
        all_shelves_window.title("All Shelves View")
        all_shelves_window.state('zoomed')

        # Create canvas with scrollbars
        all_shelves_canvas = tk.Canvas(all_shelves_window, bg='white', borderwidth=2, relief='solid')
        x_scrollbar = ttk.Scrollbar(all_shelves_window, orient="horizontal", command=all_shelves_canvas.xview)
        y_scrollbar = ttk.Scrollbar(all_shelves_window, orient="vertical", command=all_shelves_canvas.yview)
        all_shelves_canvas.configure(xscrollcommand=x_scrollbar.set, yscrollcommand=y_scrollbar.set)
        x_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        y_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        all_shelves_canvas.pack(fill=tk.BOTH, expand=True)

        # Get shelves for the current Section, Aisle, and Side
        section = self.current_shelf['Section']
        aisle = self.current_shelf['Aisle']
        side = self.current_shelf['Side']
        group = self.shelves[(self.shelves['Section'] == section) & 
                            (self.shelves['Aisle'] == aisle) & 
                            (self.shelves['Side'] == side)]
        group_levels = sorted(group['Level'].unique())
        group_shelves = sorted(group[group['Level'] == group_levels[0]]['Shelf'].unique())

        num_levels = len(group_levels)
        num_shelves = len(group_shelves)
        if num_levels == 0 or num_shelves == 0:
            all_shelves_canvas.configure(scrollregion=(0, 0, 0, 0))
            return

        # Calculate level height and canvas width
        available_height = all_shelves_window.winfo_screenheight() - 100  # Account for decorations
        mini_level_height = max(min(available_height // num_levels, 100), 50)  # Clamp between 50 and 100
        overview_height = num_levels * mini_level_height
        dpi = self.root.winfo_fpixels('1i')  # Pixels per inch
        mini_shelf_width = int(2.5 * dpi)  # 2.5 inches per shelf
        overview_width = num_shelves * mini_shelf_width

        # Draw horizontal shelf lines
        all_shelves_canvas.delete('all')
        for level_index in range(num_levels):
            y = (num_levels - level_index) * mini_level_height
            all_shelves_canvas.create_line(0, y, overview_width, y, fill='gray', dash=(2, 2), tags='shelf_line')

        # Draw vertical lines between shelves
        for shelf_index in range(1, num_shelves):
            x = shelf_index * mini_shelf_width
            all_shelves_canvas.create_line(x, 0, x, overview_height, fill='gray', dash=(2, 2), tags='shelf_separator')

        # Add common label at bottom
        common_label = f"Section: {section}, Aisle: {aisle}, Side: {side}"
        all_shelves_canvas.create_text(overview_width / 2, overview_height - 10, text=common_label, anchor='s', font=("Arial", 8))

        for level_index, level in enumerate(group_levels):
            y_start = (num_levels - 1 - level_index) * mini_level_height  # Bottom-to-top
            for shelf_index, shelf in enumerate(group_shelves):
                shelf_loc = f"{section}-{aisle}-{side}-{level}-{shelf}"
                slot_size = self.shelf_slot_sizes.get(shelf_loc, 6) if shelf_loc in self.planogram else 6
                mini_slot_width = mini_shelf_width / slot_size
                x_start = shelf_index * mini_shelf_width

                # Add shelf label (Level and Shelf)
                label_text = f"L:{level} S:{shelf}"
                all_shelves_canvas.create_text(x_start + 5, y_start + 10, text=label_text, anchor='nw', font=("Arial", 8))

                if shelf_loc in self.planogram:
                    scale = mini_slot_width / (1200 / slot_size)
                    mini_image_width = int(mini_slot_width * 0.9)  # 90% of slot width
                    for item in self.planogram[shelf_loc]:
                        orig_x, orig_y = item['x'], item['y']
                        slot_index = min(max(int(orig_x / (1200 / slot_size)), 0), slot_size - 1)
                        if slot_index >= slot_size:
                            continue
                        mini_x = x_start + slot_index * mini_slot_width + mini_slot_width / 2
                        mini_y = y_start + mini_level_height / 2
                        product = item['product']
                        img_path = self.products[self.products['upc'] == product]['image path'].iloc[0]
                        mini_photo = self.load_image(img_path, mini_image_width, mini_level_height * 0.8)
                        if mini_photo:
                            all_shelves_canvas.create_image(mini_x, mini_y, image=mini_photo, anchor='center')
                            if not hasattr(self, 'all_shelves_photos'):
                                self.all_shelves_photos = []
                            self.all_shelves_photos.append(mini_photo)
            self.root.update()  # Keep GUI responsive

        all_shelves_canvas.configure(scrollregion=(0, 0, overview_width, overview_height))

    def load_overview(self):
        if self.current_shelf is None:
            self.overview_canvas.delete('all')
            self.overview_canvas.configure(scrollregion=(0, 0, 0, 0))
            return

        section = self.current_shelf['Section']
        aisle = self.current_shelf['Aisle']
        side = self.current_shelf['Side']
        current_shelf = self.current_shelf['Shelf']

        # Filter for shelves with the same Section, Aisle, Side, and Shelf across all Levels
        group = self.shelves[(self.shelves['Section'] == section) & 
                            (self.shelves['Aisle'] == aisle) & 
                            (self.shelves['Side'] == side) & 
                            (self.shelves['Shelf'] == current_shelf)]
        self.group_levels = sorted(group['Level'].unique())  # All levels for this shelf

        num_levels = len(self.group_levels)
        if num_levels == 0:
            self.overview_canvas.delete('all')
            self.overview_canvas.configure(scrollregion=(0, 0, 0, 0))
            return

        # Calculate level height based on available canvas height
        available_height = self.overview_canvas.winfo_height() or 300  # Fallback to 300 if not yet rendered
        mini_level_height = max(min(available_height // num_levels, 100), 50)  # Clamp between 50 and 100
        overview_height = num_levels * mini_level_height
        overview_width = 1200  # Fixed width for one shelf

        self.overview_canvas.delete('all')

        # Draw horizontal shelf lines
        for level_index in range(num_levels):
            y = (num_levels - level_index) * mini_level_height
            self.overview_canvas.create_line(0, y, overview_width, y, fill='gray', dash=(2, 2), tags='shelf_line')

        # Add common label at bottom
        common_label = f"Section: {section}, Aisle: {aisle}, Side: {side}"
        self.overview_canvas.create_text(overview_width / 2, overview_height - 10, text=common_label, anchor='s', font=("Arial", 8))

        for level_index, level in enumerate(self.group_levels):
            y_start = (num_levels - 1 - level_index) * mini_level_height  # Bottom-to-top
            shelf_loc = f"{section}-{aisle}-{side}-{level}-{current_shelf}"
            slot_size = self.shelf_slot_sizes.get(shelf_loc, 6) if shelf_loc in self.planogram else 6
            mini_slot_width = 1200 / slot_size
            scale = mini_slot_width / (1200 / slot_size)
            mini_image_width = int(mini_slot_width * 0.9)  # 90% of slot width

            # Add shelf label (Level and Shelf)
            label_text = f"L:{level} S:{current_shelf}"
            self.overview_canvas.create_text(5, y_start + 10, text=label_text, anchor='nw', font=("Arial", 8))

            if shelf_loc in self.planogram:
                for item in self.planogram[shelf_loc]:
                    orig_x, orig_y = item['x'], item['y']
                    slot_index = min(max(int(orig_x / (1200 / slot_size)), 0), slot_size - 1)
                    if slot_index >= slot_size:
                        continue
                    mini_x = slot_index * mini_slot_width + mini_slot_width / 2
                    mini_y = y_start + mini_level_height / 2
                    product = item['product']
                    img_path = self.products[self.products['upc'] == product]['image path'].iloc[0]
                    mini_photo = self.load_image(img_path, mini_image_width, mini_level_height * 0.8)
                    if mini_photo:
                        self.overview_canvas.create_image(mini_x, mini_y, image=mini_photo, anchor='center')
                        if not hasattr(self, 'mini_photos'):
                            self.mini_photos = []
                        self.mini_photos.append(mini_photo)
            self.root.update()  # Keep GUI responsive

        self.overview_canvas.configure(scrollregion=(0, 0, overview_width, overview_height))

    def start_drag(self, event, product, photo):
        self.drag_product = product
        self.drag_photo = photo
        self.drag_item_id = None
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root

        # Create a floating drag window
        self.drag_window = tk.Toplevel(self.root)
        self.drag_window.overrideredirect(True)
        self.drag_window.attributes('-alpha', 0.7)
        drag_label = tk.Label(self.drag_window, image=photo)
        drag_label.pack()
        x = self.root.winfo_pointerx()
        y = self.root.winfo_pointery()
        self.drag_window.geometry(f"+{x}+{y}")

    def start_reposition(self, event, product_id, item_id):
        self.drag_product = product_id
        self.drag_item_id = item_id
        self.drag_photo = self.product_photos.get(product_id)
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root

        # Create a floating drag window
        self.drag_window = tk.Toplevel(self.root)
        self.drag_window.overrideredirect(True)
        self.drag_window.attributes('-alpha', 0.7)
        drag_label = tk.Label(self.drag_window, image=self.drag_photo)
        drag_label.pack()
        x = self.root.winfo_pointerx()
        y = self.root.winfo_pointery()
        self.drag_window.geometry(f"+{x}+{y}")

    def drag_motion(self, event):
        if self.drag_window:
            x = self.root.winfo_pointerx()
            y = self.root.winfo_pointery()
            self.drag_window.geometry(f"+{x}+{y}")

    def drop_global(self, event):
        if self.drag_product and self.drag_window:
            self.drag_window.destroy()
            self.drag_window = None

            # Check if drop is over the shelf canvas
            drop_widget = self.shelf_canvas.winfo_containing(event.x_root, event.y_root)
            if drop_widget == self.shelf_canvas and self.current_shelf is not None:
                if self.drag_item_id:  # Repositioning existing item
                    self.reposition_item(event, self.drag_product, self.drag_item_id)
                else:  # New item being dropped
                    self.drop(event)
            # If dropped over product canvas, remove item
            elif self.product_canvas.winfo_containing(event.x_root, event.y_root) and self.drag_item_id:
                self.remove_item_from_canvas(self.drag_product, self.drag_item_id)
            self.drag_product = None
            self.drag_item_id = None

    def drop(self, event):
        if self.drag_product and self.current_shelf is not None:
            product = self.drag_product

            # Check if product matches shelf
            family = self.current_shelf['Family']
            category = self.current_shelf['Category']
            prod_row = self.products[self.products['upc'] == product].iloc[0]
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

            # Calculate slot index
            canvas_x = event.x_root - self.shelf_canvas.winfo_rootx()
            canvas_x = max(0, min(canvas_x, self.shelf_canvas.winfo_width()))
            slot_index = min(max(int(canvas_x / self.slot_width), 0), self.num_slots - 1)
            x = slot_index * self.slot_width + self.slot_width / 2
            img_width = self.product_photos[product].width()
            if slot_index == self.num_slots - 1:
                x = min(x, 1200 - img_width / 2)
            y = 150
            print(f"Drop at event.x_root: {event.x_root}, canvas_rootx: {self.shelf_canvas.winfo_rootx()}, canvas_x: {canvas_x}, slot_index: {slot_index}, x: {x}")

            # Check if slot is occupied
            for item in self.placed_items[:]:
                try:
                    item_x, _ = self.shelf_canvas.coords(item['id'])
                    if abs(item_x - x) < self.slot_width / 2:
                        self.shelf_canvas.delete(item['id'])
                        self.placed_items.remove(item)
                except Exception as e:
                    print(f"Error checking item {item['product']}: {e}")
                    self.placed_items.remove(item)

            # Place new item
            photo = self.product_photos[product]
            item_id = self.shelf_canvas.create_image(x, y, image=photo, anchor='center', tags='image')
            self.placed_items.append({'id': item_id, 'product': product})
            self.shelf_canvas.tag_bind(item_id, '<ButtonPress-1>', lambda e, pid=product, iid=item_id: self.start_reposition(e, pid, iid))
            self.shelf_canvas.tag_bind(item_id, '<ButtonRelease-1>', lambda e, pid=product, iid=item_id: self.handle_release(e, pid, iid))
            self.drag_product = None
            self.load_overview()

    def reposition_item(self, event, product_id, item_id):
        # Calculate slot index
        canvas_x = event.x_root - self.shelf_canvas.winfo_rootx()
        canvas_x = max(0, min(canvas_x, self.shelf_canvas.winfo_width()))
        slot_index = min(max(int(canvas_x / self.slot_width), 0), self.num_slots - 1)
        new_x = slot_index * self.slot_width + self.slot_width / 2
        img_width = self.product_photos[product_id].width()
        if slot_index == self.num_slots - 1:
            new_x = min(new_x, 1200 - img_width / 2)
        y = 150
        print(f"Reposition at event.x_root: {event.x_root}, canvas_rootx: {self.shelf_canvas.winfo_rootx()}, canvas_x: {canvas_x}, slot_index: {slot_index}, new_x: {new_x}")

        # Check if slot is occupied
        for item in self.placed_items[:]:
            if item['id'] != item_id:
                try:
                    item_x, _ = self.shelf_canvas.coords(item['id'])
                    if abs(item_x - new_x) < self.slot_width / 2:
                        self.shelf_canvas.delete(item['id'])
                        self.placed_items.remove(item)
                except Exception as e:
                    print(f"Error checking item {item['product']}: {e}")
                    self.placed_items.remove(item)

        # Move item
        self.shelf_canvas.coords(item_id, new_x, y)
        self.load_overview()

    def handle_release(self, event, product_id, item_id):
        if self.drag_window:
            self.drag_window.destroy()
            self.drag_window = None
            dx = abs(event.x_root - self.drag_start_x)
            dy = abs(event.y_root - self.drag_start_y)
            if dx < 5 and dy < 5:
                self.remove_item_from_canvas(product_id, item_id)
            self.drag_product = None
            self.drag_item_id = None

    def remove_item_from_canvas(self, product_id, item_id):
        self.shelf_canvas.delete(item_id)
        self.placed_items = [item for item in self.placed_items if item['id'] != item_id]
        self.drag_product = None
        self.load_overview()

    def save_planogram(self):
        self.save_current()
        save_file = os.path.join(self.script_dir, 'planogram_save.json')
        try:
            with open(save_file, 'w') as f:
                json.dump(self.planogram, f)
            messagebox.showinfo("Success", "Planogram saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save planogram: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = PlanogramApp(root)
    root.mainloop()