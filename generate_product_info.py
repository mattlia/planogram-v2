import tkinter as tk
from tkinter import filedialog
import pandas as pd
import os

def generate_product_info():
    root = tk.Tk()
    root.withdraw()  # Hide the main window

    # Ask user to select the folder containing product images
    folder_path = filedialog.askdirectory(title="Select Folder with Product Images")
    if not folder_path:
        print("No folder selected. Exiting.")
        return

    # Supported image extensions (case-insensitive)
    image_extensions = ('.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff')

    # List all image files in the folder
    image_files = [f for f in os.listdir(folder_path) if f.lower().endswith(image_extensions)]

    if not image_files:
        print("No image files found in the selected folder.")
        return

    # Prepare data for DataFrame
    data = []
    for img in image_files:
        # Extract UPC from filename (without extension)
        upc, _ = os.path.splitext(img)
        
        # Use absolute path for 'image path'
        image_path = os.path.abspath(os.path.join(folder_path, img))
        
        # Append row with blank fields
        data.append({
            'upc': upc,
            'brand': '',
            'country of origin': '',
            'storage': '',
            'packing': '',
            'family': '',
            'category': '',
            'image path': image_path
        })

    # Create DataFrame and save to Excel in the same directory as the script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_file = os.path.join(script_dir, 'product_info.xlsx')
    df = pd.DataFrame(data)
    try:
        df.to_excel(output_file, index=False)
        print(f"product_info.xlsx generated successfully at: {output_file}")
    except Exception as e:
        print(f"Error saving product_info.xlsx: {str(e)}")

if __name__ == "__main__":
    generate_product_info()