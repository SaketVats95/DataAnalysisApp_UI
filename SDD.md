# MK Wrangler Studio Pro - Software Design Document (SDD)

## 1. Introduction

### 1.1. Purpose

This document provides a detailed description of the software design for the **MK Wrangler Studio Pro** application. It covers the system architecture, component design, data structures, and key technical decisions. It is intended for software developers who will maintain and extend the application.

### 1.2. Scope

The project is a standalone desktop application for data wrangling and analysis. It provides a GUI to import data from local files (CSV, Excel) into a DuckDB database, where it can be queried via SQL and manipulated through the user interface. The system also includes modules for data transformation and visualization.

## 2. System Architecture

The application follows a monolithic but logically separated design pattern. The core logic, UI, and data model are encapsulated within a single process, but the components are designed to be distinct.

-   **View (UI Layer):** The user interface is built using the **`customtkinter`** library, a modern extension of the standard Tkinter library. It is responsible for rendering all windows, widgets, and controls.
-   **Controller (Logic Layer):** The primary logic resides within the `MKWranglerStudio` and `TransformStudio` classes. These act as controllers, handling user input events (e.g., button clicks, keyboard shortcuts), processing data, executing queries, and updating the UI.
-   **Model (Data Layer):** The data model is managed by **`duckdb`** and **`pandas`**.
    -   **DuckDB:** Serves as the primary database engine. It handles all data storage, SQL execution, and querying. The database is file-backed (`analysis_data.db`), ensuring data persistence between sessions.
    -   **Pandas:** Used as a data interchange format, primarily when importing data from Excel files and when creating visualizations, where the Pandas API is leveraged by `matplotlib` and `seaborn`.

## 3. Core Component Design

### 3.1. `MKWranglerStudio` Class

This is the main application class, inheriting from `ctk.CTk`.

-   **Responsibilities:**
    -   Initializes the main application window and all its widgets (sidebar, editor, grid, etc.).
    -   Establishes and manages the connection to the DuckDB database.
    -   Handles all UI event callbacks (e.g., `import_to_db`, `run_query`).
    -   Manages application state, including the current DataFrame (`self.current_df`) and query history (`self.query_history`).
    -   Orchestrates the opening of other windows like `TransformStudio` and the Analysis Dashboard.

-   **Key Feature: Asynchronous Query Execution**
    -   To prevent the UI from freezing during long-running queries, the `run_query` method does not execute the query directly.
    -   It spawns a new `threading.Thread` to run the `_execute_query_worker` method.
    -   The worker function executes the query against the database and places the result (a DataFrame or an Exception) into a `queue.Queue`.
    -   The main UI thread periodically checks the queue via the `_check_query_queue` method (using `self.after()`), retrieving the result and updating the UI without blocking.

### 3.2. `TransformStudio` Class

This class, inheriting from `ctk.CTkToplevel`, provides a modal UI for schema transformations.

-   **Responsibilities:**
    -   Dynamically generates a list of UI widgets based on the columns of the table being transformed.
    -   Collects user input for new column names, types, and columns to be dropped.
    -   The `generate_sql` method constructs a `CREATE TABLE ... AS SELECT ...` SQL statement based on the user's choices.
    -   Executes the generated SQL to create a new, versioned table.

### 3.3. `DuckDBLogHandler` Class

A custom logging handler that integrates Python's `logging` module with the application's database.

-   **Responsibilities:**
    -   Inherits from `logging.Handler`.
    -   On initialization, it ensures a `system_logs` table exists in the database.
    -   The `emit` method is overridden to take a log record, format it, and insert it as a new row into the `system_logs` table.

## 4. Database Schema

### 4.1. `system_logs` Table

This is the only statically defined table. It serves as an internal audit and activity log.

```sql
CREATE TABLE system_logs (
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    level VARCHAR,
    message TEXT
);
```

### 4.2. User-Defined Tables

All other tables are created dynamically by the user through the data import or transformation features. Their schema is inferred automatically by DuckDB's `read_csv_auto` function or derived from the Pandas DataFrame during Excel import.

## 5. Key Libraries and Justification

-   **`customtkinter`:** Chosen for its modern look and feel and ease of use over standard Tkinter, providing a better user experience out of the box.
-   **`duckdb`:** Chosen for its high performance on analytical queries, simple integration (runs in-process), and powerful SQL dialect. It is ideal for a desktop application that needs a real database engine without the overhead of a server-based RDBMS.
-   **`pandas`:** A de-facto standard for data manipulation in Python. It is used here as a bridge to read Excel files and as the data structure expected by the `matplotlib`/`seaborn` visualization libraries.
-   **`matplotlib` & `seaborn`:** Standard and powerful visualization libraries that offer a high degree of control and quality for charting.
