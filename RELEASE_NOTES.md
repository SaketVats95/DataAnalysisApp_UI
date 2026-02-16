# MK Wrangler Studio Pro - Release Notes

## Version 1.0.0 (February 16, 2026)

### Introduction

We are excited to announce the first public release of **MK Wrangler Studio Pro**, a comprehensive desktop tool for data wrangling, analysis, and visualization. This version focuses on providing a robust, all-in-one environment for interacting with local data files using the power of SQL.

### Key Features

-   **All-in-One Data Tool:** Import, query, transform, and visualize your data without leaving the application.
-   **Powerful SQL Engine:** Powered by an integrated DuckDB engine for high-performance analytical queries.
-   **Multi-Format Data Import:** Natively import data from `.csv`, `.xlsx`, and `.xls` files into database tables. Includes a sheet selector for multi-sheet Excel files.
-   **Interactive SQL Editor:** A responsive SQL editor with syntax highlighting and `F5` key execution.
-   **Persistent Query History:** Your query history is saved and reloaded between sessions, so you never lose your work.
-   **Visual Insight Dashboard:** At-a-glance column summaries with mini-charts directly in the main view.
-   **Full Analysis Dashboard:**
    -   Generate detailed summary statistics for your datasets.
    -   Automatically create a correlation heatmap for numeric columns.
    -   Drill down into individual columns to view histograms, KDE plots, box plots, and bar charts.
    -   Customize and export publication-quality charts to PNG, SVG, or PDF.
-   **Intuitive Transformation Studio:** A dedicated UI for renaming columns, changing data types, and dropping columns. All transformations are non-destructive and create new, versioned tables.
-   **One-Click Data Cleaning:** Simple tools to remove duplicate rows or drop rows with null values.
-   **Audited Actions:** All major operations are logged to an internal `system_logs` table for full transparency.

### Known Issues

-   The "active table" detection for features like "Transform Data" relies on a simple regex parse of the query editor. This may fail for complex queries with joins or subqueries. **Workaround:** Use a simple `SELECT * FROM table_name;` query to select the table you wish to act on.
-   Rendering performance of the Results Grid may degrade when displaying datasets with more than 100,000 rows. The underlying query is still fast.

### Future Work

-   Support for connecting to external databases (e.g., PostgreSQL, MySQL).
-   Additional chart types and more advanced visualization options.
-   Saving and loading of analysis "projects".
