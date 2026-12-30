"""
Database module for Medical Laboratory Management System.
Handles SQLite connection, schema creation, data migrations, and default catalog seeding.
"""

import sqlite3
import json
import os
import sys
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple

APP_NAME = "ApexLab_Diagnostics"
DATABASE_FILE = "lab_database.db"


def get_resource_path(relative_path: str = "") -> str:
    """Return absolute path to a bundled read-only resource (uses sys._MEIPASS when frozen)."""
    if getattr(sys, "frozen", False):
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, relative_path) if relative_path else base_dir


def get_user_data_dir() -> str:
    """Return a writable per-user data directory (avoids Windows UAC errors in Program Files)."""
    if getattr(sys, "frozen", False):
        local_appdata = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        data_dir = os.path.join(local_appdata, APP_NAME)
        os.makedirs(data_dir, exist_ok=True)
        return data_dir
    return os.path.dirname(os.path.abspath(__file__))


def get_db_path() -> str:
    """Return absolute path to lab_database.db in a writable directory."""
    return os.path.join(get_user_data_dir(), DATABASE_FILE)

def get_connection() -> sqlite3.Connection:
    """Create and return a SQLite connection with row factory enabled."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_database() -> None:
    """Initialize database tables and seed initial clinical data if not present."""
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Tests table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL DEFAULT 0.0,
            parameters TEXT NOT NULL, -- JSON string
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. Patients table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            phone TEXT NOT NULL,
            doctor_name TEXT DEFAULT 'Self / Walk-in',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 3. Invoices table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            test_ids TEXT NOT NULL, -- JSON list of test IDs
            total_amount REAL NOT NULL DEFAULT 0.0,
            discount REAL NOT NULL DEFAULT 0.0,
            paid_amount REAL NOT NULL DEFAULT 0.0,
            status TEXT NOT NULL DEFAULT 'Paid', -- 'Paid', 'Partial', 'Pending'
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
        );
    """)

    # 4. Test Results table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            test_id INTEGER NOT NULL,
            results_data TEXT NOT NULL, -- JSON list of param result dictionaries
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
            FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE,
            UNIQUE(invoice_id, test_id)
        );
    """)

    # 5. Settings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
    """)

    conn.commit()

    # Seed default lab settings if empty
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        default_settings = [
            ("lab_name", "SAHIL CLINICAL LABORATORY"),
            ("tagline", "HCC # 06210"),
            ("address", "Saidu Sharif Road Amankot Mingora Swat"),
            ("phone", "03439123499"),
            ("email", "info@sahillab.com"),
            ("director", "Dr. M. Sohail, M.D., Pathologist"),
            ("technician", "Senior Medical Lab Technologist"),
            ("currency", "PKR"),
            ("footer_note", "")
        ]
        cursor.executemany("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", default_settings)
        conn.commit()

    # Seed default medical test catalog if empty
    cursor.execute("SELECT COUNT(*) FROM tests")
    if cursor.fetchone()[0] == 0:
        seed_test_catalog(cursor)
        conn.commit()

    conn.close()

