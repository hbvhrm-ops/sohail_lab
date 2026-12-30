# ApexLab Diagnostics — Medical Laboratory Management System

A complete, standalone, 100% offline desktop application for clinical laboratory management built with **Python**, **SQLite**, and **ReportLab**.

Runs completely locally with **zero internet dependency**, creates and manages its own local SQLite database (`lab_database.db`), and packages into a single standalone `.exe` file using PyInstaller.

---

## 🌟 Core Features & Modules

### 1. 100% Offline Local SQLite Database (`lab_database.db`)
- Automatically initializes and creates all database tables on initial launch if the file is absent.
- Foreign keys enabled for clinical data integrity and cascade protection.
- Pre-seeded with common diagnostic test panels:
  - **Complete Blood Count (CBC)** with 12 clinical parameters (Hb, RBC, WBC, Platelets, MCV, MCH, etc.)
  - **Lipid Profile** (Cholesterol, Triglycerides, HDL, LDL, VLDL)
  - **Liver Function Test (LFT)** (Bilirubin, SGOT, SGPT, ALP, Protein, Albumin)
  - **Kidney Function Test (KFT)** (Urea, BUN, Creatinine, Uric Acid, Electrolytes)
  - **Fasting Blood Sugar (FBS)**
  - **HbA1c (Glycated Hemoglobin)**
  - **Thyroid Profile (T3, T4, TSH)**
  - **Urine Routine & Microscopic Examination**

### 2. Clinical Dashboard
- Real-time statistics: Total Patients, Invoices Issued, Today's Tests, Collected Revenue, and Outstanding Due.
- Quick action shortcuts to Billing, Results Entry, and Test Catalog.
- Interactive Recent Invoices table with direct double-click navigation to Results Entry or immediate document printing.

### 3. Dynamic Medical Test Catalog & Parameter Editor
- Create, modify, and delete test profiles (e.g., CBC, Liver Panel).
- **Dynamic Parameter Editor**: Add, edit, remove, or reorder clinical parameters with:
  - Parameter Name (e.g., Hemoglobin)
  - Default Measurement Unit (e.g., g/dL, mg/dL, /uL)
  - Reference Range Display Text (e.g., "13.0 - 17.0")
  - Numeric Min and Max thresholds for automatic range evaluation
  - Input Type: `numeric`, `text`, or `choice` dropdown

### 4. Patient Registration & Billing Module
- Search existing patients by name or phone with instant autocomplete.
- Fast patient registration form (Name, Age, Gender, Phone, Referring Doctor).
- Searchable test catalog with category filtering.
- Multi-select tests with real-time financial calculations (Gross Total, Discount adjustment, Net Payable, Paid Amount, and Balance Due).
- One-click print buttons:
  - **A4 Format Tax Invoice / Cash Memo (Vector PDF)**
  - **80mm Thermal Receipt (Auto-print ready)**
  - Direct shortcut: *"Enter Test Results Now"*

### 5. Test Results Entry & Clinical High/Low Alerting
- Real-time range evaluation: As you enter numeric values, the system evaluates against defined normal ranges:
  - <font color="#DC2626">**▲ HIGH**</font> (Bold red alert badge)
  - <font color="#2563EB">**▼ LOW**</font> (Bold blue alert badge)
  - <font color="#059669">**Normal**</font> (Green badge)
- Multi-test support: Seamlessly switch between multiple tests under the same invoice.
- One-click **Diagnostic Medical Test Report** generation in vector PDF (ReportLab) and offline auto-print HTML.

### 6. Records & Invoices History
- Search historical patient records and invoices by Patient Name, Phone, or Invoice ID.
- Filter by payment status (`All`, `Paid`, `Partial`, `Pending`).
- Update balance payments on pending invoices.
- Re-print any previous invoice or medical report at any time.

### 7. Laboratory Configuration & Letterhead Settings
- Customizable laboratory name, slogan/accreditation, facility address, phone numbers, and official email.
- Customizable Pathologist / Lab Director and Senior Technologist names for report signatures.
- Customizable currency symbol ($, Rs, €, £, etc.).
- Customizable report footer disclaimer and clinical notes.

---

## 📁 Project Architecture

```
d:\Sohail_Lab\
├── database.py              # SQLite connection, schema definition, and catalog seeder
├── db_manager.py            # CRUD data access layer for all clinical entities
├── pdf_generator.py         # ReportLab vector PDF & offline HTML print engine
├── main.py                  # Desktop application entry point & navigation controller
├── build_exe.py             # PyInstaller packaging script for single EXE creation
├── build.bat                # Windows one-click batch script for building standalone EXE
├── run.bat                  # Windows one-click launcher for development / local run
├── requirements.txt         # Project dependencies
├── installer_script.iss     # Inno Setup script for building a Windows setup installer
├── generated_docs/          # Output directory for generated PDF reports and receipts
└── ui/
    ├── __init__.py
    ├── theme.py             # Cohesive clinical color palette, fonts, and ttk styles
    ├── dashboard_view.py    # Overview metrics, charts, and recent activity
    ├── catalog_view.py      # Test catalog & dynamic parameter editor
    ├── billing_view.py      # Patient registration, test selection, and billing checkout
    ├── results_entry_view.py# Parameter results entry with real-time abnormal alerts
    ├── history_view.py      # Historical invoices, payments, and reprint management
    └── settings_view.py     # Laboratory profile and letterhead customization
```

---

## 🚀 How to Run Locally

### Prerequisites
- Python 3.10+ installed on your system.

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch Application
```bash
python main.py
```
*Or double-click `run.bat` on Windows.*

The local SQLite database `lab_database.db` will be auto-created and seeded on first launch.

---

## 📦 How to Package into a Standalone Single `.exe`

### Automated Build via Script:
Run:
```bash
python build_exe.py
```
*Or double-click `build.bat` on Windows.*

PyInstaller will bundle Python, the GUI runtime, ReportLab, Pillow, and all dependencies into a single executable:
```
d:\Sohail_Lab\dist\ApexLab_Diagnostics.exe
```
This `.exe` is completely portable and can be run on any Windows 10/11 machine without installing Python or any libraries.

---

## 💿 Packaging into a Windows Setup Installer (Inno Setup)

To create a professional Windows installer (`Setup.exe` with desktop icon, Start Menu shortcuts, and uninstaller):
1. Download and install [Inno Setup](https://jrsoftware.org/isinfo.php) (free).
2. Right-click `installer_script.iss` and select **"Compile"**.
3. Your installer will be generated in `dist\installer\ApexLab_Diagnostics_Setup_v1.0.0.exe`.

---

## 🖨️ Printing & Document Generation Notes

1. **Diagnostic Medical Reports**: Generated as high-resolution vector PDFs formatted for standard A4 paper with customizable lab letterheads, patient demographics box, parameter test tables with abnormal highlight flags, and dual signature blocks.
2. **Billing Invoices**: Can be printed as standard A4 invoices or 80mm thermal receipts.
3. **Native Offline Printing**: Generated files open directly in your operating system's default PDF/HTML viewer, allowing printing to any physical or virtual printer (e.g., Microsoft Print to PDF, thermal POS printer, HP/Canon laserjet).
