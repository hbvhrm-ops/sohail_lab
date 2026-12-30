"""
Local Web Server for ApexLab Diagnostics System.
Provides a local web interface (localhost:8000) backed by FastAPI and SQLite.
Zero internet dependency - works 100% offline.
"""

import os
import json
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from database import init_database
from db_manager import DBManager
from pdf_generator import generate_report_pdf, generate_invoice_pdf, generate_report_html, generate_invoice_html

# Initialize database
init_database()

app = FastAPI(title="ApexLab Diagnostics Local Server", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# API ENDPOINTS
# ==========================================

@app.get("/api/stats")
def get_stats():
    """Get dashboard KPI metrics."""
    return DBManager.get_dashboard_stats()


@app.get("/api/settings")
def get_settings():
    """Get lab settings."""
    return JSONResponse(
        content=DBManager.get_settings(),
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@app.post("/api/settings")
def update_settings(payload: Dict[str, Any] = Body(...)):
    """Update lab settings."""
    if "lab_name" in payload and not str(payload["lab_name"]).strip():
        raise HTTPException(status_code=400, detail="Laboratory Name cannot be blank.")
    DBManager.update_settings(payload)
    return JSONResponse(
        content={"status": "success", "settings": DBManager.get_settings()},
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@app.get("/api/tests")
def get_tests(category: Optional[str] = None, search: Optional[str] = None):
    """Get test catalog."""
    return {
        "tests": DBManager.get_all_tests(category=category, search=search),
        "categories": DBManager.get_test_categories()
    }


@app.get("/api/tests/{test_id}")
def get_test(test_id: int):
    """Get test by id."""
    test = DBManager.get_test_by_id(test_id)
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    return test


@app.post("/api/tests")
def create_test(payload: Dict[str, Any] = Body(...)):
    """Create new medical test."""
    name = payload.get("name", "").strip()
    category = payload.get("category", "General").strip() or "General"
    price = float(payload.get("price", 0.0))
    parameters = payload.get("parameters", [])

    if not name:
        raise HTTPException(status_code=400, detail="Test Name is required")

    test_id = DBManager.add_test(name, category, price, parameters)
    return {"status": "success", "id": test_id}


@app.put("/api/tests/{test_id}")
def update_test(test_id: int, payload: Dict[str, Any] = Body(...)):
    """Update medical test."""
    name = payload.get("name", "").strip()
    category = payload.get("category", "General").strip() or "General"
    price = float(payload.get("price", 0.0))
    parameters = payload.get("parameters", [])

    if not name:
        raise HTTPException(status_code=400, detail="Test Name is required")

    DBManager.update_test(test_id, name, category, price, parameters)
    return {"status": "success"}


@app.delete("/api/tests/{test_id}")
def delete_test(test_id: int):
    """Delete medical test."""
    DBManager.delete_test(test_id)
    return {"status": "success"}


@app.get("/api/patients")
def search_patients(query: str = ""):
    """Search patients."""
    return DBManager.search_patients(query)


@app.post("/api/patients")
def create_patient(payload: Dict[str, Any] = Body(...)):
    """Register patient."""
    name = payload.get("name", "").strip()
    age = int(payload.get("age", 0))
    gender = payload.get("gender", "Male")
    phone = payload.get("phone", "").strip()
    doctor = payload.get("doctor_name", "Self / Walk-in").strip()

    patient_id = DBManager.add_patient(name, age, gender, phone, doctor)
    return {"status": "success", "id": patient_id}


@app.get("/api/invoices")
def get_invoices(status: Optional[str] = None, search: Optional[str] = None):
    """Get all invoices."""
    return DBManager.get_all_invoices(status_filter=status, search=search)


@app.get("/api/invoices/{invoice_id}")
def get_invoice(invoice_id: int):
    """Get invoice details."""
    inv = DBManager.get_invoice_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    results = DBManager.get_test_results_for_invoice(invoice_id)
    return {"invoice": inv, "results": results}


@app.post("/api/invoices")
def create_invoice(payload: Dict[str, Any] = Body(...)):
    """Create invoice with optional new patient registration."""
    patient_id = payload.get("patient_id")
    if not patient_id:
        p_data = payload.get("patient", {})
        patient_id = DBManager.add_patient(
            p_data.get("name", "").strip(),
            int(p_data.get("age", 0)),
            p_data.get("gender", "Male"),
            p_data.get("phone", "").strip(),
            p_data.get("doctor_name", "Self / Walk-in").strip()
        )

    test_ids = payload.get("test_ids", [])
    total_amount = float(payload.get("total_amount", 0.0))
    discount = float(payload.get("discount", 0.0))
    paid_amount = float(payload.get("paid_amount", 0.0))

    invoice_id = DBManager.create_invoice(patient_id, test_ids, total_amount, discount, paid_amount)
    return {"status": "success", "invoice_id": invoice_id}


@app.post("/api/invoices/{invoice_id}/payment")
def update_payment(invoice_id: int, payload: Dict[str, Any] = Body(...)):
    """Update invoice payment."""
    paid_amount = float(payload.get("paid_amount", 0.0))
    DBManager.update_invoice_payment(invoice_id, paid_amount)
    return {"status": "success"}


@app.delete("/api/invoices/{invoice_id}")
def delete_invoice(invoice_id: int):
    """Delete invoice and its results from database."""
    DBManager.delete_invoice(invoice_id)
    return {"status": "success"}


@app.post("/api/invoices/{invoice_id}/results/{test_id}")
def save_test_results(invoice_id: int, test_id: int, payload: Dict[str, Any] = Body(...)):
    """Save parameter results for a specific test under an invoice."""
    results_data = payload.get("results", [])
    DBManager.save_test_result(invoice_id, test_id, results_data)
    return {"status": "success"}


@app.get("/api/invoices/{invoice_id}/pdf/report")
def get_report_pdf(invoice_id: int):
    """Download/View ReportLab vector PDF Medical Report."""
    pdf_path = generate_report_pdf(invoice_id)
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=os.path.basename(pdf_path),
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@app.get("/api/invoices/{invoice_id}/pdf/invoice")
def get_invoice_pdf_view(invoice_id: int):
    """Download/View ReportLab vector PDF Invoice."""
    pdf_path = generate_invoice_pdf(invoice_id, paper_size="A4")
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=os.path.basename(pdf_path),
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@app.get("/api/invoices/{invoice_id}/html/invoice")
def get_invoice_html_view(invoice_id: int, thermal: bool = False):
    """Printable HTML Invoice / Thermal Receipt."""
    html_path = generate_invoice_html(invoice_id, paper_size="Thermal" if thermal else "A4")
    return FileResponse(
        html_path,
        media_type="text/html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


@app.get("/api/invoices/{invoice_id}/html/report")
def get_report_html_view(invoice_id: int):
    """Printable HTML Medical Report."""
    html_path = generate_report_html(invoice_id)
    return FileResponse(
        html_path,
        media_type="text/html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"}
    )


# ==========================================
# CLIENT WEB APP (SERVED LOCALLY AT http://localhost:8000)
# ==========================================

@app.get("/", response_class=HTMLResponse)
def index_page():
    return HTML_CONTENT


HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ApexLab Diagnostics — Local Web Portal</title>
<style>
  :root {
    --primary: #0F2C59;
    --primary-light: #1E3E62;
    --accent: #00ADB5;
    --success: #059669;
    --danger: #DC2626;
    --warning: #D97706;
    --info: #0284C7;
    --bg: #F4F6F9;
    --card-bg: #FFFFFF;
    --border: #E2E8F0;
    --text-main: #0F172A;
    --text-muted: #64748B;
    --font-stack: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: var(--font-stack); background: var(--bg); color: var(--text-main); display: flex; height: 100vh; overflow: hidden; }

  /* SIDEBAR */
  #sidebar {
    width: 270px;
    background: #0B192C;
    color: #E2E8F0;
    display: flex;
    flex-direction: column;
    flex-shrink: 0;
  }
  .brand {
    padding: 24px 20px;
    border-bottom: 1px solid #1E3E62;
  }
  .brand h1 { font-size: 21px; color: var(--accent); font-weight: bold; letter-spacing: 0.5px; display: flex; align-items: center; gap: 8px; }
  .brand p { font-size: 11px; color: #94A3B8; text-transform: uppercase; font-weight: 700; margin-top: 4px; letter-spacing: 1px; }

  .nav-menu { list-style: none; padding: 18px 12px; flex-grow: 1; }
  .nav-item {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 14px 16px;
    border-radius: 8px;
    cursor: pointer;
    font-size: 15px;
    font-weight: 600;
    color: #CBD5E1;
    margin-bottom: 6px;
    transition: all 0.2s;
  }
  .nav-item:hover { background: #1E3E62; color: #FFFFFF; }
  .nav-item.active { background: #1E3E62; color: var(--accent); border-left: 4px solid var(--accent); font-weight: bold; }

  .sidebar-footer {
    padding: 18px 20px;
    border-top: 1px solid #1E3E62;
    font-size: 12px;
    color: #94A3B8;
  }
  .status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: #10B981;
    font-weight: bold;
    font-size: 12px;
    margin-bottom: 4px;
  }
  .dot { width: 9px; height: 9px; background: #10B981; border-radius: 50%; display: inline-block; }

  /* MAIN CONTENT */
  #main-content {
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    overflow-y: auto;
    background: var(--bg);
  }

  .top-header {
    background: #FFFFFF;
    border-bottom: 1px solid var(--border);
    padding: 18px 30px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .top-header h2 { font-size: 22px; color: var(--primary); font-weight: 700; }
  .top-header .subtitle { font-size: 13.5px; color: var(--text-muted); margin-top: 3px; }

  .view-container {
    padding: 26px 30px;
    display: none;
    flex-grow: 1;
  }
  .view-container.active { display: block; }

  /* CARDS & GRIDS */
  .stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 18px;
    margin-bottom: 24px;
  }
  .stat-card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px 22px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
    position: relative;
    overflow: hidden;
  }
  .stat-card::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: var(--primary);
  }
  .stat-card.c1::before { background: var(--info); }
  .stat-card.c2::before { background: var(--accent); }
  .stat-card.c3::before { background: var(--success); }
  .stat-card.c4::before { background: var(--danger); }
  .stat-title { font-size: 12px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
  .stat-val { font-size: 32px; font-weight: 800; color: var(--text-main); margin: 8px 0 3px 0; }
  .stat-desc { font-size: 12px; color: var(--text-muted); }

  .card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 22px 24px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
    margin-bottom: 22px;
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 18px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border);
  }
  .card-header h3 { font-size: 18px; color: var(--primary); font-weight: 700; }

  /* BUTTONS & FORMS */
  .btn {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 10px 18px;
    border-radius: 6px;
    border: none;
    font-size: 14.5px;
    font-weight: 600;
    cursor: pointer;
    transition: 0.2s;
  }
  .btn-primary { background: var(--primary); color: #FFF; }
  .btn-primary:hover { background: var(--primary-light); }
  .btn-success { background: var(--success); color: #FFF; }
  .btn-success:hover { background: #047857; }
  .btn-secondary { background: #E2E8F0; color: var(--text-main); }
  .btn-secondary:hover { background: #CBD5E1; }
  .btn-danger { background: var(--danger); color: #FFF; }
  .btn-danger:hover { background: #B91C1C; }
  .btn-sm { padding: 6px 12px; font-size: 13px; border-radius: 5px; }

  input, select, textarea {
    width: 100%;
    padding: 11px 14px;
    border: 1.5px solid var(--border);
    border-radius: 6px;
    font-family: inherit;
    font-size: 14.5px;
    background: #FFF;
    color: var(--text-main);
  }
  input:focus, select:focus, textarea:focus {
    outline: none;
    border-color: var(--primary);
    box-shadow: 0 0 0 3px rgba(15, 44, 89, 0.12);
  }

  .form-group { margin-bottom: 16px; }
  .form-group label { display: block; font-size: 14px; font-weight: 600; color: var(--text-main); margin-bottom: 6px; }
  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
  .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 18px; }
  .grid-split { display: grid; grid-template-columns: 1fr 2fr; gap: 22px; }

  /* TABLES */
  table.custom-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14.5px;
  }
  table.custom-table th {
    background: #0B192C;
    color: #FFFFFF;
    text-align: left;
    padding: 12px 14px;
    font-size: 13.5px;
    font-weight: 600;
  }
  table.custom-table td {
    padding: 12px 14px;
    border-bottom: 1px solid var(--border);
  }
  table.custom-table tr:hover { background: #F8FAFC; }

  .badge {
    display: inline-block;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 700;
  }
  .badge-paid { background: #D1FAE5; color: #065F46; }
  .badge-partial { background: #FEF3C7; color: #92400E; }
  .badge-pending { background: #FEE2E2; color: #991B1B; }

  .badge-high { background: #FEE2E2; color: #DC2626; font-weight: bold; }
  .badge-low { background: #DBEAFE; color: #2563EB; font-weight: bold; }
  .badge-normal { background: #D1FAE5; color: #059669; }

  /* MODALS */
  .modal-overlay {
    display: none;
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    background: rgba(0,0,0,0.5);
    z-index: 1000;
    align-items: center;
    justify-content: center;
  }
  .modal-overlay.active { display: flex; }
  .modal {
    background: #FFF;
    border-radius: 12px;
    width: 95%;
    max-width: 940px;
    max-height: 90vh;
    overflow-y: auto;
    padding: 26px;
    box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.15);
  }
  .modal-section-row {
    background: #E2E8F0;
    border-left: 4px solid var(--primary);
    border-radius: 6px;
    padding: 8px 12px;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .table-builder-block {
    background: #F0FDFA;
    border: 1.5px solid #0D9488;
    border-radius: 8px;
    padding: 12px 14px;
    margin-bottom: 12px;
  }
  .table-builder-grid {
    width: 100%;
    border-collapse: collapse;
    margin-top: 8px;
    font-size: 13px;
  }
  .table-builder-grid th, .table-builder-grid td {
    border: 1px solid #99F6E4;
    padding: 4px;
    vertical-align: middle;
  }
  .tbl-grid-cell-fixed {
    background: #F0F9FF !important;
    border-color: #BAE6FD !important;
  }
  .tbl-grid-cell-input {
    background: #FFFFFF !important;
  }
  .btn-mode-fixed {
    background: #0284C7 !important;
    color: #FFFFFF !important;
    border-color: #0369A1 !important;
  }
  .btn-mode-input {
    background: #F1F5F9 !important;
    color: #475569 !important;
    border-color: #CBD5E1 !important;
  }
  .results-table-container-row {
    background: #F8FAFC;
  }
  .results-section-header {
    background: #0B192C !important;
  }
  .results-section-header td {
    padding: 8px 14px !important;
    font-weight: 800 !important;
    font-size: 13px !important;
    letter-spacing: 0.8px !important;
    color: #38BDF8 !important;
    text-transform: uppercase !important;
    border-bottom: 2px solid #0284C7 !important;
  }
  .modal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border);
    padding-bottom: 14px;
    margin-bottom: 18px;
  }
  .modal-header h3 { font-size: 20px; color: var(--primary); font-weight: 700; }
  .close-btn { background: none; border: none; font-size: 22px; cursor: pointer; color: var(--text-muted); }

  /* TOAST */
  #toast {
    position: fixed;
    bottom: 26px;
    right: 26px;
    background: #0F172A;
    color: #FFF;
    padding: 14px 24px;
    border-radius: 8px;
    font-size: 14.5px;
    font-weight: 600;
    display: none;
    z-index: 9999;
    box-shadow: 0 4px 16px rgba(0,0,0,0.18);
  }
</style>
</head>
<body>

<!-- SIDEBAR -->
<div id="sidebar">
  <div class="brand">
    <h1 id="brand-title"><span>⚕</span> <span id="brand-name">ApexLab</span></h1>
    <p id="brand-tagline">Clinical Diagnostic Lab</p>
  </div>
  <ul class="nav-menu">
    <li class="nav-item active" onclick="switchView('dashboard')"><span>📊</span> Dashboard</li>
    <li class="nav-item" onclick="switchView('billing')"><span>💳</span> Billing & Invoice</li>
    <li class="nav-item" onclick="switchView('results')"><span>🔬</span> Results Entry</li>
    <li class="nav-item" onclick="switchView('catalog')"><span>🧪</span> Test Catalog</li>
    <li class="nav-item" onclick="switchView('history')"><span>📁</span> Records History</li>
    <li class="nav-item" onclick="switchView('settings')"><span>⚙️</span> Lab Settings</li>
  </ul>
  <div class="sidebar-footer">
    <div class="status-badge"><span class="dot"></span> SQLite Local Online</div>
    <div>Zero internet needed &bull; Port 8000</div>
  </div>
</div>

<!-- MAIN CONTENT -->
<div id="main-content">
  <div class="top-header">
    <div>
      <h2 id="view-title">Laboratory Overview</h2>
      <div class="subtitle" id="view-subtitle">Offline Medical Laboratory System</div>
    </div>
    <div>
      <button class="btn btn-secondary btn-sm" onclick="refreshCurrentView()">↻ Refresh</button>
    </div>
  </div>

  <!-- 1. DASHBOARD VIEW -->
  <div id="view-dashboard" class="view-container active">
    <div class="stats-grid">
      <div class="stat-card c1">
        <div class="stat-title">Total Patients</div>
        <div class="stat-val" id="stat-patients">0</div>
        <div class="stat-desc">Registered Patients</div>
      </div>
      <div class="stat-card c2">
        <div class="stat-title">Invoices Issued</div>
        <div class="stat-val" id="stat-invoices">0</div>
        <div class="stat-desc" id="stat-invoices-today">0 Today</div>
      </div>
      <div class="stat-card c3">
        <div class="stat-title">Collected Revenue</div>
        <div class="stat-val" id="stat-revenue">$0.00</div>
        <div class="stat-desc">Total Paid</div>
      </div>
      <div class="stat-card c4">
        <div class="stat-title">Outstanding Due</div>
        <div class="stat-val" id="stat-due">$0.00</div>
        <div class="stat-desc">Receivable Balance</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3>Recent Patient Invoices & Tests</h3>
        <div>
          <button class="btn btn-primary btn-sm" onclick="switchView('billing')">+ New Billing</button>
        </div>
      </div>
      <table class="custom-table" id="dashboard-table">
        <thead>
          <tr>
            <th>Invoice #</th>
            <th>Patient Name</th>
            <th>Phone</th>
            <th>Doctor</th>
            <th>Tests</th>
            <th>Net Total</th>
            <th>Paid</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="dashboard-tbody"></tbody>
      </table>
    </div>
  </div>

  <!-- 2. BILLING VIEW -->
  <div id="view-billing" class="view-container">
    <div class="grid-3">
      <!-- Patient Information -->
      <div class="card">
        <div class="card-header">
          <h3>1. Patient Registration</h3>
          <button class="btn btn-secondary btn-sm" onclick="clearPatientForm()">Clear</button>
        </div>
        <div class="form-group">
          <label>Search Existing Patient:</label>
          <input type="text" id="patient-search" placeholder="Type name or phone..." oninput="handlePatientSearch(this.value)">
          <div id="patient-search-results" style="margin-top:4px; font-size:12px; color:var(--info);"></div>
        </div>
        <div class="form-group">
          <label>Full Name *</label>
          <input type="text" id="p-name" placeholder="Patient Name">
        </div>
        <div class="grid-2">
          <div class="form-group">
            <label>Age *</label>
            <input type="number" id="p-age" placeholder="Age">
          </div>
          <div class="form-group">
            <label>Gender *</label>
            <select id="p-gender">
              <option value="Male">Male</option>
              <option value="Female">Female</option>
              <option value="Other">Other</option>
            </select>
          </div>
        </div>
        <div class="form-group">
          <label>Contact Phone *</label>
          <input type="text" id="p-phone" placeholder="Phone Number">
        </div>
        <div class="form-group">
          <label>Referred Doctor</label>
          <input type="text" id="p-doctor" value="Self / Walk-in">
        </div>
      </div>

      <!-- Test Catalog Selection -->
      <div class="card">
        <div class="card-header">
          <h3>2. Select Tests</h3>
        </div>
        <div class="form-group">
          <input type="text" id="catalog-search" placeholder="Filter tests..." oninput="renderBillingCatalog()">
        </div>
        <div id="billing-catalog-list" style="max-height: 380px; overflow-y: auto;"></div>
      </div>

      <!-- Invoice Summary -->
      <div class="card">
        <div class="card-header">
          <h3>3. Invoice Summary</h3>
          <span id="created-inv-badge" style="font-size:12px; font-weight:bold; color:var(--success);"></span>
        </div>
        <div id="selected-tests-list" style="max-height: 160px; overflow-y: auto; margin-bottom: 15px; border-bottom: 1px solid var(--border); padding-bottom: 8px;">
          <div style="color:var(--text-muted); font-size:12px;">No tests selected yet.</div>
        </div>

        <div style="font-size:13px; line-height: 1.8;">
          <div style="display:flex; justify-content:space-between;"><span>Gross Subtotal:</span> <strong id="bill-gross">$0.00</strong></div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin: 4px 0;">
            <span>Discount ($):</span>
            <input type="number" id="bill-discount" value="0.00" style="width:90px; text-align:right;" oninput="updateBillTotals()">
          </div>
          <div style="display:flex; justify-content:space-between; font-size:15px; font-weight:bold; color:var(--primary); margin: 6px 0;">
            <span>Net Payable:</span> <span id="bill-net">$0.00</span>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin: 4px 0;">
            <span>Paid Amount ($):</span>
            <input type="number" id="bill-paid" value="0.00" style="width:90px; text-align:right;" oninput="updateBillTotals()">
          </div>
          <div style="display:flex; justify-content:space-between; font-weight:bold; margin-top: 4px;">
            <span>Balance Due:</span> <span id="bill-due" style="color:var(--success);">$0.00</span>
          </div>
        </div>

        <div style="margin-top: 20px; display:flex; flex-direction:column; gap:8px;">
          <button class="btn btn-primary" onclick="submitInvoice()">💾 Generate & Save Invoice</button>
          <div style="display:flex; gap:6px;">
            <button class="btn btn-secondary btn-sm" style="flex:1;" onclick="printActiveInvoice('A4')">🖨️ Preview & Print Bill (A4)</button>
            <button class="btn btn-secondary btn-sm" style="flex:1;" onclick="printActiveInvoice('Thermal')">🧾 Preview & Print Thermal</button>
          </div>
          <button class="btn btn-success btn-sm" onclick="jumpToResults()">🔬 Enter Results Now</button>
        </div>
      </div>
    </div>
  </div>

  <!-- 3. RESULTS ENTRY VIEW -->
  <div id="view-results" class="view-container">
    <div class="card">
      <div class="card-header">
        <div>
          <h3>Test Examination & Clinical Results Entry</h3>
          <div id="results-patient-banner" style="font-size:12px; color:var(--primary); font-weight:600; margin-top:2px;">
            Select an invoice below to start entering results.
          </div>
        </div>
        <div style="display:flex; gap:8px;">
          <select id="results-invoice-select" style="width:280px;" onchange="loadInvoiceForResults(this.value)"></select>
          <button class="btn btn-success btn-sm" onclick="printReport()">🖨️ Preview & Print Report</button>
        </div>
      </div>

      <div class="grid-split">
        <!-- Tests Tabs under invoice -->
        <div style="border-right: 1px solid var(--border); padding-right: 15px;">
          <h4 style="font-size:13px; color:var(--text-muted); margin-bottom:10px; text-transform:uppercase;">Invoice Tests</h4>
          <div id="results-tests-list"></div>
        </div>

        <!-- Parameters input grid -->
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 12px;">
            <h4 id="active-test-title" style="font-size:14px; color:var(--primary);">Select a test from the left</h4>
            <button class="btn btn-primary btn-sm" id="btn-save-results" onclick="saveActiveTestResults()">💾 Save Results</button>
          </div>
          <table class="custom-table">
            <thead>
              <tr>
                <th style="width:35%;">Input Name</th>
                <th style="width:45%;">Report Input Container (Value)</th>
                <th style="width:20%;">Unit / Reference</th>
              </tr>
            </thead>
            <tbody id="params-tbody">
              <tr><td colspan="3" style="text-align:center; color:var(--text-muted); padding:20px;">No test selected</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <!-- 4. TEST CATALOG VIEW -->
  <div id="view-catalog" class="view-container">
    <div class="card">
      <div class="card-header">
        <h3>Medical Test Catalog</h3>
        <button class="btn btn-primary btn-sm" onclick="openTestModal()">+ Add New Test</button>
      </div>
      <div style="display:flex; gap:12px; margin-bottom:15px;">
        <input type="text" id="catalog-filter-input" placeholder="Search test name..." oninput="loadCatalogView()" style="width:360px;">
      </div>
      <table class="custom-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Test Name</th>
            <th>Price</th>
            <th>Input Fields for Report</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="catalog-table-body"></tbody>
      </table>
    </div>
  </div>

  <!-- 5. HISTORY & RECORDS VIEW -->
  <div id="view-history" class="view-container">
    <div class="card">
      <div class="card-header">
        <h3>Historical Invoices & Patient Records</h3>
        <div style="display:flex; gap:8px;">
          <input type="text" id="history-search" placeholder="Search patient, phone, invoice ID..." oninput="loadHistoryView()" style="width:260px;">
          <select id="history-status" style="width:130px;" onchange="loadHistoryView()">
            <option value="All">All Statuses</option>
            <option value="Paid">Paid</option>
            <option value="Partial">Partial</option>
            <option value="Pending">Pending</option>
          </select>
        </div>
      </div>
      <table class="custom-table">
        <thead>
          <tr>
            <th>Invoice #</th>
            <th>Patient Name</th>
            <th>Phone</th>
            <th>Doctor</th>
            <th>Tests</th>
            <th>Net Total</th>
            <th>Paid</th>
            <th>Due</th>
            <th>Status</th>
            <th>Date</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="history-tbody"></tbody>
      </table>
    </div>
  </div>

  <!-- 6. SETTINGS VIEW -->
  <div id="view-settings" class="view-container">
    <div style="background:#eff6ff; border:1px solid #bfdbfe; border-left:4px solid #2563eb; padding:14px 18px; border-radius:8px; margin-bottom:20px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
      <div style="display:flex; align-items:center; gap:12px;">
        <span style="font-size:22px;">⚡</span>
        <div>
          <strong style="color:#1e40af; font-size:14.5px;">Real-Time Configuration Active</strong>
          <div style="color:#1e3a8a; font-size:13px; margin-top:2px;">
            Changes to <strong>Laboratory Name</strong>, <strong>Facility Address</strong>, and <strong>Phone Number</strong> are applied <strong>immediately</strong> to the next test invoice and report.
          </div>
        </div>
      </div>
      <span class="badge" style="background:#dcfce7; color:#166534; font-size:12px; font-weight:700; padding:6px 12px;">✓ Instant Sync Active</span>
    </div>

    <div style="display:grid; grid-template-columns: minmax(360px, 1.15fr) minmax(320px, 0.85fr); gap: 24px; align-items: start;">
      <!-- LEFT: SETTINGS FORM -->
      <div class="card" style="margin-bottom:0;">
        <div class="card-header">
          <h3>Laboratory Profile & Letterhead</h3>
          <button class="btn btn-primary btn-sm" onclick="saveSettings()">💾 Save Settings</button>
        </div>
        <div class="form-group">
          <label style="display:flex; justify-content:space-between;">
            <span>Laboratory Name *</span>
            <span style="font-size:11.5px; color:#2563eb; font-weight:normal;">Header banner on all reports & bills</span>
          </label>
          <input type="text" id="set-name" placeholder="e.g. SAHIL CLINICAL LABORATORY" oninput="updateLivePreview()">
        </div>
        <div class="form-group">
          <label style="display:flex; justify-content:space-between;">
            <span>Tagline / ISO Accreditation / Reg NO</span>
            <span style="font-size:11.5px; color:#64748b; font-weight:normal;">e.g. HCC # 06210</span>
          </label>
          <input type="text" id="set-tagline" placeholder="e.g. HCC # 06210" oninput="updateLivePreview()">
        </div>
        <div class="grid-2">
          <div class="form-group">
            <label>Facility Address *</label>
            <input type="text" id="set-address" placeholder="e.g. Saidu Sharif Road Amankot Mingora Swat" oninput="updateLivePreview()">
          </div>
          <div class="form-group">
            <label>Phone Numbers *</label>
            <input type="text" id="set-phone" placeholder="e.g. 03439123499" oninput="updateLivePreview()">
          </div>
        </div>
        <div class="grid-2">
          <div class="form-group">
            <label>Official Email</label>
            <input type="text" id="set-email" placeholder="e.g. info@sahillab.com">
          </div>
          <div class="form-group">
            <label>Currency Symbol</label>
            <input type="text" id="set-currency" value="Rs.">
          </div>
        </div>
        <div class="grid-2">
          <div class="form-group">
            <label>Pathologist / Lab Director</label>
            <input type="text" id="set-director" placeholder="e.g. Dr. M. Sohail, M.D., Pathologist">
          </div>
          <div class="form-group">
            <label>Senior Lab Technologist</label>
            <input type="text" id="set-tech" placeholder="e.g. Senior Medical Lab Technologist">
          </div>
        </div>
        <div class="form-group">
          <label>Report Footer Disclaimer</label>
          <textarea id="set-footer" rows="2" placeholder="Note printed at bottom of medical reports"></textarea>
        </div>
        <div style="display:flex; gap:10px; margin-top:14px;">
          <button class="btn btn-primary" onclick="saveSettings()">💾 Save & Apply Immediately</button>
          <button class="btn btn-secondary" onclick="loadSettingsView()">↺ Reload Current</button>
        </div>
      </div>

      <!-- RIGHT: LIVE REAL-TIME LETTERHEAD & SLIP PREVIEW -->
      <div>
        <div class="card" style="border-top:3px solid var(--accent); margin-bottom:18px;">
          <div class="card-header" style="margin-bottom:12px; padding-bottom:8px;">
            <div>
              <h3 style="font-size:16px;">👁️ Live Medical Report Header Preview</h3>
              <div style="font-size:11.5px; color:var(--text-muted);">How your next test report header will appear</div>
            </div>
            <span class="badge" style="background:#e0f2fe; color:#0369a1; font-size:11px;">PDF / Print</span>
          </div>

          <div style="border:1px dashed #cbd5e1; border-radius:6px; padding:12px; background:#fafafa;">
            <div style="text-align:right; font-size:10px; color:#475569; font-weight:600; margin-bottom:4px;">
              Invoice #: 00001
            </div>
            <div id="prev-rep-name" style="background:#475569; color:#ffffff; font-weight:bold; font-size:14px; text-align:center; padding:7px 6px; border-radius:3px; letter-spacing:0.5px; text-transform:uppercase;">
              SAHIL CLINICAL LABORATORY
            </div>
            <div id="prev-rep-tag" style="text-align:center; font-size:10.5px; font-weight:bold; color:#1e293b; margin-top:4px;">
              Reg NO: HCC # 06210
            </div>
            <div id="prev-rep-contact" style="text-align:center; font-size:10px; color:#334155; margin-top:2px;">
              Address: Saidu Sharif Road Amankot Mingora Swat / Phone: 03439123499
            </div>
            <div style="border:1px solid #cbd5e1; border-radius:4px; margin-top:8px; padding:6px 8px; font-size:9.5px; color:#475569; background:#fff; display:grid; grid-template-columns:1fr 1fr; gap:4px;">
              <div><strong>Patient:</strong> JOHN DOE (35Y/M)</div>
              <div><strong>Date:</strong> 2026-11-01</div>
            </div>
          </div>
        </div>

        <div class="card" style="border-top:3px solid var(--warning);">
          <div class="card-header" style="margin-bottom:12px; padding-bottom:8px;">
            <div>
              <h3 style="font-size:16px;">🧾 Live Invoice / Receipt Header Preview</h3>
              <div style="font-size:11.5px; color:var(--text-muted);">How your next bill & thermal receipt will print</div>
            </div>
            <span class="badge" style="background:#fef3c7; color:#92400e; font-size:11px;">Thermal / A4</span>
          </div>

          <div style="border:1px dashed #cbd5e1; border-radius:6px; padding:12px; background:#fff;">
            <div style="border-bottom:1px solid #0f2c59; padding-bottom:6px; margin-bottom:6px;">
              <div id="prev-inv-name" style="font-size:14px; font-weight:bold; color:#0f2c59;">
                SAHIL CLINICAL LABORATORY
              </div>
              <div id="prev-inv-meta" style="font-size:11px; color:#475569; margin-top:2px;">
                HCC # 06210 &nbsp;|&nbsp; Saidu Sharif Road Amankot Mingora Swat
              </div>
              <div id="prev-inv-phone" style="font-size:11px; color:#475569;">
                Ph: 03439123499
              </div>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:10px; color:#64748b;">
              <span>INV-00001 &bull; CASH RECEIPT</span>
              <span style="color:#16a34a; font-weight:bold;">PAID</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- MODAL: ADD/EDIT TEST -->
<div class="modal-overlay" id="test-modal">
  <div class="modal">
    <div class="modal-header">
      <h3 id="test-modal-title">Create Medical Test</h3>
      <button class="close-btn" onclick="closeTestModal()">&times;</button>
    </div>
    <div class="form-group">
      <label>Test Name *</label>
      <input type="text" id="modal-test-name" placeholder="e.g. Complete Blood Count (CBC)">
    </div>
    <div class="form-group">
      <label>Price ($) *</label>
      <input type="number" id="modal-test-price" value="25.00" step="0.01">
    </div>

    <!-- Parameter / Input builder -->
    <div style="border-top:1px solid var(--border); padding-top:14px; margin-top:12px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <div>
          <label style="font-weight:bold; font-size:13.5px; color:var(--primary);">Test Report Inputs, Sections & 2D Tables</label>
          <div style="font-size:11.5px; color:var(--text-muted);">Configure standard inputs, sections, or add a table with fixed first row & column for defining inputs.</div>
        </div>
        <div style="display:flex; gap:8px;">
          <button type="button" class="btn btn-primary btn-sm" onclick="addParameterRow()">+ Add Input</button>
          <button type="button" class="btn btn-secondary btn-sm" onclick="addSectionRow()" style="background:#1E3E62; color:#FFF; font-weight:600;">+ Add Section</button>
          <button type="button" class="btn btn-secondary btn-sm" onclick="addTableBuilderRow()" style="background:#0F766E; color:#FFF; font-weight:600;">▦ + Add Table</button>
        </div>
      </div>
      <div id="modal-params-container" style="max-height:420px; overflow-y:auto; display:flex; flex-direction:column; gap:10px;"></div>
    </div>

    <div style="margin-top:20px; display:flex; justify-content:flex-end; gap:8px;">
      <button class="btn btn-secondary" onclick="closeTestModal()">Cancel</button>
      <button class="btn btn-primary" onclick="saveTestFromModal()">Save Medical Test</button>
    </div>
  </div>
</div>

<div id="toast">Notification</div>

<script>
  let currentView = 'dashboard';
  let cachedTests = [];
  let selectedBillingTests = [];
  let currentActiveInvoiceId = null;
  let activeResultsInvoice = null;
  let activeResultsTestId = null;
  let activeTestParams = [];
  let editingTestId = null;
  let appSettings = {};

  // VIEW NAVIGATION
  function switchView(viewName) {
    currentView = viewName;
    document.querySelectorAll('.view-container').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));

    document.getElementById('view-' + viewName).classList.add('active');

    const navs = document.querySelectorAll('.nav-item');
    const titles = {
      'dashboard': ['Laboratory Overview', 'Offline Clinical Diagnostic Hub'],
      'billing': ['Patient Billing & Cashier Desk', 'Instant Invoicing & Registration'],
      'results': ['Results Examination Entry', 'Abnormal Parameter Flagging & Printable Reports'],
      'catalog': ['Medical Test Catalog', 'Manage Tests & Clinical Reference Ranges'],
      'history': ['Patient & Invoice Records History', 'Search Historical Invoices & Re-print'],
      'settings': ['Laboratory Configuration', 'Report Header, Director Signatures & Currency']
    };

    const views = ['dashboard', 'billing', 'results', 'catalog', 'history', 'settings'];
    const idx = views.indexOf(viewName);
    if (idx !== -1 && navs[idx]) navs[idx].classList.add('active');

    document.getElementById('view-title').innerText = titles[viewName][0];
    document.getElementById('view-subtitle').innerText = titles[viewName][1];

    refreshCurrentView();
  }

  function refreshCurrentView() {
    if (currentView === 'dashboard') loadDashboard();
    else if (currentView === 'billing') loadBillingView();
    else if (currentView === 'results') loadResultsInvoicesDropdown();
    else if (currentView === 'catalog') loadCatalogView();
    else if (currentView === 'history') loadHistoryView();
    else if (currentView === 'settings') loadSettingsView();
  }

  function showToast(msg, isError = false) {
    const t = document.getElementById('toast');
    t.innerText = msg;
    t.style.background = isError ? '#DC2626' : '#0F172A';
    t.style.display = 'block';
    setTimeout(() => { t.style.display = 'none'; }, 3200);
  }

  function applyBranding(s) {
    if (!s) return;
    const name = s.lab_name || 'SAHIL CLINICAL LABORATORY';
    const tag = s.tagline || 'Clinical Diagnostic Lab';
    const brandNameEl = document.getElementById('brand-name');
    if (brandNameEl) brandNameEl.innerText = name;
    const brandTagEl = document.getElementById('brand-tagline');
    if (brandTagEl) brandTagEl.innerText = tag;
    document.title = `${name} — Diagnostics Portal`;
  }

  function updateLivePreview() {
    const nameInput = document.getElementById('set-name');
    if (!nameInput) return;
    const name = nameInput.value.trim() || 'SAHIL CLINICAL LABORATORY';
    const tag = document.getElementById('set-tagline').value.trim();
    const addr = document.getElementById('set-address').value.trim() || 'Saidu Sharif Road Amankot Mingora Swat';
    const ph = document.getElementById('set-phone').value.trim() || '03439123499';

    // Update Report Header Preview
    const prevRepName = document.getElementById('prev-rep-name');
    if (prevRepName) prevRepName.innerText = name.toUpperCase();
    const prevRepTag = document.getElementById('prev-rep-tag');
    if (prevRepTag) prevRepTag.innerText = tag ? `Reg NO: ${tag}` : '';
    const prevRepContact = document.getElementById('prev-rep-contact');
    if (prevRepContact) prevRepContact.innerText = `Address: ${addr}${ph ? ' / Phone: ' + ph : ''}`;

    // Update Invoice Slip Preview
    const prevInvName = document.getElementById('prev-inv-name');
    if (prevInvName) prevInvName.innerText = name;
    const prevInvMeta = document.getElementById('prev-inv-meta');
    if (prevInvMeta) {
      const parts = [];
      if (tag) parts.push(tag);
      if (addr) parts.push(addr);
      prevInvMeta.innerHTML = parts.join(' &nbsp;|&nbsp; ');
    }
    const prevInvPhone = document.getElementById('prev-inv-phone');
    if (prevInvPhone) prevInvPhone.innerText = ph ? `Ph: ${ph}` : '';
  }

  // 1. DASHBOARD
  async function loadDashboard() {
    const statsRes = await fetch('/api/stats');
    const stats = await statsRes.json();

    const setRes = await fetch('/api/settings');
    appSettings = await setRes.json();
    applyBranding(appSettings);
    const curr = appSettings.currency || 'Rs.';

    document.getElementById('stat-patients').innerText = stats.total_patients;
    document.getElementById('stat-invoices').innerText = stats.total_invoices;
    document.getElementById('stat-invoices-today').innerText = stats.today_invoices + ' Today';
    document.getElementById('stat-revenue').innerText = curr + ' ' + stats.total_collected.toFixed(2);
    document.getElementById('stat-due').innerText = curr + ' ' + stats.total_due.toFixed(2);

    const invRes = await fetch('/api/invoices');
    const invoices = await invRes.json();
    const tbody = document.getElementById('dashboard-tbody');
    tbody.innerHTML = '';

    invoices.slice(0, 15).forEach(inv => {
      const net = Math.max(0, inv.total_amount - inv.discount);
      const badgeCls = inv.status === 'Paid' ? 'badge-paid' : (inv.status === 'Partial' ? 'badge-partial' : 'badge-pending');
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>INV-${String(inv.id).padStart(5, '0')}</strong></td>
        <td><strong>${inv.patient_name.toUpperCase()}</strong></td>
        <td>${inv.patient_phone || '-'}</td>
        <td>${inv.doctor_name || 'Self'}</td>
        <td>${inv.test_ids.length} Test(s)</td>
        <td>${curr} ${net.toFixed(2)}</td>
        <td>${curr} ${inv.paid_amount.toFixed(2)}</td>
        <td><span class="badge ${badgeCls}">${inv.status}</span></td>
        <td>
          <a class="btn btn-primary btn-sm" href="/api/invoices/${inv.id}/html/report" target="_blank" style="padding:4px 9px;">👁️ View</a>
          <button class="btn btn-danger btn-sm" onclick="deleteInvoice(${inv.id})" style="padding:4px 9px;">🗑️ Delete</button>
        </td>
      `;
      tbody.appendChild(tr);
    });
  }

  // 2. BILLING
  async function loadBillingView() {
    const res = await fetch('/api/tests');
    const data = await res.json();
    cachedTests = data.tests;
    renderBillingCatalog();
    updateBillTotals();
  }

  function renderBillingCatalog() {
    const search = (document.getElementById('catalog-search').value || '').toLowerCase();
    const container = document.getElementById('billing-catalog-list');
    container.innerHTML = '';
    const curr = appSettings.currency || 'Rs.';

    const filtered = cachedTests.filter(t => t.name.toLowerCase().includes(search));
    filtered.forEach(t => {
      const isSelected = selectedBillingTests.some(st => st.id === t.id);
      const div = document.createElement('div');
      div.style.padding = '8px 10px';
      div.style.borderBottom = '1px solid var(--border)';
      div.style.display = 'flex';
      div.style.justifyContent = 'space-between';
      div.style.alignItems = 'center';
      div.style.fontSize = '13px';

      div.innerHTML = `
        <div>
          <strong>${t.name}</strong>
        </div>
        <div style="display:flex; align-items:center; gap:8px;">
          <span style="font-weight:bold;">${curr} ${t.price.toFixed(2)}</span>
          <button class="btn btn-sm ${isSelected ? 'btn-secondary' : 'btn-primary'}" onclick="toggleBillingTest(${t.id})">
            ${isSelected ? '✓ Added' : '+ Add'}
          </button>
        </div>
      `;
      container.appendChild(div);
    });
  }

  function toggleBillingTest(testId) {
    const existingIdx = selectedBillingTests.findIndex(t => t.id === testId);
    if (existingIdx !== -1) {
      selectedBillingTests.splice(existingIdx, 1);
    } else {
      const found = cachedTests.find(t => t.id === testId);
      if (found) selectedBillingTests.push(found);
    }
    renderBillingCatalog();
    renderSelectedTestsList();
    updateBillTotals(true);
  }

  function renderSelectedTestsList() {
    const cont = document.getElementById('selected-tests-list');
    cont.innerHTML = '';
    if (selectedBillingTests.length === 0) {
      cont.innerHTML = '<div style="color:var(--text-muted); font-size:12px;">No tests selected yet.</div>';
      return;
    }
    const curr = appSettings.currency || 'Rs.';

    selectedBillingTests.forEach((t, idx) => {
      const item = document.createElement('div');
      item.style.display = 'flex';
      item.style.justifyContent = 'space-between';
      item.style.padding = '4px 0';
      item.style.fontSize = '12.5px';
      item.innerHTML = `
        <span>${idx+1}. ${t.name}</span>
        <span>${curr} ${t.price.toFixed(2)} <a href="javascript:void(0)" onclick="toggleBillingTest(${t.id})" style="color:var(--danger); text-decoration:none; margin-left:6px;">✕</a></span>
      `;
      cont.appendChild(item);
    });
  }

  function updateBillTotals(autoSetPaid = false) {
    const gross = selectedBillingTests.reduce((sum, t) => sum + t.price, 0);
    const discount = parseFloat(document.getElementById('bill-discount').value) || 0;
    const net = Math.max(0, gross - discount);

    if (autoSetPaid) {
      document.getElementById('bill-paid').value = net.toFixed(2);
    }

    const paid = parseFloat(document.getElementById('bill-paid').value) || 0;
    const due = Math.max(0, net - paid);
    const curr = appSettings.currency || 'Rs.';

    document.getElementById('bill-gross').innerText = curr + ' ' + gross.toFixed(2);
    document.getElementById('bill-net').innerText = curr + ' ' + net.toFixed(2);
    const dueEl = document.getElementById('bill-due');
    dueEl.innerText = curr + ' ' + due.toFixed(2);
    dueEl.style.color = due > 0 ? 'var(--danger)' : 'var(--success)';
  }

  async function handlePatientSearch(val) {
    if (!val.trim()) {
      document.getElementById('patient-search-results').innerHTML = '';
      return;
    }
    const res = await fetch('/api/patients?query=' + encodeURIComponent(val));
    const list = await res.json();
    const cont = document.getElementById('patient-search-results');
    cont.innerHTML = '';
    list.slice(0, 4).forEach(p => {
      const d = document.createElement('div');
      d.style.cursor = 'pointer';
      d.style.padding = '3px 0';
      d.innerHTML = `<strong>#${p.id} ${p.name}</strong> (${p.phone})`;
      d.onclick = () => {
        document.getElementById('p-name').value = p.name;
        document.getElementById('p-age').value = p.age;
        document.getElementById('p-gender').value = p.gender;
        document.getElementById('p-phone').value = p.phone;
        document.getElementById('p-doctor').value = p.doctor_name || 'Self / Walk-in';
        cont.innerHTML = '<span style="color:var(--success);">Existing Patient Loaded</span>';
      };
      cont.appendChild(d);
    });
  }

  function clearPatientForm() {
    document.getElementById('patient-search').value = '';
    document.getElementById('patient-search-results').innerHTML = '';
    document.getElementById('p-name').value = '';
    document.getElementById('p-age').value = '';
    document.getElementById('p-gender').value = 'Male';
    document.getElementById('p-phone').value = '';
    document.getElementById('p-doctor').value = 'Self / Walk-in';
    selectedBillingTests = [];
    currentActiveInvoiceId = null;
    document.getElementById('created-inv-badge').innerText = '';
    renderBillingCatalog();
    renderSelectedTestsList();
    updateBillTotals(true);
  }

  async function submitInvoice() {
    const name = document.getElementById('p-name').value.trim();
    const age = parseInt(document.getElementById('p-age').value) || 0;
    const gender = document.getElementById('p-gender').value;
    const phone = document.getElementById('p-phone').value.trim();
    const doctor = document.getElementById('p-doctor').value.trim();

    if (!name || !phone) {
      alert('Patient Name and Contact Phone are required.');
      return;
    }
    if (selectedBillingTests.length === 0) {
      alert('Please add at least one test to the bill.');
      return;
    }

    const gross = selectedBillingTests.reduce((sum, t) => sum + t.price, 0);
    const discount = parseFloat(document.getElementById('bill-discount').value) || 0;
    const paid = parseFloat(document.getElementById('bill-paid').value) || 0;
    const test_ids = selectedBillingTests.map(t => t.id);

    const payload = {
      patient: { name, age, gender, phone, doctor_name: doctor },
      test_ids: test_ids,
      total_amount: gross,
      discount: discount,
      paid_amount: paid
    };

    const res = await fetch('/api/invoices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    currentActiveInvoiceId = data.invoice_id;
    document.getElementById('created-inv-badge').innerText = `INV-${String(data.invoice_id).padStart(5, '0')} Saved!`;
    showToast(`Invoice #INV-${String(data.invoice_id).padStart(5, '0')} saved successfully!`);
  }

  function printActiveInvoice(format) {
    if (!currentActiveInvoiceId) {
      alert('Please save the invoice first.');
      return;
    }
    if (format === 'Thermal') {
      window.open(`/api/invoices/${currentActiveInvoiceId}/html/invoice?thermal=true`, '_blank');
    } else {
      window.open(`/api/invoices/${currentActiveInvoiceId}/html/invoice`, '_blank');
    }
  }

  function jumpToResults() {
    if (!currentActiveInvoiceId) {
      alert('Please save the invoice first.');
      return;
    }
    switchView('results');
    setTimeout(() => {
      document.getElementById('results-invoice-select').value = currentActiveInvoiceId;
      loadInvoiceForResults(currentActiveInvoiceId);
    }, 150);
  }

  // 3. RESULTS ENTRY
  async function loadResultsInvoicesDropdown() {
    const res = await fetch('/api/invoices');
    const invoices = await res.json();
    const sel = document.getElementById('results-invoice-select');
    sel.innerHTML = '<option value="">-- Choose Invoice --</option>';

    invoices.forEach(inv => {
      const opt = document.createElement('option');
      opt.value = inv.id;
      opt.innerText = `INV-${String(inv.id).padStart(5, '0')} : ${inv.patient_name.toUpperCase()}`;
      sel.appendChild(opt);
    });

    if (currentActiveInvoiceId) {
      sel.value = currentActiveInvoiceId;
      loadInvoiceForResults(currentActiveInvoiceId);
    }
  }

  function openInvoiceInResults(invId) {
    currentActiveInvoiceId = invId;
    switchView('results');
    setTimeout(() => {
      document.getElementById('results-invoice-select').value = invId;
      loadInvoiceForResults(invId);
    }, 150);
  }

  async function loadInvoiceForResults(invId) {
    if (!invId) return;
    currentActiveInvoiceId = invId;
    const res = await fetch('/api/invoices/' + invId);
    const data = await res.json();
    activeResultsInvoice = data;

    const inv = data.invoice;
    document.getElementById('results-patient-banner').innerText =
      `Patient: ${inv.patient_name.toUpperCase()} (${inv.patient_age}Y/${inv.patient_gender}) | Doctor: ${inv.doctor_name || 'Self'} | Reg: ${inv.created_at.slice(0,16)}`;

    // Render tests list
    const testsCont = document.getElementById('results-tests-list');
    testsCont.innerHTML = '';
    const resultsMap = data.results || {};

    if (!inv.tests || inv.tests.length === 0) {
      testsCont.innerHTML = '<div style="color:var(--text-muted); font-size:12px; padding:10px;">No tests found in this invoice.</div>';
      document.getElementById('active-test-title').innerText = 'No tests found';
      document.getElementById('params-tbody').innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted); padding:20px;">No tests found for this invoice.</td></tr>';
      activeResultsTestId = null;
      return;
    }

    inv.tests.forEach((t) => {
      const isComplete = resultsMap[t.id] && resultsMap[t.id].length > 0;
      const d = document.createElement('div');
      d.id = `result-test-card-${t.id}`;
      d.style.padding = '10px 12px';
      d.style.borderRadius = '6px';
      d.style.cursor = 'pointer';
      d.style.marginBottom = '6px';
      d.style.border = '1.5px solid var(--border)';
      d.style.background = '#FFFFFF';
      d.style.display = 'flex';
      d.style.justifyContent = 'space-between';
      d.style.alignItems = 'center';
      d.style.transition = 'all 0.15s ease';

      const actualInputs = (t.parameters || []).filter(p => !p.is_section && p.type !== 'section').length;
      d.innerHTML = `
        <div>
          <strong style="font-size:13px; color:var(--text-main);">${t.name}</strong>
          <div style="font-size:11px; color:var(--text-muted);">${actualInputs} input container(s)</div>
        </div>
        <span class="badge ${isComplete ? 'badge-paid' : 'badge-pending'}">${isComplete ? '✓ Entered' : 'Pending'}</span>
      `;
      d.onclick = () => selectTestForResults(t.id);
      testsCont.appendChild(d);
    });

    // Keep currently active test or select first
    let targetTestId = activeResultsTestId;
    if (!targetTestId || !inv.tests.some(t => t.id == targetTestId)) {
      targetTestId = inv.tests[0].id;
    }
    selectTestForResults(targetTestId);
  }

  function selectTestForResults(testId) {
    activeResultsTestId = testId;
    if (!activeResultsInvoice || !activeResultsInvoice.invoice) return;
    const test = activeResultsInvoice.invoice.tests.find(t => t.id == testId);
    if (!test) return;

    // Highlight active card
    activeResultsInvoice.invoice.tests.forEach(t => {
      const el = document.getElementById(`result-test-card-${t.id}`);
      if (el) {
        if (t.id == testId) {
          el.style.borderColor = 'var(--primary)';
          el.style.background = '#EFF6FF';
          el.style.boxShadow = '0 0 0 1px var(--primary)';
        } else {
          el.style.borderColor = 'var(--border)';
          el.style.background = '#FFFFFF';
          el.style.boxShadow = 'none';
        }
      }
    });

    document.getElementById('active-test-title').innerText = `Editing Test: ${test.name}`;
    const tbody = document.getElementById('params-tbody');
    tbody.innerHTML = '';

    const savedParams = (activeResultsInvoice.results || {})[testId] || [];
    const savedLookup = {};
    const savedTableLookup = {};
    savedParams.forEach(sp => {
      savedLookup[sp.name] = sp.value;
      if (sp.is_table || sp.type === 'table') {
        if (sp.table_data && typeof sp.table_data === 'object') {
          savedTableLookup[sp.name] = sp.table_data;
        } else {
          try {
            savedTableLookup[sp.name] = JSON.parse(sp.value || '{}');
          } catch (e) {
            savedTableLookup[sp.name] = {};
          }
        }
      }
    });

    activeTestParams = test.parameters || [];
    if (activeTestParams.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3" style="text-align:center; color:var(--text-muted); padding:24px;">No input fields configured for this test. Go to <strong>Test Catalog</strong> to add inputs.</td></tr>';
      return;
    }

    activeTestParams.forEach((p, idx) => {
      if (p.is_section || p.type === 'section') {
        const tr = document.createElement('tr');
        tr.className = 'results-section-header';
        tr.innerHTML = `
          <td colspan="3" style="padding:8px 12px; font-weight:800; font-size:12.5px; letter-spacing:0.8px; text-transform:uppercase;">
            📁 SECTION: ${p.name.toUpperCase()}
          </td>
        `;
        tbody.appendChild(tr);
        return;
      }

      if (p.is_table || p.type === 'table') {
        const savedData = savedTableLookup[p.name] || {};
        const tr = document.createElement('tr');
        tr.className = 'results-table-container-row';
        const cols = p.columns || [];
        const rows = p.rows || [];
        const fixedCols = Array.isArray(p.fixed_columns) ? p.fixed_columns : [];
        const fixedCells = (p.fixed_cells && typeof p.fixed_cells === 'object') ? p.fixed_cells : {};

        tr.innerHTML = `
          <td colspan="3" style="padding:14px; background:#F8FAFC;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
              <strong style="font-size:13.5px; color:#0F766E; text-transform:uppercase; display:flex; align-items:center; gap:6px;">
                <span>▦</span> ${p.name || 'TEST MATRIX / TABLE'}
              </strong>
              <span style="font-size:11.5px; color:var(--text-muted);">
                2D Input Grid: Fixed 1st Row & 1st Column &bull; <span style="color:#0284C7; font-weight:600;">🔒 Normal Range Reference</span>
              </span>
            </div>
            <div style="overflow-x:auto; background:#FFF; border:1px solid #CBD5E1; border-radius:6px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
              <table style="width:100%; border-collapse:collapse; font-size:12.5px;">
                <thead>
                  <tr style="background:#0F2C59; color:#FFF;">
                    <th style="padding:8px 10px; border:1px solid #1E3E62; text-align:left; font-size:11.5px; width:180px; background:#0B192C;">
                      ${p.name || 'PARAMETER'}
                    </th>
                    ${cols.map(c => {
                      const isFixed = fixedCols.includes(c);
                      const colBadge = isFixed ? ` <span style="font-size:10px; background:#0284C7; color:#FFF; padding:1px 5px; border-radius:3px;">🔒 Normal Range</span>` : '';
                      return `<th style="padding:8px 10px; border:1px solid #1E3E62; text-align:center; font-size:11.5px;">${c}${colBadge}</th>`;
                    }).join('')}
                  </tr>
                </thead>
                <tbody>
                  ${rows.map(r => `
                    <tr>
                      <td style="padding:8px 10px; font-weight:700; color:#1E293B; background:#F1F5F9; border:1px solid #CBD5E1;">
                        ${r}
                      </td>
                      ${cols.map(c => {
                        const isFixedCol = fixedCols.includes(c);
                        const hasFixedCell = fixedCells[r] && fixedCells[r][c] !== undefined;
                        const isCellFixed = isFixedCol || hasFixedCell;
                        const fixedVal = (fixedCells[r] && fixedCells[r][c] !== undefined) ? fixedCells[r][c] : '';

                        let cellVal = (savedData[r] && savedData[r][c] !== undefined) ? savedData[r][c] : '';
                        if (cellVal === '' && isCellFixed && fixedVal) {
                          cellVal = fixedVal;
                        }

                        const safeR = r.replace(/"/g, '&quot;');
                        const safeC = c.replace(/"/g, '&quot;');
                        const safeVal = (cellVal || '').replace(/"/g, '&quot;');
                        const safeFixed = (fixedVal || '').replace(/"/g, '&quot;');

                        if (isCellFixed) {
                          return `
                            <td style="padding:6px 8px; border:1px solid #CBD5E1; text-align:center; background:#F0F9FF;">
                              <div style="background:#E0F2FE; border:1px solid #BAE6FD; color:#0369A1; font-weight:700; font-size:12px; padding:6px 8px; border-radius:4px; display:flex; align-items:center; justify-content:center; gap:4px;" title="Fixed Reference / Normal Range">
                                <span>${cellVal || fixedVal || '-'}</span>
                                <span style="font-size:10px; opacity:0.8;">🔒</span>
                              </div>
                              <input type="hidden"
                                class="table-cell-input"
                                data-tbl-idx="${idx}"
                                data-row="${safeR}"
                                data-col="${safeC}"
                                value="${safeVal || safeFixed}"
                              >
                            </td>
                          `;
                        } else {
                          return `
                            <td style="padding:4px 6px; border:1px solid #CBD5E1; text-align:center; background:#FFF;">
                              <input type="text"
                                class="table-cell-input"
                                data-tbl-idx="${idx}"
                                data-row="${safeR}"
                                data-col="${safeC}"
                                value="${safeVal}"
                                placeholder="-"
                                style="width:100%; text-align:center; font-weight:600; font-size:13px; padding:6px 4px; border:1.5px solid #E2E8F0; border-radius:4px; outline:none;"
                                onfocus="this.style.borderColor='var(--primary)'; this.style.background='#EFF6FF';"
                                onblur="this.style.borderColor='#E2E8F0'; this.style.background='#FFF';"
                              >
                            </td>
                          `;
                        }
                      }).join('')}
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          </td>
        `;
        tbody.appendChild(tr);
        return;
      }

      const currentVal = savedLookup[p.name] !== undefined ? savedLookup[p.name] : '';
      const tr = document.createElement('tr');

      let unitRef = '';
      if (p.unit && p.ref_range) {
        unitRef = `${p.unit} &bull; ${p.ref_range}`;
      } else {
        unitRef = p.unit || p.ref_range || '-';
      }

      tr.innerHTML = `
        <td><strong style="font-size:13.5px; color:var(--text-main);">${p.name}</strong></td>
        <td>
          <div style="background:#FFF; border:1.5px solid var(--border); border-radius:6px; padding:3px 6px; box-shadow:inset 0 1px 2px rgba(0,0,0,0.03);">
            <input type="text" id="param-input-${idx}" value="${currentVal}" placeholder="Enter ${p.name} container value for report..." style="border:none; outline:none; width:100%; padding:6px 8px; font-size:13.5px; font-weight:600;">
          </div>
        </td>
        <td style="color:var(--text-muted); font-size:12.5px;">${unitRef}</td>
      `;
      tbody.appendChild(tr);
    });

    // Add smart Enter key navigation across all actual inputs
    setTimeout(() => {
      const allInputs = Array.from(tbody.querySelectorAll('input[type="text"]'));
      allInputs.forEach((inp, i) => {
        inp.addEventListener('keydown', (e) => {
          if (e.key === 'Enter') {
            e.preventDefault();
            if (i + 1 < allInputs.length) {
              allInputs[i + 1].focus();
            } else {
              saveActiveTestResults();
            }
          }
        });
      });
    }, 50);
  }

  async function saveActiveTestResults() {
    if (!currentActiveInvoiceId || !activeResultsTestId) {
      alert('Please select an invoice and test from the left list.');
      return;
    }

    const results = [];
    (activeTestParams || []).forEach((p, idx) => {
      if (p.is_section || p.type === 'section') {
        results.push({
          name: p.name,
          value: '',
          unit: '',
          ref_range: '',
          type: 'section',
          is_section: true,
          flag: 'Normal'
        });
        return;
      }

      if (p.is_table || p.type === 'table') {
        const tableData = {};
        const cellInputs = tbody.querySelectorAll(`.table-cell-input[data-tbl-idx="${idx}"]`);
        cellInputs.forEach(inp => {
          const rName = inp.getAttribute('data-row');
          const cName = inp.getAttribute('data-col');
          if (!tableData[rName]) tableData[rName] = {};
          tableData[rName][cName] = inp.value.trim();
        });
        results.push({
          name: p.name || 'Table Grid',
          type: 'table',
          is_table: true,
          columns: p.columns || [],
          rows: p.rows || [],
          fixed_columns: p.fixed_columns || [],
          fixed_cells: p.fixed_cells || {},
          table_data: tableData,
          value: JSON.stringify(tableData),
          flag: 'Normal'
        });
        return;
      }

      const inputEl = document.getElementById(`param-input-${idx}`);
      const val = inputEl ? inputEl.value.trim() : '';

      results.push({
        name: p.name || `Input ${idx + 1}`,
        value: val,
        unit: p.unit || '',
        ref_range: p.ref_range || '',
        flag: 'Normal'
      });
    });

    const saveBtn = document.getElementById('btn-save-results');
    const origBtnText = saveBtn ? saveBtn.innerHTML : '💾 Save Results';
    if (saveBtn) {
      saveBtn.disabled = true;
      saveBtn.innerHTML = '⏳ Saving...';
    }

    try {
      const res = await fetch(`/api/invoices/${currentActiveInvoiceId}/results/${activeResultsTestId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ results })
      });

      if (!res.ok) {
        const err = await res.json();
        alert('Could not save results: ' + (err.detail || 'Server error'));
        return;
      }

      showToast('✓ Results saved successfully!');
      const keepTestId = activeResultsTestId;
      await loadInvoiceForResults(currentActiveInvoiceId);
      if (keepTestId) selectTestForResults(keepTestId);
    } catch (err) {
      console.error(err);
      alert('Error saving results: ' + err.message);
    } finally {
      if (saveBtn) {
        saveBtn.disabled = false;
        saveBtn.innerHTML = origBtnText;
      }
    }
  }

  function printReport() {
    if (!currentActiveInvoiceId) {
      alert('Please select an invoice first.');
      return;
    }
    window.open(`/api/invoices/${currentActiveInvoiceId}/html/report`, '_blank');
  }

  // 4. TEST CATALOG
  async function loadCatalogView() {
    const search = document.getElementById('catalog-filter-input').value || '';

    const res = await fetch(`/api/tests?search=${encodeURIComponent(search)}`);
    const data = await res.json();
    cachedTests = data.tests;

    const tbody = document.getElementById('catalog-table-body');
    tbody.innerHTML = '';
    const curr = appSettings.currency || 'Rs.';
    cachedTests.forEach(t => {
      const actualInputs = (t.parameters || []).filter(p => !p.is_section && p.type !== 'section' && !p.is_table && p.type !== 'table').length;
      const secCount = (t.parameters || []).filter(p => p.is_section || p.type === 'section').length;
      const tblCount = (t.parameters || []).filter(p => p.is_table || p.type === 'table').length;

      const badgeParts = [];
      if (actualInputs > 0) badgeParts.push(`${actualInputs} Input(s)`);
      if (tblCount > 0) badgeParts.push(`${tblCount} Table(s)`);
      if (secCount > 0) badgeParts.push(`${secCount} Section(s)`);
      const badgeText = badgeParts.join(' &bull; ') || '0 Inputs';

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>#${t.id}</strong></td>
        <td><strong>${t.name}</strong></td>
        <td><strong>${curr} ${t.price.toFixed(2)}</strong></td>
        <td><span class="badge" style="background:#E0F2FE; color:#0369A1; font-weight:600;">${badgeText}</span></td>
        <td>
          <button class="btn btn-secondary btn-sm" onclick="editTest(${t.id})">Edit</button>
          <button class="btn btn-danger btn-sm" onclick="deleteTest(${t.id})">Delete</button>
        </td>
      `;
      tbody.appendChild(tr);
    });
  }

  function openTestModal(testData = null) {
    editingTestId = testData ? testData.id : null;
    document.getElementById('test-modal-title').innerText = testData ? 'Edit Medical Test' : 'Add New Medical Test';
    document.getElementById('modal-test-name').value = testData ? testData.name : '';
    document.getElementById('modal-test-price').value = testData ? testData.price.toFixed(2) : '25.00';

    const cont = document.getElementById('modal-params-container');
    cont.innerHTML = '';

    const params = testData && testData.parameters && testData.parameters.length > 0
      ? testData.parameters
      : [{ name: 'Hemoglobin', unit: 'g/dL', ref_range: '13.0 - 17.0' }];

    params.forEach(p => {
      if (p.is_table || p.type === 'table') {
        addTableBuilderRow(p);
      } else if (p.is_section || p.type === 'section') {
        addSectionRow(p);
      } else {
        addParameterRow(p);
      }
    });
    document.getElementById('test-modal').classList.add('active');
  }

  function closeTestModal() {
    document.getElementById('test-modal').classList.remove('active');
  }

  function addParameterRow(data = {}) {
    const cont = document.getElementById('modal-params-container');
    const row = document.createElement('div');
    row.className = 'param-row';
    row.style.display = 'flex';
    row.style.gap = '8px';
    row.style.alignItems = 'center';
    row.style.background = '#F8FAFC';
    row.style.padding = '8px 10px';
    row.style.border = '1px solid var(--border)';
    row.style.borderRadius = '6px';

    row.innerHTML = `
      <div style="flex: 2.2;">
        <input type="text" placeholder="Input Name (e.g. Hemoglobin)" class="pr-name" value="${data.name || ''}" style="font-weight:600;">
      </div>
      <div style="flex: 2.2; background:#FFFFFF; border:1.5px dashed #94A3B8; border-radius:4px; padding:7px 10px; font-size:11.5px; color:#64748B; display:flex; align-items:center;">
        <span>📝 Container for report</span>
      </div>
      <div style="width: 120px;">
        <input type="text" placeholder="Unit (e.g. /HPF)" class="pr-unit" value="${data.unit || ''}">
      </div>
      <div style="width: 160px;">
        <input type="text" placeholder="Normal Range" class="pr-ref" value="${data.ref_range || ''}">
      </div>
      <button type="button" class="btn btn-danger btn-sm" onclick="this.parentElement.remove()" title="Delete Input">✕</button>
    `;
    cont.appendChild(row);
  }

  function addSectionRow(data = {}) {
    const cont = document.getElementById('modal-params-container');
    const row = document.createElement('div');
    row.className = 'section-row modal-section-row';
    row.innerHTML = `
      <span style="font-weight:700; font-size:12px; color:var(--primary); text-transform:uppercase; letter-spacing:0.5px; white-space:nowrap;">📁 Section:</span>
      <input type="text" placeholder="Section Name (e.g. URINE EXAMINATION, MICROSCOPY)" class="sec-name" value="${data.name || ''}" style="flex:1; font-weight:700; background:#FFF; border:1.5px solid #94A3B8; text-transform:uppercase; padding:8px 12px;">
      <button type="button" class="btn btn-danger btn-sm" onclick="this.parentElement.remove()" title="Delete Section">✕</button>
    `;
    cont.appendChild(row);
  }

  function renderBuilderCellHtml(isFixed, val = '') {
    const safeVal = (val || '').replace(/"/g, '&quot;');
    if (isFixed) {
      return `
        <div class="tbl-cell-fixed-wrapper" style="display:flex; flex-direction:column; gap:2px; padding:2px;">
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:9.5px; padding:0 1px;">
            <span style="color:#0369A1; font-weight:700;">🔒 Normal Range</span>
            <button type="button" onclick="toggleCellFixedMode(this)" style="border:none; background:none; color:#0284C7; cursor:pointer; font-size:10px; padding:0; text-decoration:underline;" title="Convert to patient input">⇄ Input</button>
          </div>
          <input type="text" class="tbl-cell-fixed-val" value="${safeVal}" placeholder="e.g. Negative (<1:80)" style="width:100%; font-size:11px; font-weight:600; padding:4px 5px; border:1px solid #38BDF8; border-radius:3px; background:#F0F9FF; text-align:center;">
        </div>
      `;
    } else {
      return `
        <div class="tbl-cell-input-wrapper" style="display:flex; flex-direction:column; gap:2px; padding:2px;">
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:9.5px; padding:0 1px;">
            <span style="color:#64748B; font-weight:600;">📝 Input Cell</span>
            <button type="button" onclick="toggleCellFixedMode(this)" style="border:none; background:none; color:#0284C7; cursor:pointer; font-size:10px; padding:0; text-decoration:underline;" title="Convert to fixed normal range">⇄ Fix</button>
          </div>
          <div style="color:#94A3B8; font-size:11px; padding:4px 2px; background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:3px; text-align:center;">(Patient Result)</div>
        </div>
      `;
    }
  }

  function rebuildTableBuilderContent(block, data = {}) {
    const cols = (data.columns && data.columns.length > 0)
      ? data.columns
      : ['1:20', '1:40', '1:80', '1:160', 'Normal Range'];
    const rows = (data.rows && data.rows.length > 0)
      ? data.rows
      : ["S. Typhi 'O'", "S. Typhi 'H'", "S. Paratyphi 'AH'", "S. Paratyphi 'BH'"];
    const tableName = data.name || 'WIDAL AGGLUTINATION TEST';
    const fixedCols = Array.isArray(data.fixed_columns)
      ? data.fixed_columns
      : (data.columns ? [] : ['Normal Range']);
    const fixedCells = (data.fixed_cells && typeof data.fixed_cells === 'object')
      ? data.fixed_cells
      : (data.columns ? {} : {
          "S. Typhi 'O'": { 'Normal Range': 'Negative (< 1:80)' },
          "S. Typhi 'H'": { 'Normal Range': 'Negative (< 1:80)' },
          "S. Paratyphi 'AH'": { 'Normal Range': 'Negative (< 1:80)' },
          "S. Paratyphi 'BH'": { 'Normal Range': 'Negative (< 1:80)' }
        });

    block.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; flex-wrap:wrap; gap:8px;">
        <div style="display:flex; align-items:center; gap:8px; flex:1; min-width:260px;">
          <span style="font-size:16px;">▦</span>
          <strong style="color:#0F766E; font-size:12.5px; text-transform:uppercase;">Table Name:</strong>
          <input type="text" class="tbl-name" placeholder="e.g. WIDAL TEST, DILUTION MATRIX" value="${(tableName || '').replace(/"/g, '&quot;')}" style="flex:1; font-weight:700; background:#FFF; border:1.5px solid #0D9488; padding:7px 10px; border-radius:5px;">
        </div>
        <div style="display:flex; gap:6px; align-items:center;">
          <span style="font-size:11.5px; color:#0F766E; font-weight:600;">Presets:</span>
          <button type="button" class="btn btn-secondary btn-sm" onclick="applyTablePreset(this, 'widal')" style="font-size:11px; padding:3px 7px;">Widal</button>
          <button type="button" class="btn btn-secondary btn-sm" onclick="applyTablePreset(this, 'sensitivity')" style="font-size:11px; padding:3px 7px;">Sensitivity</button>
          <button type="button" class="btn btn-secondary btn-sm" onclick="applyTablePreset(this, 'semen')" style="font-size:11px; padding:3px 7px;">Semen</button>
          <button type="button" class="btn btn-danger btn-sm" onclick="this.closest('.table-builder-row').remove()" style="padding:4px 8px; font-size:12px;" title="Delete Table">✕</button>
        </div>
      </div>

      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; flex-wrap:wrap; gap:6px;">
        <div style="font-size:11.5px; color:#134E4A;">
          <strong>📌 Fixed 2D Grid:</strong> Define row/column inputs. Click <strong>[🔒 Fixed (Normal Range)]</strong> or <strong>[⇄ Fix]</strong> on cells to set fixed reference values.
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button type="button" class="btn btn-sm" onclick="fixLastColumn(this)" style="background:#0284C7; color:#FFF; padding:4px 9px; font-size:11px; font-weight:700;" title="Convert last column into fixed normal reference ranges">🔒 Fix Last Column (Normal Range)</button>
          <button type="button" class="btn btn-sm" onclick="addTableColumn(this)" style="background:#0D9488; color:#FFF; padding:4px 9px; font-size:11.5px;">+ Add Column</button>
          <button type="button" class="btn btn-sm" onclick="addTableRow(this)" style="background:#0F766E; color:#FFF; padding:4px 9px; font-size:11.5px;">+ Add Row</button>
        </div>
      </div>

      <div style="overflow-x:auto; background:#FFF; border:1px solid #99F6E4; border-radius:6px; padding:4px;">
        <table class="table-builder-grid">
          <thead>
            <tr class="tbl-header-row" style="background:#CCFBF1;">
              <th style="width:170px; font-size:11px; color:#0F766E; text-align:left; background:#CCFBF1; padding:6px 8px;">
                Row Input \\ Col Input ↴
              </th>
              ${cols.map(c => {
                const isColFixed = fixedCols.includes(c);
                const thBg = isColFixed ? '#E0F2FE' : '#CCFBF1';
                const btnClass = isColFixed ? 'btn-mode-fixed' : 'btn-mode-input';
                const btnText = isColFixed ? '🔒 Fixed (Normal Range)' : '📝 Patient Input';
                const btnBg = isColFixed ? '#0284C7' : '#F1F5F9';
                const btnColor = isColFixed ? '#FFF' : '#475569';
                const btnBorder = isColFixed ? '#0369A1' : '#CBD5E1';
                return `
                  <th class="tbl-col-th" style="padding:5px 4px; text-align:center; background:${thBg}; min-width:130px;">
                    <div style="display:flex; flex-direction:column; gap:3px;">
                      <div style="display:flex; align-items:center; gap:2px;">
                        <input type="text" class="tbl-col-header" value="${(c || '').replace(/"/g, '&quot;')}" placeholder="Col name" style="font-weight:700; font-size:12px; text-align:center; padding:3px; border:1px solid #14B8A6; border-radius:3px; width:100%; background:#FFF;">
                        <button type="button" onclick="removeTableColumn(this)" style="border:none; background:none; color:#DC2626; cursor:pointer; font-size:13px; font-weight:bold; padding:2px;" title="Remove Column">&times;</button>
                      </div>
                      <button type="button" class="btn-col-mode-toggle ${btnClass}" onclick="toggleColumnFixedMode(this)" style="background:${btnBg}; color:${btnColor}; border:1px solid ${btnBorder}; border-radius:3px; font-size:10px; font-weight:700; padding:2px 4px; cursor:pointer;" title="Click to toggle between Patient Input and Fixed Normal Range">
                        ${btnText}
                      </button>
                    </div>
                  </th>
                `;
              }).join('')}
            </tr>
          </thead>
          <tbody>
            ${rows.map(r => `
              <tr class="tbl-body-row">
                <td style="padding:4px; background:#F8FAFC; width:170px;">
                  <div style="display:flex; align-items:center; gap:2px;">
                    <input type="text" class="tbl-row-header" value="${(r || '').replace(/"/g, '&quot;')}" placeholder="Row name" style="font-weight:700; font-size:12px; padding:4px 6px; border:1px solid #94A3B8; border-radius:3px; width:100%;">
                    <button type="button" onclick="removeTableRow(this)" style="border:none; background:none; color:#DC2626; cursor:pointer; font-size:13px; font-weight:bold; padding:2px;" title="Remove Row">&times;</button>
                  </div>
                </td>
                ${cols.map(c => {
                  const isColFixed = fixedCols.includes(c);
                  const hasFixedVal = (fixedCells[r] && fixedCells[r][c] !== undefined);
                  const isFixed = isColFixed || hasFixedVal;
                  const cellVal = hasFixedVal ? fixedCells[r][c] : '';
                  const tdClass = isFixed ? 'tbl-grid-cell tbl-grid-cell-fixed' : 'tbl-grid-cell tbl-grid-cell-input';
                  const tdBg = isFixed ? '#F0F9FF' : '#FFF';
                  return `
                    <td class="${tdClass}" style="text-align:center; padding:3px; background:${tdBg};">
                      ${renderBuilderCellHtml(isFixed, cellVal)}
                    </td>
                  `;
                }).join('')}
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    `;
  }

  function addTableBuilderRow(data = {}) {
    const cont = document.getElementById('modal-params-container');
    const block = document.createElement('div');
    block.className = 'table-builder-row table-builder-block';
    cont.appendChild(block);
    rebuildTableBuilderContent(block, data);
  }

  function addTableColumn(btn) {
    const block = btn.closest('.table-builder-row');
    const headerRow = block.querySelector('.tbl-header-row');
    const bodyRows = block.querySelectorAll('.tbl-body-row');
    const colCount = headerRow.children.length;

    const th = document.createElement('th');
    th.className = 'tbl-col-th';
    th.style.padding = '5px 4px';
    th.style.textAlign = 'center';
    th.style.background = '#CCFBF1';
    th.style.minWidth = '130px';
    th.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:3px;">
        <div style="display:flex; align-items:center; gap:2px;">
          <input type="text" class="tbl-col-header" value="Col ${colCount}" placeholder="Col name" style="font-weight:700; font-size:12px; text-align:center; padding:3px; border:1px solid #14B8A6; border-radius:3px; width:100%; background:#FFF;">
          <button type="button" onclick="removeTableColumn(this)" style="border:none; background:none; color:#DC2626; cursor:pointer; font-size:13px; font-weight:bold; padding:2px;" title="Remove Column">&times;</button>
        </div>
        <button type="button" class="btn-col-mode-toggle btn-mode-input" onclick="toggleColumnFixedMode(this)" style="background:#F1F5F9; color:#475569; border:1px solid #CBD5E1; border-radius:3px; font-size:10px; font-weight:700; padding:2px 4px; cursor:pointer;" title="Click to toggle between Patient Input and Fixed Normal Range">
          📝 Patient Input
        </button>
      </div>
    `;
    headerRow.appendChild(th);

    bodyRows.forEach(tr => {
      const td = document.createElement('td');
      td.className = 'tbl-grid-cell tbl-grid-cell-input';
      td.style.textAlign = 'center';
      td.style.padding = '3px';
      td.style.background = '#FFF';
      td.innerHTML = renderBuilderCellHtml(false);
      tr.appendChild(td);
    });
  }

  function removeTableColumn(btn) {
    const th = btn.closest('th');
    const headerRow = th.parentElement;
    if (headerRow.children.length <= 2) {
      alert('Table must have at least one column.');
      return;
    }
    const colIdx = Array.from(headerRow.children).indexOf(th);
    const block = btn.closest('.table-builder-row');
    const bodyRows = block.querySelectorAll('.tbl-body-row');

    th.remove();
    bodyRows.forEach(tr => {
      if (tr.children[colIdx]) {
        tr.children[colIdx].remove();
      }
    });
  }

  function addTableRow(btn) {
    const block = btn.closest('.table-builder-row');
    const tbody = block.querySelector('tbody');
    const headerRow = block.querySelector('.tbl-header-row');
    const thCols = Array.from(headerRow.querySelectorAll('.tbl-col-th'));
    const rowCount = tbody.children.length + 1;

    const tr = document.createElement('tr');
    tr.className = 'tbl-body-row';
    let cellsHtml = `
      <td style="padding:4px; background:#F8FAFC; width:170px;">
        <div style="display:flex; align-items:center; gap:2px;">
          <input type="text" class="tbl-row-header" value="Row ${rowCount}" placeholder="Row name" style="font-weight:700; font-size:12px; padding:4px 6px; border:1px solid #94A3B8; border-radius:3px; width:100%;">
          <button type="button" onclick="removeTableRow(this)" style="border:none; background:none; color:#DC2626; cursor:pointer; font-size:13px; font-weight:bold; padding:2px;" title="Remove Row">&times;</button>
        </div>
      </td>
    `;

    thCols.forEach(th => {
      const toggleBtn = th.querySelector('.btn-col-mode-toggle');
      const isFixed = toggleBtn && toggleBtn.classList.contains('btn-mode-fixed');
      const tdClass = isFixed ? 'tbl-grid-cell tbl-grid-cell-fixed' : 'tbl-grid-cell tbl-grid-cell-input';
      const tdBg = isFixed ? '#F0F9FF' : '#FFF';
      cellsHtml += `<td class="${tdClass}" style="text-align:center; padding:3px; background:${tdBg};">${renderBuilderCellHtml(isFixed)}</td>`;
    });

    tr.innerHTML = cellsHtml;
    tbody.appendChild(tr);
  }

  function removeTableRow(btn) {
    const tr = btn.closest('tr');
    const tbody = tr.parentElement;
    if (tbody.children.length <= 1) {
      alert('Table must have at least one row.');
      return;
    }
    tr.remove();
  }

  function toggleColumnFixedMode(btn) {
    const th = btn.closest('th');
    const tr = th.parentElement;
    const colIdx = Array.from(tr.children).indexOf(th);
    const block = btn.closest('.table-builder-row');
    const bodyRows = block.querySelectorAll('.tbl-body-row');

    const isCurrentlyFixed = btn.classList.contains('btn-mode-fixed');
    const willBeFixed = !isCurrentlyFixed;

    if (willBeFixed) {
      btn.classList.remove('btn-mode-input');
      btn.classList.add('btn-mode-fixed');
      btn.style.background = '#0284C7';
      btn.style.color = '#FFF';
      btn.style.borderColor = '#0369A1';
      btn.innerHTML = '🔒 Fixed (Normal Range)';
      th.style.background = '#E0F2FE';

      bodyRows.forEach(row => {
        const td = row.children[colIdx];
        if (td) {
          td.classList.remove('tbl-grid-cell-input');
          td.classList.add('tbl-grid-cell-fixed');
          td.style.background = '#F0F9FF';
          const existingVal = td.querySelector('.tbl-cell-fixed-val') ? td.querySelector('.tbl-cell-fixed-val').value : '';
          td.innerHTML = renderBuilderCellHtml(true, existingVal);
        }
      });
    } else {
      btn.classList.remove('btn-mode-fixed');
      btn.classList.add('btn-mode-input');
      btn.style.background = '#F1F5F9';
      btn.style.color = '#475569';
      btn.style.borderColor = '#CBD5E1';
      btn.innerHTML = '📝 Patient Input';
      th.style.background = '#CCFBF1';

      bodyRows.forEach(row => {
        const td = row.children[colIdx];
        if (td) {
          td.classList.remove('tbl-grid-cell-fixed');
          td.classList.add('tbl-grid-cell-input');
          td.style.background = '#FFF';
          td.innerHTML = renderBuilderCellHtml(false);
        }
      });
    }
  }

  function toggleCellFixedMode(btn) {
    const td = btn.closest('td');
    if (!td) return;
    const isCurrentlyFixed = td.classList.contains('tbl-grid-cell-fixed');
    if (isCurrentlyFixed) {
      td.classList.remove('tbl-grid-cell-fixed');
      td.classList.add('tbl-grid-cell-input');
      td.style.background = '#FFF';
      td.innerHTML = renderBuilderCellHtml(false);
    } else {
      td.classList.remove('tbl-grid-cell-input');
      td.classList.add('tbl-grid-cell-fixed');
      td.style.background = '#F0F9FF';
      td.innerHTML = renderBuilderCellHtml(true, '');
      const inp = td.querySelector('.tbl-cell-fixed-val');
      if (inp) inp.focus();
    }
  }

  function fixLastColumn(btn) {
    const block = btn.closest('.table-builder-row');
    const headerRow = block.querySelector('.tbl-header-row');
    const thCols = Array.from(headerRow.querySelectorAll('.tbl-col-th'));
    if (thCols.length === 0) return;
    const lastTh = thCols[thCols.length - 1];
    const toggleBtn = lastTh.querySelector('.btn-col-mode-toggle');
    if (toggleBtn && !toggleBtn.classList.contains('btn-mode-fixed')) {
      toggleColumnFixedMode(toggleBtn);
    }
    const colInp = lastTh.querySelector('.tbl-col-header');
    if (colInp && (colInp.value.startsWith('Col ') || !colInp.value)) {
      colInp.value = 'Normal Range';
    }
  }

  function applyTablePreset(btn, presetType) {
    const block = btn.closest('.table-builder-row');
    let data = {};

    if (presetType === 'widal') {
      data = {
        name: 'WIDAL AGGLUTINATION TEST',
        columns: ['1:20', '1:40', '1:80', '1:160', '1:320', 'Normal Range'],
        rows: ["S. Typhi 'O'", "S. Typhi 'H'", "S. Paratyphi 'AH'", "S. Paratyphi 'BH'"],
        fixed_columns: ['Normal Range'],
        fixed_cells: {
          "S. Typhi 'O'": { 'Normal Range': 'Negative (< 1:80)' },
          "S. Typhi 'H'": { 'Normal Range': 'Negative (< 1:80)' },
          "S. Paratyphi 'AH'": { 'Normal Range': 'Negative (< 1:80)' },
          "S. Paratyphi 'BH'": { 'Normal Range': 'Negative (< 1:80)' }
        }
      };
    } else if (presetType === 'sensitivity') {
      data = {
        name: 'ANTIBIOTIC SENSITIVITY TEST',
        columns: ['Disc Content', 'Zone (mm)', 'Cutoff / Interpretation'],
        rows: ['Amikacin (AK)', 'Ceftriaxone (CRO)', 'Ciprofloxacin (CIP)', 'Meropenem (MEM)', 'Co-Amoxiclav (AMC)'],
        fixed_columns: ['Cutoff / Interpretation'],
        fixed_cells: {
          'Amikacin (AK)': { 'Cutoff / Interpretation': 'Sensitive >= 17mm' },
          'Ceftriaxone (CRO)': { 'Cutoff / Interpretation': 'Sensitive >= 21mm' },
          'Ciprofloxacin (CIP)': { 'Cutoff / Interpretation': 'Sensitive >= 21mm' },
          'Meropenem (MEM)': { 'Cutoff / Interpretation': 'Sensitive >= 16mm' },
          'Co-Amoxiclav (AMC)': { 'Cutoff / Interpretation': 'Sensitive >= 18mm' }
        }
      };
    } else if (presetType === 'semen') {
      data = {
        name: 'SEMEN MOTILITY EXAMINATION',
        columns: ['0.5 Hr', '1.0 Hr', '2.0 Hr', '3.0 Hr', 'Normal Reference'],
        rows: ['Active Motile', 'Sluggish Motile', 'Non-Motile'],
        fixed_columns: ['Normal Reference'],
        fixed_cells: {
          'Active Motile': { 'Normal Reference': '> 50%' },
          'Sluggish Motile': { 'Normal Reference': '< 20%' },
          'Non-Motile': { 'Normal Reference': '< 30%' }
        }
      };
    }

    rebuildTableBuilderContent(block, data);
  }

  async function saveTestFromModal() {
    const name = document.getElementById('modal-test-name').value.trim();
    const price = parseFloat(document.getElementById('modal-test-price').value) || 0;

    if (!name) {
      alert('Test Name is required.');
      return;
    }

    const container = document.getElementById('modal-params-container');
    const rows = Array.from(container.children);
    const parameters = [];

    rows.forEach(r => {
      if (r.classList.contains('section-row')) {
        const secInput = r.querySelector('.sec-name');
        const secName = secInput ? secInput.value.trim() : '';
        if (secName) {
          parameters.push({
            name: secName.toUpperCase(),
            type: 'section',
            is_section: true,
            unit: '',
            ref_range: ''
          });
        }
      } else if (r.classList.contains('param-row')) {
        const pName = r.querySelector('.pr-name') ? r.querySelector('.pr-name').value.trim() : '';
        const pUnit = r.querySelector('.pr-unit') ? r.querySelector('.pr-unit').value.trim() : '';
        const pRef = r.querySelector('.pr-ref') ? r.querySelector('.pr-ref').value.trim() : '';
        if (pName) {
          parameters.push({
            name: pName,
            unit: pUnit,
            ref_range: pRef,
            type: 'text'
          });
        }
      } else if (r.classList.contains('table-builder-row')) {
        const tName = r.querySelector('.tbl-name') ? r.querySelector('.tbl-name').value.trim() : 'TABLE';
        const thCols = Array.from(r.querySelectorAll('.tbl-col-th'));
        const bodyRows = Array.from(r.querySelectorAll('.tbl-body-row'));

        const cols = thCols.map(th => {
          const inp = th.querySelector('.tbl-col-header');
          return inp ? inp.value.trim() : '';
        }).filter(Boolean);

        const rowLabels = bodyRows.map(tr => {
          const inp = tr.querySelector('.tbl-row-header');
          return inp ? inp.value.trim() : '';
        }).filter(Boolean);

        if (cols.length > 0 && rowLabels.length > 0) {
          const fixedCols = [];
          const fixedCells = {};

          thCols.forEach((th, cIdx) => {
            const colName = cols[cIdx];
            if (!colName) return;
            const toggleBtn = th.querySelector('.btn-col-mode-toggle');
            if (toggleBtn && toggleBtn.classList.contains('btn-mode-fixed')) {
              fixedCols.push(colName);
            }
          });

          bodyRows.forEach((tr, rIdx) => {
            const rowName = rowLabels[rIdx];
            if (!rowName) return;
            const tds = Array.from(tr.children).slice(1);
            tds.forEach((td, cIdx) => {
              const colName = cols[cIdx];
              if (!colName) return;
              if (td.classList.contains('tbl-grid-cell-fixed')) {
                const valInp = td.querySelector('.tbl-cell-fixed-val');
                const cellVal = valInp ? valInp.value.trim() : '';
                if (!fixedCells[rowName]) fixedCells[rowName] = {};
                fixedCells[rowName][colName] = cellVal;
              }
            });
          });

          parameters.push({
            name: tName || 'TABLE',
            type: 'table',
            is_table: true,
            columns: cols,
            rows: rowLabels,
            fixed_columns: fixedCols,
            fixed_cells: fixedCells
          });
        }
      }
    });

    const payload = { name, category: "General", price, parameters };
    if (editingTestId) {
      await fetch('/api/tests/' + editingTestId, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      showToast(`Test '${name}' updated!`);
    } else {
      await fetch('/api/tests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      showToast(`Test '${name}' created!`);
    }

    closeTestModal();
    loadCatalogView();
  }

  function editTest(testId) {
    const t = cachedTests.find(item => item.id === testId);
    if (t) openTestModal(t);
  }

  async function deleteTest(testId) {
    if (!confirm('Are you sure you want to delete this test?')) return;
    await fetch('/api/tests/' + testId, { method: 'DELETE' });
    showToast('Test deleted');
    loadCatalogView();
  }

  // 5. HISTORY & RECORDS
  async function loadHistoryView() {
    const search = document.getElementById('history-search').value || '';
    const status = document.getElementById('history-status').value || 'All';

    const res = await fetch(`/api/invoices?search=${encodeURIComponent(search)}&status=${encodeURIComponent(status)}`);
    const invoices = await res.json();
    const tbody = document.getElementById('history-tbody');
    tbody.innerHTML = '';

    invoices.forEach(inv => {
      const net = Math.max(0, inv.total_amount - inv.discount);
      const due = Math.max(0, net - inv.paid_amount);
      const badgeCls = inv.status === 'Paid' ? 'badge-paid' : (inv.status === 'Partial' ? 'badge-partial' : 'badge-pending');
      const curr = appSettings.currency || 'Rs.';

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>INV-${String(inv.id).padStart(5, '0')}</strong></td>
        <td><strong>${inv.patient_name.toUpperCase()}</strong></td>
        <td>${inv.patient_phone || '-'}</td>
        <td>${inv.doctor_name || 'Self'}</td>
        <td>${inv.test_ids.length} tests</td>
        <td>${curr} ${net.toFixed(2)}</td>
        <td>${curr} ${inv.paid_amount.toFixed(2)}</td>
        <td style="color:${due > 0 ? 'var(--danger)' : 'var(--success)'}; font-weight:bold;">${curr} ${due.toFixed(2)}</td>
        <td><span class="badge ${badgeCls}">${inv.status}</span></td>
        <td style="font-size:12px; color:var(--text-muted);">${inv.created_at.slice(0, 16)}</td>
        <td>
          <a class="btn btn-primary btn-sm" href="/api/invoices/${inv.id}/html/report" target="_blank" style="padding:4px 9px;">👁️ View</a>
          ${due > 0 ? `<button class="btn btn-secondary btn-sm" onclick="collectPayment(${inv.id}, ${net}, ${inv.paid_amount})" style="padding:4px 9px;">Pay</button>` : ''}
          <button class="btn btn-danger btn-sm" onclick="deleteInvoice(${inv.id})" style="padding:4px 9px;">🗑️ Delete</button>
        </td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function deleteInvoice(invId) {
    if (!confirm(`Are you sure you want to permanently delete Invoice #INV-${String(invId).padStart(5, '0')} and its records from the database?`)) {
      return;
    }
    try {
      const res = await fetch(`/api/invoices/${invId}`, { method: 'DELETE' });
      if (res.ok) {
        showToast(`Invoice #INV-${String(invId).padStart(5, '0')} deleted successfully.`);
        if (typeof loadDashboard === 'function') loadDashboard();
        if (typeof loadHistoryView === 'function') loadHistoryView();
        if (typeof loadResultsInvoicesDropdown === 'function') loadResultsInvoicesDropdown();
        if (currentActiveInvoiceId === invId) {
          currentActiveInvoiceId = null;
        }
      } else {
        alert('Failed to delete invoice.');
      }
    } catch (err) {
      console.error(err);
      alert('Error deleting invoice: ' + err.message);
    }
  }

  async function collectPayment(invId, net, currentPaid) {
    const curr = appSettings.currency || 'Rs.';
    const remaining = Math.max(0, net - currentPaid);
    const amtStr = prompt(`Invoice INV-${String(invId).padStart(5, '0')}\\nNet Total: ${curr} ${net.toFixed(2)}\\nCurrently Paid: ${curr} ${currentPaid.toFixed(2)}\\nEnter new total paid amount:`, net.toFixed(2));
    if (amtStr === null) return;
    const paidVal = parseFloat(amtStr);
    if (isNaN(paidVal) || paidVal < 0) {
      alert('Please enter a valid payment amount.');
      return;
    }

    await fetch(`/api/invoices/${invId}/payment`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ paid_amount: paidVal })
    });
    showToast('Payment updated successfully!');
    loadHistoryView();
  }

  // 6. SETTINGS
  async function loadSettingsView() {
    const res = await fetch('/api/settings');
    const s = await res.json();
    appSettings = s;
    applyBranding(s);
    document.getElementById('set-name').value = s.lab_name || '';
    document.getElementById('set-tagline').value = s.tagline || '';
    document.getElementById('set-address').value = s.address || '';
    document.getElementById('set-phone').value = s.phone || '';
    document.getElementById('set-email').value = s.email || '';
    document.getElementById('set-currency').value = s.currency || 'Rs.';
    document.getElementById('set-director').value = s.director || '';
    document.getElementById('set-tech').value = s.technician || '';
    document.getElementById('set-footer').value = s.footer_note || '';
    updateLivePreview();
  }

  async function saveSettings() {
    const name = document.getElementById('set-name').value.trim();
    if (!name) {
      showToast('Laboratory Name cannot be blank!', true);
      document.getElementById('set-name').focus();
      return;
    }

    const payload = {
      lab_name: name,
      tagline: document.getElementById('set-tagline').value.trim(),
      address: document.getElementById('set-address').value.trim(),
      phone: document.getElementById('set-phone').value.trim(),
      email: document.getElementById('set-email').value.trim(),
      currency: document.getElementById('set-currency').value.trim() || 'Rs.',
      director: document.getElementById('set-director').value.trim(),
      technician: document.getElementById('set-tech').value.trim(),
      footer_note: document.getElementById('set-footer').value.trim()
    };

    try {
      const res = await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (res.ok) {
        appSettings = data.settings || payload;
        applyBranding(appSettings);
        updateLivePreview();
        showToast('✓ Settings saved! Name, address & phone applied immediately to all new invoices & reports.');
      } else {
        showToast('Failed to save settings: ' + (data.detail || 'Error'), true);
      }
    } catch (e) {
      showToast('Error saving settings: ' + e.message, true);
    }
  }

  // INITIAL LOAD
  window.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
  });
</script>
</body>
</html>
"""

def main():
    print("=" * 65)
    print(" ApexLab Diagnostics — Local Web Server")
    print(" URL: http://localhost:8000")
    print(" Database: Local SQLite (lab_database.db)")
    print(" 100% Offline & Zero Remote API Dependencies")
    print("=" * 65)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

if __name__ == "__main__":
    main()
