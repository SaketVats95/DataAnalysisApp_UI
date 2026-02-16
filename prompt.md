# Prompt for Building MK Wrangler Studio Pro

## 1. Project Overview

You are tasked with creating a comprehensive data wrangling and analysis application named "MK Wrangler Studio Pro - Full Edition". This desktop application should provide a user-friendly interface for importing, cleaning, transforming, and analyzing data. The primary goal is to create an interactive environment where users can seamlessly manipulate data tables using SQL queries and guided UI operations, and then visualize the results.

The application should be built as a single-file Python script using `customtkinter` for the UI, `duckdb` as the backend database engine for high-performance queries, and `pandas` for data manipulation.

## 2. Core Technologies

-   **UI Framework:** `customtkinter` for a modern, themed graphical user interface.
-   **Database Engine:** `duckdb` for the core data storage and SQL query execution. All data imported into the app will reside in an in-memory or file-backed DuckDB database.
-   **Data Manipulation:** `pandas` for handling dataframes, especially during import/export operations.
-   **Charting/Visualization:** `matplotlib` and `seaborn` for generating plots and charts in the analysis dashboard.

## 3. Key Features

### 3.1. Main Application Window
-   **Layout:** A two-panel layout. A narrow left sidebar for controls and a wide main area for data display and interaction.
-   **Sidebar:**
    -   **Catalog:** A view that lists all tables currently available in the DuckDB database. Includes a refresh button.
    -   **History:** A scrollable list of previously executed SQL queries. Clicking a query should load it back into the SQL editor.
    -   **Data Cleaning Tools:** Buttons for common data cleaning operations like "Remove Duplicates" and "Drop Null Rows".
    -   **Regex Search:** Input fields for a column name and a regex pattern to perform a targeted search on the active table.
-   **Main Workspace:**
    -   **Toolbar:** Buttons for primary actions: "Import Data", "Export CSV", "Transform Data", and "Analysis Dashboard".
    -   **Insight Dashboard:** A scrollable horizontal frame at the top that displays "insight cards" for the first few columns of the current dataset. Each card shows the column name, missing/unique counts, and a mini-histogram or bar chart.
    -   **SQL Editor:** A multi-line textbox for writing and executing custom SQL queries. Should support a keyboard shortcut (F5) for execution.
    -   **Results Grid:** A table/treeview that displays the results of the executed SQL query. It should handle both horizontal and vertical scrolling.

### 3.2. Data Import and Export
-   **Import:**
    -   Supports `.csv`, `.xlsx`, and `.xls` files.
    -   When a file is chosen, prompt the user to provide a name for the new table. Suggest a name based on the filename.
    -   For Excel files with multiple sheets, a popup should allow the user to select which sheet to import.
    -   Provide detailed logging to an internal `system_logs` table, including the filename, new table name, and the number of rows/columns imported.
-   **Export:**
    -   Exports the data currently displayed in the results grid to a `.csv` file.

### 3.3. SQL Querying & History
-   **Execution:** Queries are run in a separate thread to keep the UI responsive. A status label should indicate when a query is running.
-   **History:**
    -   The history of executed queries should be persisted to a local file (`.query_history.txt`) and reloaded when the application starts.
    -   The history view should show a truncated version of the query and a button to re-insert it into the editor.

### 3.4. Data Transformation Studio
-   This feature opens a new modal window dedicated to transforming a selected table.
-   It should list all columns of the table with the following options for each:
    -   **Rename:** An entry box to change the column name.
    -   **Change Type:** A dropdown to cast the column to a different data type (e.g., VARCHAR, INTEGER, FLOAT).
    -   **Drop:** A checkbox to remove the column from the table.
-   Upon applying the transformations, the application should generate and execute a `CREATE TABLE ... AS SELECT ...` query that creates a new, versioned table (e.g., `original_table_v2`).

### 3.5. Analysis Dashboard
-   This opens another modal window to generate a visual report of the current query result.
-   **Summary Statistics:** A table showing descriptive statistics (count, mean, std, min, max, etc.) for all columns, generated using `df.describe()`.
-   **Visualizations:**
    -   A main chart display area.
    -   Initially, it should display a **correlation heatmap** for all numeric columns.
    -   When a user selects a column from the summary table:
        -   If **numeric**, display a histogram/KDE plot and a box plot.
        -   If **categorical**, display a horizontal bar chart of the most frequent values.
-   **Customization & Export:**
    -   Provide input fields to customize the chart title and axis labels.
    -   A button to export the currently displayed chart as a PNG, SVG, or PDF file.

### 3.6. Internal Logging
-   Implement a custom `logging.Handler` that writes all log messages (INFO, ERROR) to a `system_logs` table in the DuckDB database. The table should have `timestamp`, `level`, and `message` columns.
-   The default query in the SQL editor should be `SELECT * FROM system_logs ORDER BY timestamp DESC LIMIT 50;` so the user immediately sees the application's log activity.

## 4. Code Structure

-   **`MKWranglerStudio(ctk.CTk)`:** The main application class that inherits from the `customtkinter` root window. It should manage the overall UI, state, and DuckDB connection.
-   **`TransformStudio(ctk.CTkToplevel)`:** A class for the modal window used for data transformations.
-   **`DuckDBLogHandler(logging.Handler)`:** The custom handler for redirecting logs to the database.
-   Helper methods should be well-defined within the main class for features like running queries, refreshing the catalog, generating insight cards, etc. Asynchronous operations like running queries should be handled in separate threads to prevent UI freezing.
