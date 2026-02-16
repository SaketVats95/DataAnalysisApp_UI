# MK Wrangler Studio Pro - User Manual

## 1. Introduction

Welcome to MK Wrangler Studio Pro! This guide will walk you through the features of the application. MK Wrangler Studio is a powerful tool designed to help you import, clean, analyze, and visualize your data with ease. It combines a user-friendly interface with the power of SQL to give you full control over your data workflow.

## 2. Getting Started

To start the application, simply run the main Python script. The main window will appear, ready for you to begin.

## 3. The Main Window

The application is divided into two main sections: a **Sidebar** on the left for navigation and quick actions, and a **Main Workspace** on the right for interacting with your data.

![Main Window Overview](https://i.imgur.com/your-image-url.png) <!-- Placeholder for an image -->

-   **Sidebar:**
    -   **Catalog:** Lists all the data tables you have imported. Click the "Refresh Catalog" button to update this list after an import.
    -   **History:** Shows a list of all the SQL queries you've run. You can click the "▶" button next to any query to load it back into the editor.
    -   **Regex Search & Data Cleaning:** Provides quick access to powerful tools for searching and cleaning your data.

-   **Main Workspace:**
    -   **Toolbar:** Contains the primary action buttons: `Import Data`, `Export CSV`, `Transform Data`, and `Analysis Dashboard`.
    -   **Insight Dashboard:** Shows a quick visual summary of the columns in your dataset, including value distributions and counts of missing/unique values.
    -   **SQL Query Editor:** This is where you write and edit your SQL queries. Press `▶ EXECUTE SQL` or hit the `F5` key to run the query.
    -   **Results Grid:** Displays the data returned by your SQL query.

## 4. Core Tasks

### 4.1. Importing Data

1.  Click the **📂 Import Data** button on the toolbar.
2.  Select a `.csv`, `.xlsx`, or `.xls` file from your computer.
3.  A dialog will ask you to provide a name for the new data table. A name will be suggested based on the filename.
4.  If you import an Excel file with multiple sheets, you will be prompted to select which sheet you want to load.
5.  Once imported, a `SELECT` query for the new table will be automatically placed in the SQL editor. Run it to see your data.

### 4.2. Querying Data

The heart of the studio is the SQL editor. You can directly write any query that is compatible with the DuckDB SQL dialect.

-   **Write your query** in the text box.
-   **Click ▶ EXECUTE SQL** or press `F5` to run it.
-   The data will appear in the Results Grid below.
-   The `system_logs` table contains a log of all application activity. You can query it to see what's happening under the hood: `SELECT * FROM system_logs;`

### 4.3. Exporting Data

After running a query, you can export the results:
1.  Click the **📤 Export CSV** button.
2.  Choose a location and filename for your `.csv` file.
3.  The data currently in the Results Grid will be saved.

## 5. Advanced Features

### 5.1. Transforming Data

1.  First, load a table into the Results Grid by running a `SELECT * FROM your_table;` query.
2.  Click the **⚗️ Transform Data** button.
3.  A new window will open, listing all columns from your table. Here you can:
    -   **Rename** a column by typing a new name.
    -   **Change the data type** using the dropdown.
    -   **Drop** a column by checking the box on the right.
4.  Click **Apply Transformations**. This creates a *new* table with your changes applied (e.g., `your_table_v2`), leaving the original table untouched.

### 5.2. Analysis Dashboard

1.  Run a query to load data into the Results Grid.
2.  Click the **🔥 Analysis Dashboard** button.
3.  In the new window, you will see:
    -   A **summary statistics table** with details like mean, standard deviation, etc.
    -   A **Correlation Heatmap** of all numeric columns is shown by default.
    -   Click on any column in the summary table to generate a detailed plot (histograms for numbers, bar charts for text).
    -   Use the **Customize Plot** panel to change the chart's title and labels.
    -   Click **Export Chart to Image...** to save your visualization as a PNG, SVG, or PDF file.

### 5.3. Data Cleaning

-   **✂ Remove Duplicates:** Creates a new table containing only the unique rows from the currently active table.
-   **🧹 Drop Null Rows:** Creates a new table by removing all rows that contain any null (`N/A`) values.
