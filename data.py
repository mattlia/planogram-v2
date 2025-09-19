import pandas as pd
import json
import os
from tkinter import messagebox

class PlanogramData:
    def __init__(self, script_dir):
        self.script_dir = script_dir
        self.shelves = None
        self.products = None
        self.planogram = {}
        self.load_data()

    def load_data(self):
        """Load shelf and product data from Excel files."""
        shelf_file = os.path.join(self.script_dir, 'shelf_assignment.xlsx')
        product_file = os.path.join(self.script_dir, 'product_info.xlsx')

        # Load shelves
        try:
            self.shelves = pd.read_excel(shelf_file)
        except FileNotFoundError:
            messagebox.showerror("Error", f"Could not find 'shelf_assignment.xlsx' in {self.script_dir}")
            raise
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load 'shelf_assignment.xlsx': {str(e)}")
            raise

        # Load products
        try:
            self.products = pd.read_excel(product_file)
        except FileNotFoundError:
            messagebox.showerror("Error", f"Could not find 'product_info.xlsx' in {self.script_dir}")
            raise
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load 'product_info.xlsx': {str(e)}")
            raise

        # Verify required columns
        required_shelf_cols = ['Section', 'Aisle', 'Side', 'Level', 'Shelf', 'Family', 'Category']
        required_product_cols = ['upc', 'brand', 'country of origin', 'storage', 'packing', 'family', 'category', 'image path']
        if not all(col in self.shelves.columns for col in required_shelf_cols):
            messagebox.showerror("Error", f"'shelf_assignment.xlsx' must contain columns: {', '.join(required_shelf_cols)}")
            raise ValueError("Invalid shelf columns")
        if not all(col in self.products.columns for col in required_product_cols):
            messagebox.showerror("Error", f"'product_info.xlsx' must contain columns: {', '.join(required_product_cols)}")
            raise ValueError("Invalid product columns")

        # Create shelf location identifier
        self.shelves['shelf_location'] = self.shelves.apply(
            lambda row: f"{row['Section']}-{row['Aisle']}-{row['Side']}-{row['Level']}-{row['Shelf']}", axis=1)

        # Load saved planogram
        save_file = os.path.join(self.script_dir, 'planogram_save.json')
        if os.path.exists(save_file):
            try:
                with open(save_file, 'r') as f:
                    self.planogram = json.load(f)
            except Exception as e:
                messagebox.showwarning("Warning", f"Failed to load saved planogram: {str(e)}")

    def save_planogram(self):
        """Save the planogram to JSON."""
        save_file = os.path.join(self.script_dir, 'planogram_save.json')
        try:
            with open(save_file, 'w') as f:
                json.dump(self.planogram, f)
            messagebox.showinfo("Success", "Planogram saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save planogram: {str(e)}")

    def get_shelf_locations(self, filter_type=None, current_shelf=None):
        """Return list of shelf locations, optionally filtered."""
        if filter_type is None or filter_type == "All Shelves" or current_shelf is None:
            return list(self.shelves['shelf_location'].unique())
        return self.filter_shelves(filter_type, current_shelf)

    def filter_shelves(self, filter_type, current_shelf):
        """Filter shelves based on the specified filter type and current shelf."""
        if current_shelf is None:
            return list(self.shelves['shelf_location'].unique())

        section = current_shelf['Section']
        aisle = current_shelf['Aisle']
        side = current_shelf['Side']
        level = current_shelf['Level']
        shelf = current_shelf['Shelf']

        if filter_type == "Same Levels":
            mask = (self.shelves['Section'] == section) & \
                   (self.shelves['Aisle'] == aisle) & \
                   (self.shelves['Side'] == side) & \
                   (self.shelves['Level'] == level)
        elif filter_type == "Same Shelves":
            mask = (self.shelves['Section'] == section) & \
                   (self.shelves['Aisle'] == aisle) & \
                   (self.shelves['Side'] == side) & \
                   (self.shelves['Shelf'] == shelf)
        elif filter_type == "Same Side and Aisle":
            mask = (self.shelves['Aisle'] == aisle) & \
                   (self.shelves['Side'] == side)
        else:  # All Shelves
            return list(self.shelves['shelf_location'].unique())

        return list(self.shelves[mask]['shelf_location'].unique())

    def get_shelf_info(self, shelf_loc):
        """Return shelf information for a given location."""
        return self.shelves[self.shelves['shelf_location'] == shelf_loc].iloc[0] if shelf_loc in self.shelves['shelf_location'].values else None

    def get_matching_products(self, family, category):
        """Return products matching the given family and category."""
        mask = pd.Series([True] * len(self.products))
        if not pd.isna(family) and family != '':
            mask &= (self.products['family'] == family)
        if not pd.isna(category) and category != '':
            mask &= (self.products['category'] == category)
        return self.products[mask]

    def get_product_image_path(self, product_id):
        """Return image path for a product."""
        return self.products[self.products['upc'] == product_id]['image path'].iloc[0] if product_id in self.products['upc'].values else None