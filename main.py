import os
import duckdb
import logging
import queue
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
import tkinter as tk
import pandas as pd
import numpy as np
import re
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Configuration: Professional Light Theme
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# --- 1. Internal DB Logger (Audits all SQL actions) ---
class DuckDBLogHandler(logging.Handler):
    def __init__(self, connection):
        super().__init__()
        self.con = connection
        self.con.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
                level VARCHAR, 
                message TEXT
            )
        """)

    def emit(self, record):
        try:
            self.con.execute("INSERT INTO system_logs (level, message) VALUES (?, ?)", 
                             (record.levelname, self.format(record)))
        except: pass

# --- 2. Main Studio Application ---
class MKWranglerStudio(ctk.CTk):
    def __init__(self, db_path="analysis_data.db"):
            super().__init__()
            self.title("MK Wrangler Studio Pro - Full Edition")
            self.geometry("1600x1000")
            
            # Core State & DuckDB Connection
            self.db_path = db_path
            self.con = duckdb.connect(database=db_path)
            self.current_df = pd.DataFrame()
            self.insight_cards = []
            self.query_queue = queue.Queue()
            self.query_history = []
            self.history_file = ".query_history.txt"
            
            # Setup Logging
            self.logger = logging.getLogger("WranglerStudio")
            self.logger.setLevel(logging.INFO)
            self.logger.addHandler(DuckDBLogHandler(self.con))
    
            self.setup_ui()
            self.refresh_catalog()
            
            self._load_history()
            self.update_history_view()
    
            self.logger.info("Application Session Initialized.")
            self.bind("<F5>", self.run_query)
            self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- LEFT SIDEBAR: Operations & Catalog ---
        self.sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="WRANGLER STUDIO", font=("Arial", 18, "bold")).pack(pady=20)
        
        # Tab view for Catalog and History
        self.tab_view = ctk.CTkTabview(self.sidebar)
        self.tab_view.pack(fill="x", expand=False, padx=10)
        self.tab_view.add("Catalog")
        self.tab_view.add("History")

        # Catalog Tab
        self.table_list = ctk.CTkTextbox(self.tab_view.tab("Catalog"), height=200, font=("Consolas", 12))
        self.table_list.pack(fill="both", expand=True)
        
        # History Tab
        self.history_frame = ctk.CTkScrollableFrame(self.tab_view.tab("History"), label_text="Query History (Newest First)", height=200)
        self.history_frame.pack(fill="both", expand=True)

        ctk.CTkButton(self.sidebar, text="🔄 Refresh Catalog", command=self.refresh_catalog, fg_color="#3498db").pack(fill="x", padx=25, pady=5)

        # Regex Helper Section
        ctk.CTkLabel(self.sidebar, text="REGEX SEARCH", font=("Arial", 12, "bold")).pack(pady=(20, 5))
        self.reg_col = ctk.CTkEntry(self.sidebar, placeholder_text="Column Name")
        self.reg_col.pack(pady=2, padx=20, fill="x")
        self.reg_pat = ctk.CTkEntry(self.sidebar, placeholder_text="Regex Pattern")
        self.reg_pat.pack(pady=2, padx=20, fill="x")
        ctk.CTkButton(self.sidebar, text="🔍 Apply Regex Search", command=self.apply_regex_query, fg_color="#e67e22").pack(pady=5, padx=20, fill="x")

        # Cleaning Tools
        ctk.CTkLabel(self.sidebar, text="DATA CLEANING", font=("Arial", 12, "bold")).pack(pady=(20, 5))
        ctk.CTkButton(self.sidebar, text="✂ Remove Duplicates", command=self.remove_duplicates, fg_color="#e74c3c").pack(pady=2, padx=20, fill="x")
        ctk.CTkButton(self.sidebar, text="🧹 Drop Null Rows", command=self.drop_nulls, fg_color="#e74c3c").pack(pady=2, padx=20, fill="x")

        # --- MAIN WORKSPACE ---
        self.main_area = ctk.CTkFrame(self, fg_color="#f5f6f7")
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=2, pady=2)
        
        # Toolbar
        self.toolbar = ctk.CTkFrame(self.main_area, height=45, fg_color="#ffffff")
        self.toolbar.pack(fill="x", side="top", padx=10, pady=5)
        ctk.CTkButton(self.toolbar, text="📂 Import Data", width=100, command=self.import_to_db).pack(side="left", padx=5)
        ctk.CTkButton(self.toolbar, text="📤 Export CSV", width=100, fg_color="#2980b9", command=self.export_to_csv).pack(side="left", padx=5)
        ctk.CTkButton(self.toolbar, text="⚗️ Transform Data", width=140, fg_color="#8e44ad", command=self.open_transform_studio).pack(side="left", padx=5)
        ctk.CTkButton(self.toolbar, text="🔥 Analysis Dashboard", width=160, fg_color="#d35400", command=self.generate_profile).pack(side="left", padx=5)
        
        self.status_label = ctk.CTkLabel(self.toolbar, text="Ready", text_color="black")
        self.status_label.pack(side="right", padx=15)

        # INSIGHT HEADER: Mini-Histograms (Scrollable)
        self.dashboard_scroll = ctk.CTkScrollableFrame(self.main_area, height=195, orientation="horizontal", fg_color="#ffffff", border_width=1)
        self.dashboard_scroll.pack(fill="x", padx=10, pady=5)

        # SQL QUERY EDITOR
        ctk.CTkLabel(self.main_area, text="SQL QUERY EDITOR", font=("Arial", 11, "bold"), text_color="gray").pack(anchor="w", padx=15)
        self.sql_input = ctk.CTkTextbox(self.main_area, height=150, font=("Consolas", 14), border_width=1)
        self.sql_input.pack(fill="x", padx=10, pady=5)
        self.sql_input.insert("1.0", "SELECT * FROM system_logs ORDER BY timestamp DESC LIMIT 50;")
        self.execute_button = ctk.CTkButton(self.main_area, text="▶ EXECUTE SQL (F5)", command=self.run_query, fg_color="#27ae60")
        self.execute_button.pack(anchor="w", padx=10, pady=(0, 10))

        # RESULT GRID
        self.grid_container = ctk.CTkFrame(self.main_area)
        self.grid_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.tree_y = ttk.Scrollbar(self.grid_container, orient="vertical")
        self.tree_x = ttk.Scrollbar(self.grid_container, orient="horizontal")
        self.tree = ttk.Treeview(self.grid_container, selectmode="extended", 
                                 yscrollcommand=self.tree_y.set, xscrollcommand=self.tree_x.set)
        self.tree_y.config(command=self.tree.yview); self.tree_x.config(command=self.tree.xview)
        self.tree_y.pack(side="right", fill="y"); self.tree_x.pack(side="bottom", fill="x")
        self.tree.pack(fill="both", expand=True)

    # --- Feature: Excel Sheet Picker ---
    def select_sheet_popup(self, sheets):
        selection = tk.StringVar(value=sheets[0])
        pop = ctk.CTkToplevel(self)
        pop.title("Select Sheet")
        pop.geometry("300x180")
        pop.attributes("-topmost", True)
        ctk.CTkLabel(pop, text="Choose Sheet:").pack(pady=10)
        combo = ctk.CTkComboBox(pop, values=sheets, variable=selection)
        combo.pack(pady=10)
        ctk.CTkButton(pop, text="Load", command=pop.destroy).pack(pady=15)
        self.wait_window(pop)
        return selection.get()

    # --- Feature: Logic Methods ---
    def apply_regex_query(self):
        col, pat = self.reg_col.get(), self.reg_pat.get()
        tbl = self.get_active_table_name()
        if col and pat and tbl:
            query = f"SELECT * FROM {tbl} WHERE regexp_matches({col}, '{pat}');"
            self.sql_input.delete("1.0", "end")
            self.sql_input.insert("1.0", query)
            self.run_query()

    def create_insight_card(self, col_name, data):
        card = ctk.CTkFrame(self.dashboard_scroll, width=220, height=170, fg_color="#ffffff", border_width=1)
        card.pack(side="left", padx=5)
        ctk.CTkLabel(card, text=col_name, font=("Arial", 12, "bold"), text_color="#2980b9").pack(pady=2)
        
        nulls, u_count = data.isnull().sum(), data.nunique()
        ctk.CTkLabel(card, text=f"Missing: {nulls} | Unique: {u_count}", font=("Arial", 10)).pack()

        fig, ax = plt.subplots(figsize=(2.0, 0.9), dpi=80)
        fig.patch.set_facecolor('#ffffff')
        ax.set_facecolor('#ffffff')
        try:
            if pd.api.types.is_numeric_dtype(data):
                data.hist(ax=ax, bins=15, color='#3498db', grid=False)
            else:
                data.value_counts().head(10).plot(kind='bar', ax=ax, color='#3498db')
        except: pass
        ax.axis('off'); plt.tight_layout(pad=0)
        canvas = FigureCanvasTkAgg(fig, master=card)
        canvas.draw(); canvas.get_tk_widget().pack(pady=5)
        return card

    def run_query(self, event=None):
        query = self.sql_input.get("1.0", "end-1c").strip()
        if not query: return

        self.status_label.configure(text="Executing query...")
        self.execute_button.configure(state="disabled", text="Executing...")
        self.update_idletasks()

        thread = threading.Thread(
            target=self._execute_query_worker,
            args=(query, self.db_path, self.query_queue)
        )
        thread.daemon = True
        thread.start()

        self.after(100, self._check_query_queue)

    def _execute_query_worker(self, query, db_path, q):
        try:
            con = duckdb.connect(database=db_path)
            result_df = con.execute(query).df()
            con.close()
            q.put(result_df)
        except Exception as e:
            q.put(e)

    def _check_query_queue(self):
        try:
            result = self.query_queue.get_nowait()

            self.execute_button.configure(state="normal", text="▶ EXECUTE SQL (F5)")
            if isinstance(result, pd.DataFrame):
                # Update main view
                self.current_df = result
                self.update_studio_view()
                self.status_label.configure(text=f"Success! Rows: {len(self.current_df)}")
                
                # Log query to console and history
                query_text = self.sql_input.get("1.0", "end-1c").strip()
                self.logger.info(f"Query Executed: {query_text[:50]}")
                if query_text not in self.query_history:
                    self.query_history.append(query_text)
                    if len(self.query_history) > 50: # Limit history size
                        self.query_history.pop(0)
                    self.update_history_view()

            elif isinstance(result, Exception):
                self.status_label.configure(text="Query failed!")
                messagebox.showerror("SQL Error", str(result))
                self.logger.error(f"Query Failed: {result}")

        except queue.Empty:
            self.after(100, self._check_query_queue)

    def update_history_view(self):
        # Clear existing widgets in history frame
        for widget in self.history_frame.winfo_children():
            widget.destroy()

        # Add queries from history (in reverse order, newest first)
        for query_text in reversed(self.query_history):
            def make_command(q):
                return lambda: self.sql_input.delete("1.0", "end") or self.sql_input.insert("1.0", q)

            item_frame = ctk.CTkFrame(self.history_frame, fg_color="transparent")
            
            display_text = (query_text[:60] + '...') if len(query_text) > 60 else query_text
            display_text = display_text.replace('\n', ' ')

            query_label = ctk.CTkLabel(item_frame, text=display_text, anchor="w", font=("Consolas", 11))
            query_label.pack(side="left", fill="x", expand=True, padx=(5, 2))
            
            insert_button = ctk.CTkButton(item_frame, text="▶", width=20, command=make_command(query_text))
            insert_button.pack(side="right", padx=(2, 5))
            
            item_frame.pack(fill="x", expand=True, pady=3)

    def update_studio_view(self):
        # Update Insights
        for c in self.insight_cards: c.destroy()
        self.insight_cards = []
        for col in self.current_df.columns[:12]:
            self.insight_cards.append(self.create_insight_card(col, self.current_df[col]))

        # Update Grid
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = list(self.current_df.columns)
        self.tree["show"] = "headings"
        for col in self.current_df.columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=160, stretch=False)
        for _, row in self.current_df.head(2000).iterrows():
            self.tree.insert("", "end", values=list(row))

    def _get_table_name_from_user(self, suggested_name):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Enter Table Name")
        dialog.geometry("400x160")
        dialog.grab_set()

        result = [None] # Use a list to allow modification by inner function

        ctk.CTkLabel(dialog, text="Enter a name for the new table:", font=("Arial", 14)).pack(padx=20, pady=10)
        
        entry = ctk.CTkEntry(dialog, width=360)
        entry.insert(0, suggested_name)
        entry.pack(padx=20)
        entry.focus()
        entry.icursor(ctk.END)

        def on_ok(event=None):
            name = entry.get().strip()
            if not name:
                messagebox.showwarning("Invalid Name", "Table name cannot be empty.", parent=dialog)
                return
            result[0] = name
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=20)
        ctk.CTkButton(button_frame, text="Cancel", command=on_cancel, fg_color="gray50").pack(side="right", padx=5)
        ctk.CTkButton(button_frame, text="OK", command=on_ok).pack(side="right", padx=5)
        
        dialog.bind("<Return>", on_ok)
        self.wait_window(dialog)
        return result[0]

    def import_to_db(self):
        path = filedialog.askopenfilename(filetypes=[
            ("CSV & Excel Files", "*.csv *.xlsx *.xls"),
            ("All files", "*.*")
        ])
        if not path:
            return

        suggested_name = os.path.splitext(os.path.basename(path))[0].replace(" ", "_").replace("-", "_")
        t_name = self._get_table_name_from_user(suggested_name)

        if not t_name:
            self.logger.info("Import cancelled by user.")
            return
        
        self.logger.info(f"Starting import of '{os.path.basename(path)}' into table '{t_name}'.")
        self.status_label.configure(text=f"Importing {os.path.basename(path)}...")
        self.update_idletasks()

        ext = path.lower()
        try:
            rows_imported = 0
            cols_imported = 0
            
            if ext.endswith(('.xlsx', '.xls')):
                engine = 'xlrd' if ext.endswith('.xls') else 'openpyxl'
                xl = pd.ExcelFile(path, engine=engine)
                sheet = xl.sheet_names[0]
                if len(xl.sheet_names) > 1:
                    sheet = self.select_sheet_popup(xl.sheet_names)
                
                self.logger.info(f"Reading sheet '{sheet}' from Excel file.")
                df = pd.read_excel(path, sheet_name=sheet, engine=engine)
                rows_imported, cols_imported = df.shape

                self.con.register('tmp_df', df)
                self.con.execute(f"CREATE OR REPLACE TABLE {t_name} AS SELECT * FROM tmp_df")
                self.con.unregister('tmp_df')
            else: # Assuming CSV or other delimited file
                self.con.execute(f"CREATE OR REPLACE TABLE {t_name} AS SELECT * FROM read_csv_auto('{path}');")
                # Get row and column counts after import for CSVs
                rows_imported = self.con.execute(f"SELECT COUNT(*) FROM {t_name}").fetchone()[0]
                cols_imported = len(self.con.execute(f"DESCRIBE {t_name}").fetchall())


            log_msg = f"Import success: Loaded {rows_imported} rows and {cols_imported} columns into table '{t_name}'."
            self.logger.info(log_msg)
            
            self.sql_input.delete("1.0", "end")
            self.sql_input.insert("1.0", f"SELECT * FROM {t_name}")
            self.run_query() # This will update status label upon completion
            self.refresh_catalog()
            messagebox.showinfo("Success", f"Successfully imported '{os.path.basename(path)}' into table '{t_name}'.")
        
        except Exception as e:
            error_msg = f"Import failed for '{path}': {e}"
            self.logger.error(error_msg)
            self.status_label.configure(text="Import failed.")
            messagebox.showerror("Import Error", str(e))

    def generate_profile(self):
        if self.current_df.empty:
            messagebox.showinfo("Info", "The current data view is empty. Please execute a query first.")
            return
            
        df = self.current_df
        active_table = self.get_active_table_name() or 'current query'

        # --- Chart State ---
        chart_details = {'fig': None, 'ax': None, 'canvas': None}

        # --- Window Setup ---
        report_win = ctk.CTkToplevel(self)
        report_win.title(f"Analysis Dashboard for: {active_table}")
        report_win.geometry("1600x950")
        report_win.attributes("-topmost", True)
        report_win.grid_columnconfigure(0, weight=1)
        report_win.grid_rowconfigure(1, weight=1)

        # --- Top Frame: Summary Stats ---
        summary_frame = ctk.CTkFrame(report_win, height=300)
        summary_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        summary_frame.grid_columnconfigure(0, weight=1)
        summary_frame.grid_rowconfigure(1, weight=1)
        
        ctk.CTkButton(summary_frame, text="🔥 Show Correlation Heatmap", 
                      command=lambda: show_corr(), fg_color="#c0392b").pack(anchor="w", side="top", padx=10, pady=5)
        
        rep_tree = ttk.Treeview(summary_frame, show="headings")
        rep_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- Bottom Frame: Visualizations & Customization ---
        viz_frame = ctk.CTkFrame(report_win, fg_color="#f0f0f0")
        viz_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        viz_frame.grid_columnconfigure(0, weight=3) # Chart Area
        viz_frame.grid_columnconfigure(1, weight=1) # Customization Area
        viz_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(viz_frame, text="Select a column to visualize or view the default heatmap", font=("Arial", 16, "bold"), text_color="#333").grid(row=0, column=0, columnspan=2, pady=(5, 2))
        
        chart_display = ctk.CTkFrame(viz_frame, fg_color="white", corner_radius=8)
        chart_display.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        
        # --- Customization Panel ---
        custom_frame = ctk.CTkFrame(viz_frame)
        custom_frame.grid(row=1, column=1, sticky="nsew", padx=(0, 10), pady=5)
        
        ctk.CTkLabel(custom_frame, text="Customize Plot", font=("Arial", 14, "bold")).pack(pady=10, padx=10, anchor="w")
        title_entry = ctk.CTkEntry(custom_frame, placeholder_text="Chart Title")
        title_entry.pack(fill="x", padx=10, pady=5)
        xlabel_entry = ctk.CTkEntry(custom_frame, placeholder_text="X-Axis Label")
        xlabel_entry.pack(fill="x", padx=10, pady=5)
        ylabel_entry = ctk.CTkEntry(custom_frame, placeholder_text="Y-Axis Label")
        ylabel_entry.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(custom_frame, text="Apply Customizations", command=lambda: apply_customizations()).pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(custom_frame, text="Export Chart to Image...", command=lambda: export_chart(), fg_color="#16a085").pack(fill="x", side="bottom", padx=10, pady=10)

        # --- LOGIC & FUNCTIONS ---
        def populate_summary_table():
            try:
                summary_df = df.describe(include='all').T.reset_index().rename(columns={'index': 'Column'})
                summary_df = summary_df.round(3).fillna('')
                rep_tree["columns"] = list(summary_df.columns)
                for col in summary_df.columns:
                    rep_tree.heading(col, text=col)
                    rep_tree.column(col, width=110, anchor='w')
                for _, row in summary_df.iterrows():
                    rep_tree.insert("", "end", values=list(row))
            except Exception as e:
                rep_tree.insert("", "end", values=[f"Error generating summary: {e}"])
        
        def clear_viz():
            for widget in chart_display.winfo_children(): widget.destroy()

        def update_custom_entries(ax):
            title_entry.delete(0, 'end'); title_entry.insert(0, ax.get_title())
            xlabel_entry.delete(0, 'end'); xlabel_entry.insert(0, ax.get_xlabel())
            ylabel_entry.delete(0, 'end'); ylabel_entry.insert(0, ax.get_ylabel())

        def apply_customizations():
            if not chart_details['ax']: return
            ax = chart_details['ax']
            ax.set_title(title_entry.get() or ax.get_title())
            ax.set_xlabel(xlabel_entry.get() or ax.get_xlabel())
            ax.set_ylabel(ylabel_entry.get() or ax.get_ylabel())
            chart_details['canvas'].draw()

        def export_chart():
            if not chart_details['fig']: return
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png"), ("SVG Vector", "*.svg"), ("PDF Document", "*.pdf")])
            if path:
                chart_details['fig'].savefig(path, dpi=300, bbox_inches='tight')
                messagebox.showinfo("Export Successful", f"Chart saved to:\n{path}")

        def on_column_select(event):
            selection = rep_tree.selection()
            if not selection: return
            col_name = rep_tree.item(selection[0])['values'][0]
            col_dtype = df[col_name].dtype
            clear_viz()
            fig = plt.figure(figsize=(12, 7), tight_layout=True, facecolor='#ffffff')
            if pd.api.types.is_numeric_dtype(col_dtype):
                gs = fig.add_gridspec(2, 1, height_ratios=(4, 1.5), hspace=0.4)
                ax1 = fig.add_subplot(gs[0, 0]); sns.histplot(df[col_name], kde=True, ax=ax1, bins=30, color="#3498db"); ax1.set_title("Histogram with KDE"); ax1.set_facecolor('#f9f9f9')
                ax2 = fig.add_subplot(gs[1, 0]); sns.boxplot(x=df[col_name], ax=ax2, color="#95a5a6"); ax2.set_title("Box Plot"); ax2.set_facecolor('#f9f9f9')
                chart_details['ax'] = ax1 # Main axis for customization
                update_custom_entries(ax1)
            else:
                top_n = 25
                counts = df[col_name].value_counts().nlargest(top_n).sort_values()
                ax = fig.add_subplot(1, 1, 1); counts.plot(kind='barh', ax=ax, color='#2ecc71'); ax.set_title(f"Top {min(top_n, len(counts))} Values"); ax.set_facecolor('#f9f9f9')
                chart_details['ax'] = ax
                update_custom_entries(ax)
            canvas = FigureCanvasTkAgg(fig, master=chart_display); canvas.draw(); canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
            chart_details.update({'fig': fig, 'canvas': canvas})

        def show_corr():
            clear_viz()
            num_df = df.select_dtypes(include=np.number)
            if len(num_df.columns) < 2:
                ctk.CTkLabel(chart_display, text="Not enough numeric columns for a heatmap.", font=("Arial", 14)).pack(pady=20)
                return
            fig, ax = plt.subplots(figsize=(8, 6), tight_layout=True)
            sns.heatmap(num_df.corr(), annot=True, cmap='viridis', fmt=".2f", ax=ax, annot_kws={"size": 10})
            ax.set_title("Correlation Heatmap")
            canvas = FigureCanvasTkAgg(fig, master=chart_display); canvas.draw(); canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)
            chart_details.update({'fig': fig, 'ax': ax, 'canvas': canvas})
            update_custom_entries(ax)

        # --- Initial State ---
        populate_summary_table()
        rep_tree.bind("<<TreeviewSelect>>", on_column_select)
        show_corr()

    def refresh_catalog(self):
        tables = self.con.execute("SHOW TABLES").fetchall()
        self.table_list.delete("1.0", "end")
        for t in tables: self.table_list.insert("end", f"• {t[0]}\n")

    def get_active_table_name(self):
        query = self.sql_input.get("1.0", "end-1c")
        # Use a regex to find the table name after "FROM". This is more robust than splitting,
        # but may still be incorrect for complex queries with joins or subqueries.
        match = re.search(r'FROM\s+([^\s;]+)', query, re.IGNORECASE)
        if match:
            # Return the matched table name, removing potential quotes
            return match.group(1).strip().replace('"', '')
        return None

    def _get_next_table_version(self, base_name):
        # Remove existing version suffixes if any, e.g., my_table_v2 -> my_table
        base_name = re.sub(r'_v\d+$', '', base_name)
        
        existing_tables = [row[0] for row in self.con.execute("SHOW TABLES").fetchall()]
        version = 2
        while True:
            new_name = f"{base_name}_v{version}"
            if new_name not in existing_tables:
                return new_name
            version += 1

    def remove_duplicates(self):
        tbl = self.get_active_table_name()
        if not tbl:
            messagebox.showwarning("No Table", "Could not determine the active table from the query.")
            return
        
        new_tbl_name = self._get_next_table_version(tbl)
        
        try:
            self.con.execute(f"CREATE TABLE {new_tbl_name} AS SELECT DISTINCT * FROM {tbl};")
            self.logger.info(f"Created new table '{new_tbl_name}' with duplicates removed from '{tbl}'.")
            self.refresh_catalog()
            
            self.sql_input.delete("1.0", "end")
            self.sql_input.insert("1.0", f"SELECT * FROM {new_tbl_name};")
            self.run_query()
            
            messagebox.showinfo("Success", f"Duplicates removed.\n\nNew table '{new_tbl_name}' has been created.")
        except Exception as e:
            messagebox.showerror("Error", f"Could not remove duplicates: {e}")
            self.logger.error(f"Failed to remove duplicates from {tbl}: {e}")

    def drop_nulls(self):
        tbl = self.get_active_table_name()
        if not tbl:
            messagebox.showwarning("No Table", "Could not determine the active table from the query.")
            return

        new_tbl_name = self._get_next_table_version(tbl)

        try:
            columns_df = self.con.execute(f"DESCRIBE {tbl}").df()
            columns = columns_df['column_name'].tolist()
            where_clause = " AND ".join([f'"{col}" IS NOT NULL' for col in columns])
            
            self.con.execute(f"CREATE TABLE {new_tbl_name} AS SELECT * FROM {tbl} WHERE {where_clause};")
            
            self.logger.info(f"Created new table '{new_tbl_name}' with null rows dropped from '{tbl}'.")
            self.refresh_catalog()
            
            self.sql_input.delete("1.0", "end")
            self.sql_input.insert("1.0", f"SELECT * FROM {new_tbl_name};")
            self.run_query()
            
            messagebox.showinfo("Success", f"Null rows dropped.\n\nNew table '{new_tbl_name}' has been created.")
        except Exception as e:
            messagebox.showerror("Error", f"Could not drop nulls: {e}")
            self.logger.error(f"Failed to drop nulls from {tbl}: {e}")

    def export_to_csv(self):
        if not self.current_df.empty:
            path = filedialog.asksaveasfilename(defaultextension=".csv")
            if path: self.current_df.to_csv(path, index=False)

    def open_transform_studio(self):
        active_table = self.get_active_table_name()
        if not active_table:
            messagebox.showwarning("No Table Selected", "Please run a 'SELECT * FROM ...' query to select a table to transform.")
            return
        
        studio = TransformStudio(master=self, app=self, table_name=active_table)
        studio.grab_set()

    def _load_history(self):
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    self.query_history = [line.strip() for line in f if line.strip()]
                self.logger.info(f"Loaded {len(self.query_history)} queries from history.")
        except Exception as e:
            self.logger.error(f"Failed to load query history: {e}")

    def _save_history(self):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                for query in self.query_history:
                    f.write(query + '\n')
            self.logger.info("Query history saved.")
        except Exception as e:
            self.logger.error(f"Failed to save query history: {e}")

    def _on_closing(self):
        self._save_history()
        self.con.close()
        self.destroy()

# --- Transformation Studio Window ---
class TransformStudio(ctk.CTkToplevel):
    def __init__(self, master, app, table_name):
        super().__init__(master)
        self.app = app
        self.table_name = table_name
        self.column_widgets = []

        self.title(f"Transforming: {self.table_name}")
        self.geometry("900x600")
        self.grab_set() # Make window modal

        self.setup_ui()

    def setup_ui(self):
        # --- Main Layout ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        scroll_frame = ctk.CTkScrollableFrame(self)
        scroll_frame.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=10, pady=10)
        scroll_frame.grid_columnconfigure(0, weight=1)

        # --- Header ---
        header_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=5)
        header_frame.grid_columnconfigure((0, 1, 2), weight=1)
        ctk.CTkLabel(header_frame, text="Original Name", font=("Arial", 12, "bold")).grid(row=0, column=0, padx=5)
        ctk.CTkLabel(header_frame, text="New Name", font=("Arial", 12, "bold")).grid(row=0, column=1, padx=5)
        ctk.CTkLabel(header_frame, text="Data Type", font=("Arial", 12, "bold")).grid(row=0, column=2, padx=5)
        ctk.CTkLabel(header_frame, text="Drop", font=("Arial", 12, "bold")).grid(row=0, column=3, padx=10)

        # --- Dynamic Column Rows ---
        try:
            columns_df = self.app.con.execute(f"DESCRIBE {self.table_name}").df()
            db_types = ['VARCHAR', 'INTEGER', 'BIGINT', 'FLOAT', 'DOUBLE', 'DATE', 'TIMESTAMP', 'BOOLEAN', 'DECIMAL']

            for i, row in columns_df.iterrows():
                original_name = row['column_name']
                original_type = row['column_type'].upper()

                row_frame = ctk.CTkFrame(scroll_frame, fg_color=("gray90", "gray20"))
                row_frame.grid(row=i+1, column=0, sticky="ew", pady=3)
                row_frame.grid_columnconfigure((0, 1, 2), weight=1)

                ctk.CTkLabel(row_frame, text=original_name, anchor="w").grid(row=0, column=0, padx=5, pady=5, sticky="ew")
                
                new_name_entry = ctk.CTkEntry(row_frame)
                new_name_entry.insert(0, original_name)
                new_name_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

                type_combo = ctk.CTkComboBox(row_frame, values=db_types)
                type_combo.set(original_type if original_type in db_types else 'VARCHAR')
                type_combo.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

                drop_check = ctk.CTkCheckBox(row_frame, text="")
                drop_check.grid(row=0, column=3, padx=15)

                self.column_widgets.append({
                    'original_name': original_name,
                    'original_type': original_type,
                    'new_name_entry': new_name_entry,
                    'type_combo': type_combo,
                    'drop_check': drop_check
                })
        except Exception as e:
            ctk.CTkLabel(scroll_frame, text=f"Error loading columns: {e}", text_color="red").pack()

        # --- Action Buttons ---
        button_frame = ctk.CTkFrame(self)
        button_frame.grid(row=1, column=0, columnspan=2, sticky="sew", padx=10, pady=10)
        
        ctk.CTkButton(button_frame, text="Cancel", command=self.destroy).pack(side="right", padx=5)
        ctk.CTkButton(button_frame, text="Apply Transformations", fg_color="#27ae60", command=self.generate_sql).pack(side="right", padx=5)

    def generate_sql(self):
        select_clauses = []
        for widgets in self.column_widgets:
            if widgets['drop_check'].get() == 1:
                continue

            original_name = widgets['original_name']
            new_name = widgets['new_name_entry'].get().strip()
            new_type = widgets['type_combo'].get()
            original_type = widgets['original_type']

            if not new_name:
                messagebox.showerror("Invalid Name", f"Column '{original_name}' cannot be renamed to an empty string.", parent=self)
                return

            clause = f'"{original_name}"'
            if new_type.upper() != original_type.upper():
                clause = f'CAST({clause} AS {new_type})'
            if new_name != original_name:
                clause = f'{clause} AS "{new_name}"'
            
            select_clauses.append(clause)

        if not select_clauses:
            messagebox.showerror("Error", "Cannot create a table with no columns.", parent=self)
            return

        new_table_name = self.app._get_next_table_version(self.table_name)
        select_statement = ",\n  ".join(select_clauses)
        full_query = f"CREATE TABLE {new_table_name} AS\nSELECT\n  {select_statement}\nFROM {self.table_name};"

        try:
            # This is a metadata operation, so it's fast. Running it synchronously is acceptable.
            self.app.con.execute(full_query)
            self.app.logger.info(f"Transformation applied. New table '{new_table_name}' created.")
            self.app.refresh_catalog()
            
            # Update main app UI to show the new table
            self.app.sql_input.delete("1.0", "end")
            self.app.sql_input.insert("1.0", f"SELECT * FROM {new_table_name};")
            self.app.run_query() # This will run asynchronously

            messagebox.showinfo("Success", f"Transformation complete.\nNew table '{new_table_name}' created.", parent=self.app)
            self.destroy()
            
        except Exception as e:
            messagebox.showerror("Transformation Failed", f"An error occurred:\n{e}", parent=self)
            self.app.logger.error(f"Transformation failed for table {self.table_name}: {e}")




if __name__ == "__main__":
    app = MKWranglerStudio()
    app.mainloop()