# MK Wrangler Studio Pro - Deployment Guide

This guide provides instructions on how to set up the necessary environment and run the MK Wrangler Studio Pro application. It also includes steps for packaging the application into a standalone executable for distribution.

## 1. Prerequisites

-   Python 3.8 or newer.
-   `pip` (the Python package installer), which is usually included with Python.

## 2. Running from Source

This is the recommended method for development or for users who have Python installed.

### 2.1. Clone the Repository

First, get the source code.
```bash
git clone <repository-url>
cd PythonUi_DataAnalysis
```

### 2.2. Create a Virtual Environment

It is highly recommended to use a virtual environment to manage dependencies and avoid conflicts with other Python projects.

```bash
# For macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

# For Windows
python -m venv .venv
.venv\Scripts\activate
```

### 2.3. Install Dependencies

The required Python packages are listed in the `requirements.txt` file. Install them using pip.

```bash
pip install -r requirements.txt
```

### 2.4. Run the Application

Once the dependencies are installed, you can launch the application by running the main script.

```bash
python main1.py
```

The application window should now open. A database file named `analysis_data.db` and a history file `.query_history.txt` will be created in the project directory upon first use.

## 3. Creating a Standalone Executable

To distribute the application to users who may not have Python installed, you can package it into a single executable file using **PyInstaller**.

### 3.1. Install PyInstaller

If you don't have it installed, add it to your virtual environment.

```bash
pip install pyinstaller
```

### 3.2. Run the PyInstaller Command

From the root of the project directory (`PythonUi_DataAnalysis`), run the following command:

```bash
pyinstaller --name "MKWranglerStudio" --onefile --windowed --add-data "path/to/customtkinter:customtkinter" main1.py
```
**Note for CustomTkinter:** PyInstaller may not automatically find the `customtkinter` theme and font files. The `--add-data` flag tells PyInstaller to bundle the `customtkinter` library folder directly into the executable. You need to replace `path/to/customtkinter` with the actual path to the library in your virtual environment (e.g., `.venv/lib/python3.10/site-packages/customtkinter`).


-   `--name "MKWranglerStudio"`: Sets the name of the executable.
-   `--onefile`: Bundles everything into a single executable file.
-   `--windowed`: Prevents a console window from appearing when the application is run.

### 3.3. Locate the Executable

PyInstaller will create a few folders. Your final executable will be located in the `dist` folder.

-   **On Windows:** `dist/MKWranglerStudio.exe`
-   **On macOS:** `dist/MKWranglerStudio`

You can now distribute this single file to your users.
