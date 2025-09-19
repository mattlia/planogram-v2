import tkinter as tk
from tkinter import ttk

class PlanogramUI:
    def __init__(self, root, load_shelf_callback, update_slot_size_callback, show_all_shelves_callback, save_planogram_callback, filter_shelves_callback,
                 update_product_scale_callback, update_shelf_scale_callback, update_overview_scale_callback):
        self.root = root
        self.load_shelf_callback = load_shelf_callback
        self.update_slot_size_callback = update_slot_size_callback
        self.show_all_shelves_callback = show_all_shelves_callback
        self.save_planogram_callback = save_planogram_callback
        self.filter_shelves_callback = filter_shelves_callback
        self.update_product_scale_callback = update_product_scale_callback
        self.update_shelf_scale_callback = update_shelf_scale_callback
        self.update_overview_scale_callback = update_overview_scale_callback

        # Styling configurations
        self.bg_color = "#F5F6F5"  # Light gray background
        self.accent_color = "#F7F9FA"  # Very light blue-gray for product_inner
        self.text_color = "#333333"  # Dark gray text
        self.border_color = "#D3D3D3"  # Light gray border
        self.button_color = "#B0E0E6"  # Light blue button
        self.canvas_bg_color = "#E8ECEF"  # Light neutral gray for canvases
        self.font = ("Segoe UI", 10)  # Modern font for most elements
        self.button_font = ("Segoe UI", 12, "bold")  # Larger font for buttons
        self.root.configure(bg=self.bg_color)

        # Top frame for dropdowns, scales, and button
        self.top_frame = tk.Frame(self.root, bg=self.bg_color, padx=10, pady=10)
        self.top_frame.pack(fill=tk.X)

        # Shelf Filter dropdown
        tk.Label(self.top_frame, text="Shelf Filter", font=self.font, bg=self.bg_color, fg=self.text_color).pack(side=tk.LEFT, padx=5)
        self.filter_var = tk.StringVar(value="All Shelves")
        self.filter_dropdown = ttk.Combobox(self.top_frame, textvariable=self.filter_var, values=["All Shelves", "Same Levels", "Same Shelves", "Same Side and Aisle"], font=self.font)
        self.filter_dropdown.pack(side=tk.LEFT, padx=5, pady=5)
        self.filter_dropdown.configure(style="Custom.TCombobox")
        self.filter_dropdown.bind('<<ComboboxSelected>>', self.filter_shelves_callback)

        # Shelf Selector dropdown
        tk.Label(self.top_frame, text="Shelf Selector", font=self.font, bg=self.bg_color, fg=self.text_color).pack(side=tk.LEFT, padx=5)
        self.shelf_var = tk.StringVar()
        self.shelf_dropdown = ttk.Combobox(self.top_frame, textvariable=self.shelf_var, font=self.font)
        self.shelf_dropdown.pack(side=tk.LEFT, padx=5, pady=5)
        self.shelf_dropdown.configure(style="Custom.TCombobox")
        self.shelf_dropdown.bind('<<ComboboxSelected>>', self.load_shelf_callback)

        # Slot Count dropdown
        tk.Label(self.top_frame, text="Slot Count", font=self.font, bg=self.bg_color, fg=self.text_color).pack(side=tk.LEFT, padx=5)
        self.slot_size_var = tk.StringVar(value='6')
        self.slot_size_dropdown = ttk.Combobox(self.top_frame, textvariable=self.slot_size_var, values=[str(i) for i in range(1, 11)], font=self.font)
        self.slot_size_dropdown.pack(side=tk.LEFT, padx=5, pady=5)
        self.slot_size_dropdown.configure(style="Custom.TCombobox")
        self.slot_size_dropdown.bind('<<ComboboxSelected>>', self.update_slot_size_callback)

        # Product Scale slider
        tk.Label(self.top_frame, text="Product Scale", font=self.font, bg=self.bg_color, fg=self.text_color).pack(side=tk.LEFT, padx=5)
        self.product_scale_var = tk.DoubleVar(value=1.0)
        self.product_scale = ttk.Scale(self.top_frame, from_=0.5, to=2.0, orient=tk.HORIZONTAL, variable=self.product_scale_var, command=self.update_product_scale_callback, style="Custom.Horizontal.TScale")
        self.product_scale.pack(side=tk.LEFT, padx=5, pady=5)

        # Shelf Scale slider
        tk.Label(self.top_frame, text="Shelf Scale", font=self.font, bg=self.bg_color, fg=self.text_color).pack(side=tk.LEFT, padx=5)
        self.shelf_scale_var = tk.DoubleVar(value=1.0)
        self.shelf_scale = ttk.Scale(self.top_frame, from_=0.5, to=2.0, orient=tk.HORIZONTAL, variable=self.shelf_scale_var, command=self.update_shelf_scale_callback, style="Custom.Horizontal.TScale")
        self.shelf_scale.pack(side=tk.LEFT, padx=5, pady=5)

        # Overview Scale slider
        tk.Label(self.top_frame, text="Overview Scale", font=self.font, bg=self.bg_color, fg=self.text_color).pack(side=tk.LEFT, padx=5)
        self.overview_scale_var = tk.DoubleVar(value=1.0)
        self.overview_scale = ttk.Scale(self.top_frame, from_=0.5, to=2.0, orient=tk.HORIZONTAL, variable=self.overview_scale_var, command=self.update_overview_scale_callback, style="Custom.Horizontal.TScale")
        self.overview_scale.pack(side=tk.LEFT, padx=5, pady=5)

        # Button for All Shelves View
        self.all_shelves_button = tk.Button(self.top_frame, text="View All Shelves", command=self.show_all_shelves_callback, font=self.button_font, bg=self.button_color, fg=self.text_color, relief="raised", borderwidth=2, activebackground="#ADD8E6", padx=10, pady=5)
        self.all_shelves_button.pack(side=tk.LEFT, padx=5, pady=5)

        # Main frame for product and canvas
        self.main_frame = tk.Frame(self.root, bg=self.bg_color)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.main_frame.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=3)

        # Product List canvas
        tk.Label(self.main_frame, text="Product List", font=("Segoe UI", 12, "bold"), bg=self.bg_color, fg=self.text_color).grid(row=0, column=0, sticky='nw', pady=(0, 5))
        self.product_canvas = tk.Canvas(self.main_frame, width=400, bg=self.canvas_bg_color, highlightbackground=self.border_color, highlightthickness=2)
        self.scrollbar = ttk.Scrollbar(self.main_frame, orient="vertical", command=self.product_canvas.yview, style="Custom.Vertical.TScrollbar")
        self.product_canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.grid(row=0, column=1, sticky='ns')
        self.product_canvas.grid(row=0, column=0, sticky='nsew')

        self.product_inner = tk.Frame(self.product_canvas, bg=self.accent_color)
        self.product_canvas.create_window((0, 0), window=self.product_inner, anchor='nw')
        self.product_inner.bind("<Configure>", lambda e: self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all")))

        # Right: Shelf Overview and Current Shelf canvas
        self.right_frame = tk.Frame(self.main_frame, bg=self.bg_color)
        self.right_frame.grid(row=0, column=2, sticky='nsew')
        self.right_frame.rowconfigure(0, weight=1)
        self.right_frame.rowconfigure(1, weight=0)

        # Shelf Overview canvas
        tk.Label(self.right_frame, text="Shelf Overview", font=("Segoe UI", 12, "bold"), bg=self.bg_color, fg=self.text_color).pack(anchor='nw', pady=(0, 5))
        self.overview_canvas = tk.Canvas(self.right_frame, bg=self.canvas_bg_color, highlightbackground=self.border_color, highlightthickness=2)
        self.overview_xscroll = ttk.Scrollbar(self.right_frame, orient="horizontal", command=self.overview_canvas.xview, style="Custom.Horizontal.TScrollbar")
        self.overview_yscroll = ttk.Scrollbar(self.right_frame, orient="vertical", command=self.overview_canvas.yview, style="Custom.Vertical.TScrollbar")
        self.overview_canvas.configure(xscrollcommand=self.overview_xscroll.set, yscrollcommand=self.overview_yscroll.set)
        self.overview_xscroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.overview_yscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.overview_canvas.pack(fill=tk.BOTH, expand=True)

        # Current Shelf canvas
        tk.Label(self.right_frame, text="Current Shelf", font=("Segoe UI", 12, "bold"), bg=self.bg_color, fg=self.text_color).pack(anchor='nw', pady=(5, 5))
        self.shelf_canvas = tk.Canvas(self.right_frame, width=1200, height=300, bg=self.canvas_bg_color, highlightbackground=self.border_color, highlightthickness=2)
        self.shelf_canvas.pack(fill=tk.X)

        # Save button
        self.save_button = tk.Button(self.root, text="Save Planogram", command=self.save_planogram_callback, font=self.button_font, bg=self.button_color, fg=self.text_color, relief="raised", borderwidth=2, activebackground="#ADD8E6", padx=10, pady=5)
        self.save_button.pack(pady=10)

        # Configure styles
        style = ttk.Style()
        style.configure("Custom.TCombobox", font=self.font, background=self.accent_color, fieldbackground=self.accent_color, foreground=self.text_color)
        style.configure("Custom.Horizontal.TScale", background=self.bg_color, troughcolor=self.border_color, slidercolor=self.button_color)
        style.configure("Custom.Vertical.TScrollbar", background=self.bg_color, troughcolor=self.border_color, arrowcolor=self.text_color)
        style.configure("Custom.Horizontal.TScrollbar", background=self.bg_color, troughcolor=self.border_color, arrowcolor=self.text_color)

    def update_shelf_dropdown(self, shelf_locations):
        """Update Shelf Selector dropdown with available locations."""
        self.shelf_dropdown['values'] = shelf_locations