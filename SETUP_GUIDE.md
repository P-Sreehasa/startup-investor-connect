# Startup-Investor Connect - Setup Guide

This guide will help you set up the project on a new machine.

## Prerequisites

1.  **Python 3.8+**: Ensure Python is installed and added to your PATH.
2.  **MySQL Server**: You must have MySQL installed and running locally.

## Installation

1.  **Unzip the project** to your desired location.
2.  **Open a terminal** in the project root directory.
3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Database Setup

1.  **Start MySQL**: Make sure your MySQL server is running.
2.  **Configure Credentials (Optional)**:
    -   The project defaults to connecting to `localhost` with user `root` and password `root`.
    -   If your MySQL password is different, create a file named `.env` in the root directory (where `app.py` is?) or `backend/` directory, or simply set environment variables:
        ```ini
        # .env file content
        DB_HOST=localhost
        DB_USER=root
        DB_PASSWORD=your_actual_password
        DB_NAME=startup_investor
        ```
3.  **Initialize the Database**:
    -   Run the initialization script to create the database and tables:
    ```bash
    python backend/init_db.py
    ```
    -   Follow the prompts to create an **Admin Account** if requested.

## Running the Application

1.  **Start the Backend**:
    -   Navigate to the `backend` folder (if not already there) or run from root:
    ```bash
    python backend/app.py
    ```
2.  **Access the App**:
    -   Open your browser and go to: `http://127.0.0.1:5000`

## Notes

-   **Dependencies**: We have updated `requirements.txt` to include `pandas` and `joblib` which were used in the code but missing from the list.
-   **CSV Data**: The application uses a hybrid of Database and CSV files (`backend/data/cleaned/`). Ensure these files are present in the zip.