def seed_test_catalog(cursor: sqlite3.Cursor) -> None:
    """Seed comprehensive initial test catalog with parameters and normal ranges."""
    catalog = [
        {
            "name": "Complete Blood Count (CBC)",
            "category": "Hematology",
            "price": 25.0,
            "parameters": [
                {"name": "Hemoglobin (Hb)", "unit": "g/dL", "ref_range": "13.0 - 17.0", "min_val": 13.0, "max_val": 17.0, "type": "numeric"},
                {"name": "RBC Count", "unit": "mil/uL", "ref_range": "4.50 - 5.90", "min_val": 4.50, "max_val": 5.90, "type": "numeric"},
                {"name": "Total Leucocyte Count (WBC)", "unit": "/uL", "ref_range": "4000 - 11000", "min_val": 4000.0, "max_val": 11000.0, "type": "numeric"},
                {"name": "Platelet Count", "unit": "/uL", "ref_range": "150000 - 450000", "min_val": 150000.0, "max_val": 450000.0, "type": "numeric"},
                {"name": "Hematocrit (PCV)", "unit": "%", "ref_range": "40.0 - 50.0", "min_val": 40.0, "max_val": 50.0, "type": "numeric"},
                {"name": "MCV", "unit": "fL", "ref_range": "80.0 - 100.0", "min_val": 80.0, "max_val": 100.0, "type": "numeric"},
                {"name": "MCH", "unit": "pg", "ref_range": "27.0 - 32.0", "min_val": 27.0, "max_val": 32.0, "type": "numeric"},
                {"name": "MCHC", "unit": "g/dL", "ref_range": "32.0 - 36.0", "min_val": 32.0, "max_val": 36.0, "type": "numeric"},
                {"name": "Neutrophils", "unit": "%", "ref_range": "40 - 70", "min_val": 40.0, "max_val": 70.0, "type": "numeric"},
                {"name": "Lymphocytes", "unit": "%", "ref_range": "20 - 45", "min_val": 20.0, "max_val": 45.0, "type": "numeric"},
                {"name": "Eosinophils", "unit": "%", "ref_range": "1 - 6", "min_val": 1.0, "max_val": 6.0, "type": "numeric"},
                {"name": "Monocytes", "unit": "%", "ref_range": "2 - 8", "min_val": 2.0, "max_val": 8.0, "type": "numeric"}
            ]
        },
        {
            "name": "Lipid Profile",
            "category": "Biochemistry",
            "price": 35.0,
            "parameters": [
                {"name": "Total Cholesterol", "unit": "mg/dL", "ref_range": "< 200.0", "min_val": 0.0, "max_val": 200.0, "type": "numeric"},
                {"name": "Triglycerides", "unit": "mg/dL", "ref_range": "< 150.0", "min_val": 0.0, "max_val": 150.0, "type": "numeric"},
                {"name": "HDL Cholesterol (Good)", "unit": "mg/dL", "ref_range": "> 40.0", "min_val": 40.0, "max_val": 100.0, "type": "numeric"},
                {"name": "LDL Cholesterol (Bad)", "unit": "mg/dL", "ref_range": "< 100.0", "min_val": 0.0, "max_val": 100.0, "type": "numeric"},
                {"name": "VLDL Cholesterol", "unit": "mg/dL", "ref_range": "5.0 - 30.0", "min_val": 5.0, "max_val": 30.0, "type": "numeric"},
                {"name": "Total / HDL Ratio", "unit": "Ratio", "ref_range": "3.3 - 4.4", "min_val": 3.3, "max_val": 4.4, "type": "numeric"}
            ]
        },
        {
            "name": "Liver Function Test (LFT)",
            "category": "Biochemistry",
            "price": 40.0,
            "parameters": [
                {"name": "Bilirubin Total", "unit": "mg/dL", "ref_range": "0.2 - 1.2", "min_val": 0.2, "max_val": 1.2, "type": "numeric"},
                {"name": "Bilirubin Direct", "unit": "mg/dL", "ref_range": "0.0 - 0.3", "min_val": 0.0, "max_val": 0.3, "type": "numeric"},
                {"name": "SGOT / AST", "unit": "U/L", "ref_range": "10 - 40", "min_val": 10.0, "max_val": 40.0, "type": "numeric"},
                {"name": "SGPT / ALT", "unit": "U/L", "ref_range": "7 - 56", "min_val": 7.0, "max_val": 56.0, "type": "numeric"},
                {"name": "Alkaline Phosphatase (ALP)", "unit": "U/L", "ref_range": "44 - 147", "min_val": 44.0, "max_val": 147.0, "type": "numeric"},
                {"name": "Total Protein", "unit": "g/dL", "ref_range": "6.0 - 8.3", "min_val": 6.0, "max_val": 8.3, "type": "numeric"},
                {"name": "Albumin", "unit": "g/dL", "ref_range": "3.5 - 5.0", "min_val": 3.5, "max_val": 5.0, "type": "numeric"},
                {"name": "Globulin", "unit": "g/dL", "ref_range": "2.0 - 3.5", "min_val": 2.0, "max_val": 3.5, "type": "numeric"}
            ]
        },
        {
            "name": "Kidney Function Test (KFT)",
            "category": "Biochemistry",
            "price": 30.0,
            "parameters": [
                {"name": "Serum Urea", "unit": "mg/dL", "ref_range": "15.0 - 45.0", "min_val": 15.0, "max_val": 45.0, "type": "numeric"},
                {"name": "Blood Urea Nitrogen (BUN)", "unit": "mg/dL", "ref_range": "7.0 - 20.0", "min_val": 7.0, "max_val": 20.0, "type": "numeric"},
                {"name": "Serum Creatinine", "unit": "mg/dL", "ref_range": "0.7 - 1.3", "min_val": 0.7, "max_val": 1.3, "type": "numeric"},
                {"name": "Serum Uric Acid", "unit": "mg/dL", "ref_range": "3.5 - 7.2", "min_val": 3.5, "max_val": 7.2, "type": "numeric"},
                {"name": "Serum Sodium (Na+)", "unit": "mEq/L", "ref_range": "135 - 145", "min_val": 135.0, "max_val": 145.0, "type": "numeric"},
                {"name": "Serum Potassium (K+)", "unit": "mEq/L", "ref_range": "3.5 - 5.1", "min_val": 3.5, "max_val": 5.1, "type": "numeric"}
            ]
        },
        {
            "name": "Blood Glucose Fasting",
            "category": "Diabetes",
            "price": 10.0,
            "parameters": [
                {"name": "Fasting Blood Sugar (FBS)", "unit": "mg/dL", "ref_range": "70.0 - 99.0", "min_val": 70.0, "max_val": 99.0, "type": "numeric"}
            ]
        },
        {
            "name": "HbA1c (Glycated Hemoglobin)",
            "category": "Diabetes",
            "price": 28.0,
            "parameters": [
                {"name": "HbA1c Level", "unit": "%", "ref_range": "4.0 - 5.6", "min_val": 4.0, "max_val": 5.6, "type": "numeric"},
                {"name": "Estimated Avg Glucose (eAG)", "unit": "mg/dL", "ref_range": "70 - 114", "min_val": 70.0, "max_val": 114.0, "type": "numeric"}
            ]
        },
        {
            "name": "Thyroid Profile (Total)",
            "category": "Endocrinology",
            "price": 38.0,
            "parameters": [
                {"name": "Total Triiodothyronine (T3)", "unit": "ng/dL", "ref_range": "80.0 - 200.0", "min_val": 80.0, "max_val": 200.0, "type": "numeric"},
                {"name": "Total Thyroxine (T4)", "unit": "ug/dL", "ref_range": "5.1 - 14.1", "min_val": 5.1, "max_val": 14.1, "type": "numeric"},
                {"name": "TSH (Thyroid Stimulating Hormone)", "unit": "uIU/mL", "ref_range": "0.45 - 4.50", "min_val": 0.45, "max_val": 4.50, "type": "numeric"}
            ]
        },
        {
            "name": "Urine Routine & Microscopic",
            "category": "Clinical Pathology",
            "price": 15.0,
            "parameters": [
                {"name": "URINE EXAMINATION", "type": "section", "is_section": True},
                {"name": "Color", "unit": "", "ref_range": "Pale Yellow", "min_val": None, "max_val": None, "type": "text"},
                {"name": "Appearance", "unit": "", "ref_range": "Clear", "min_val": None, "max_val": None, "type": "text"},
                {"name": "Specific Gravity", "unit": "", "ref_range": "1.005 - 1.030", "min_val": 1.005, "max_val": 1.030, "type": "numeric"},
                {"name": "Reaction (pH)", "unit": "pH", "ref_range": "5.0 - 7.5", "min_val": 5.0, "max_val": 7.5, "type": "numeric"},
                {"name": "Urine Protein / Albumin", "unit": "", "ref_range": "Nil", "min_val": None, "max_val": None, "type": "choice", "options": "Nil,Trace,1+,2+,3+"},
                {"name": "Urine Glucose", "unit": "", "ref_range": "Nil", "min_val": None, "max_val": None, "type": "choice", "options": "Nil,Trace,1+,2+,3+"},
                {"name": "MICROSCOPY", "type": "section", "is_section": True},
                {"name": "Pus Cells (WBC)", "unit": "/HPF", "ref_range": "0 - 5", "min_val": 0.0, "max_val": 5.0, "type": "numeric"},
                {"name": "RBCs", "unit": "/HPF", "ref_range": "0 - 2", "min_val": 0.0, "max_val": 2.0, "type": "numeric"},
                {"name": "Epithelial Cells", "unit": "/HPF", "ref_range": "1 - 5", "min_val": 1.0, "max_val": 5.0, "type": "numeric"}
            ]
        }
    ]

    for item in catalog:
        cursor.execute(
            "INSERT INTO tests (name, category, price, parameters) VALUES (?, ?, ?, ?)",
            (item["name"], item["category"], item["price"], json.dumps(item["parameters"]))
        )
