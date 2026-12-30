"""
Database Manager for Medical Laboratory Management System.
Provides structured CRUD operations for tests, patients, invoices, test results, and lab settings.
"""

import json
from datetime import datetime, date
from typing import List, Dict, Any, Optional, Tuple
from database import get_connection, init_database

# Ensure database is initialized
init_database()

class DBManager:
    """Encapsulates all database transactions and queries."""

    # ------------------ SETTINGS ------------------
    @staticmethod
    def get_settings() -> Dict[str, str]:
        """Fetch all laboratory configuration key-value pairs."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM settings")
        rows = cursor.fetchall()
        conn.close()
        return {row["key"]: row["value"] for row in rows}

    @staticmethod
    def update_settings(settings: Dict[str, str]) -> None:
        """Update or insert laboratory configuration settings."""
        conn = get_connection()
        cursor = conn.cursor()
        for key, value in settings.items():
            cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
        conn.commit()
        conn.close()

    # ------------------ TESTS CATALOG ------------------
    @staticmethod
    def get_all_tests(category: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve all tests with parsed parameters, optionally filtered."""
        conn = get_connection()
        cursor = conn.cursor()
        query = "SELECT * FROM tests WHERE 1=1"
        params = []

        if category and category != "All":
            query += " AND category = ?"
            params.append(category)

        if search:
            query += " AND (name LIKE ? OR category LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])

        query += " ORDER BY category ASC, name ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        result = []
        for row in rows:
            data = dict(row)
            try:
                data["parameters"] = json.loads(data["parameters"])
            except Exception:
                data["parameters"] = []
            result.append(data)
        return result

    @staticmethod
    def get_test_categories() -> List[str]:
        """Get list of distinct test categories."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM tests ORDER BY category ASC")
        rows = cursor.fetchall()
        conn.close()
        return [row["category"] for row in rows if row["category"]]

    @staticmethod
    def get_test_by_id(test_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a single test by ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tests WHERE id = ?", (test_id,))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        data = dict(row)
        try:
            data["parameters"] = json.loads(data["parameters"])
        except Exception:
            data["parameters"] = []
        return data

    @staticmethod
    def add_test(name: str, category: str, price: float, parameters: List[Dict[str, Any]]) -> int:
        """Add a new test definition to the catalog."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tests (name, category, price, parameters) VALUES (?, ?, ?, ?)",
            (name.strip(), category.strip(), float(price), json.dumps(parameters))
        )
        test_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return test_id

    @staticmethod
    def update_test(test_id: int, name: str, category: str, price: float, parameters: List[Dict[str, Any]]) -> None:
        """Update an existing test definition."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE tests SET name = ?, category = ?, price = ?, parameters = ? WHERE id = ?",
            (name.strip(), category.strip(), float(price), json.dumps(parameters), test_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete_test(test_id: int) -> None:
        """Delete a test definition."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tests WHERE id = ?", (test_id,))
        conn.commit()
        conn.close()

    # ------------------ PATIENTS ------------------
    @staticmethod
    def search_patients(query: str = "") -> List[Dict[str, Any]]:
        """Search patients by name or phone, or return latest patients if empty."""
        conn = get_connection()
        cursor = conn.cursor()
        if query.strip():
            term = f"%{query.strip()}%"
            cursor.execute(
                "SELECT * FROM patients WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC LIMIT 50",
                (term, term)
            )
        else:
            cursor.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 50")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def get_patient_by_id(patient_id: int) -> Optional[Dict[str, Any]]:
        """Fetch patient details by ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM patients WHERE id = ?", (patient_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def add_patient(name: str, age: int, gender: str, phone: str, doctor_name: str) -> int:
        """Register a new patient and return the generated patient ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO patients (name, age, gender, phone, doctor_name) VALUES (?, ?, ?, ?, ?)",
            (name.strip(), int(age), gender.strip(), phone.strip(), (doctor_name or "Self / Walk-in").strip())
        )
        patient_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return patient_id

    @staticmethod
    def update_patient(patient_id: int, name: str, age: int, gender: str, phone: str, doctor_name: str) -> None:
        """Update existing patient details."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE patients SET name = ?, age = ?, gender = ?, phone = ?, doctor_name = ? WHERE id = ?",
            (name.strip(), int(age), gender.strip(), phone.strip(), (doctor_name or "Self / Walk-in").strip(), patient_id)
        )
        conn.commit()
        conn.close()

    # ------------------ INVOICES & BILLING ------------------
    @staticmethod
    def create_invoice(patient_id: int, test_ids: List[int], total_amount: float, discount: float, paid_amount: float) -> int:
        """Create a new billing invoice."""
        net_amount = max(0.0, total_amount - discount)
        if paid_amount >= net_amount:
            status = "Paid"
        elif paid_amount > 0:
            status = "Partial"
        else:
            status = "Pending"

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO invoices (patient_id, test_ids, total_amount, discount, paid_amount, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (patient_id, json.dumps(test_ids), float(total_amount), float(discount), float(paid_amount), status)
        )
        invoice_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return invoice_id

    @staticmethod
    def get_all_invoices(status_filter: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve invoices with patient info, optionally filtered."""
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            SELECT i.*, p.name AS patient_name, p.phone AS patient_phone, p.doctor_name
            FROM invoices i
            JOIN patients p ON i.patient_id = p.id
            WHERE 1=1
        """
        params = []

        if status_filter and status_filter != "All":
            query += " AND i.status = ?"
            params.append(status_filter)

        if search:
            query += " AND (p.name LIKE ? OR p.phone LIKE ? OR i.id = ?)"
            val = search.strip()
            params.extend([f"%{val}%", f"%{val}%", val if val.isdigit() else -1])

        query += " ORDER BY i.id DESC LIMIT 200"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            inv = dict(row)
            try:
                inv["test_ids"] = json.loads(inv["test_ids"])
            except Exception:
                inv["test_ids"] = []
            results.append(inv)
        return results

    @staticmethod
    def get_invoice_by_id(invoice_id: int) -> Optional[Dict[str, Any]]:
        """Fetch complete invoice data including patient and associated tests."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT i.*, p.name AS patient_name, p.age AS patient_age, p.gender AS patient_gender,
                   p.phone AS patient_phone, p.doctor_name
            FROM invoices i
            JOIN patients p ON i.patient_id = p.id
            WHERE i.id = ?
        """, (invoice_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None

        invoice_data = dict(row)
        try:
            invoice_data["test_ids"] = json.loads(invoice_data["test_ids"])
        except Exception:
            invoice_data["test_ids"] = []

        # Fetch associated tests
        tests_list = []
        if invoice_data["test_ids"]:
            placeholders = ",".join("?" * len(invoice_data["test_ids"]))
            cursor.execute(f"SELECT * FROM tests WHERE id IN ({placeholders})", invoice_data["test_ids"])
            test_rows = cursor.fetchall()
            for tr in test_rows:
                td = dict(tr)
                try:
                    td["parameters"] = json.loads(td["parameters"])
                except Exception:
                    td["parameters"] = []
                tests_list.append(td)

        invoice_data["tests"] = tests_list
        conn.close()
        return invoice_data

    @staticmethod
    def update_invoice_payment(invoice_id: int, paid_amount: float) -> None:
        """Update paid amount and re-evaluate invoice status."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT total_amount, discount FROM invoices WHERE id = ?", (invoice_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return

        total = row["total_amount"]
        discount = row["discount"]
        net = max(0.0, total - discount)

        if paid_amount >= net:
            status = "Paid"
        elif paid_amount > 0:
            status = "Partial"
        else:
            status = "Pending"

        cursor.execute(
            "UPDATE invoices SET paid_amount = ?, status = ? WHERE id = ?",
            (float(paid_amount), status, invoice_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete_invoice(invoice_id: int) -> None:
        """Permanently delete an invoice and its associated test results."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM test_results WHERE invoice_id = ?", (invoice_id,))
        cursor.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
        conn.commit()
        conn.close()

    # ------------------ TEST RESULTS ------------------
    @staticmethod
    def save_test_result(invoice_id: int, test_id: int, results_data: List[Dict[str, Any]]) -> None:
        """Insert or update results for a specific test under an invoice."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO test_results (invoice_id, test_id, results_data)
            VALUES (?, ?, ?)
            ON CONFLICT(invoice_id, test_id) DO UPDATE SET
                results_data = excluded.results_data,
                created_at = CURRENT_TIMESTAMP
        """, (invoice_id, test_id, json.dumps(results_data)))
        conn.commit()
        conn.close()

    @staticmethod
    def get_test_results_for_invoice(invoice_id: int) -> Dict[int, List[Dict[str, Any]]]:
        """Fetch all entered results for an invoice, indexed by test_id."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT test_id, results_data FROM test_results WHERE invoice_id = ?", (invoice_id,))
        rows = cursor.fetchall()
        conn.close()

        res_dict = {}
        for row in rows:
            try:
                res_dict[row["test_id"]] = json.loads(row["results_data"])
            except Exception:
                res_dict[row["test_id"]] = []
        return res_dict

    @staticmethod
    def get_invoice_result_status(invoice_id: int) -> Tuple[int, int]:
        """Return (completed_tests_count, total_tests_count) for an invoice."""
        invoice = DBManager.get_invoice_by_id(invoice_id)
        if not invoice:
            return (0, 0)
        total_tests = len(invoice.get("test_ids", []))
        results = DBManager.get_test_results_for_invoice(invoice_id)
        completed = len(results)
        return (completed, total_tests)

    # ------------------ DASHBOARD METRICS ------------------
    @staticmethod
    def get_dashboard_stats() -> Dict[str, Any]:
        """Calculate high-level metrics for dashboard."""
        conn = get_connection()
        cursor = conn.cursor()

        # Total Patients
        cursor.execute("SELECT COUNT(*) FROM patients")
        total_patients = cursor.fetchone()[0]

        # Invoices summary
        cursor.execute("""
            SELECT
                COUNT(*) as total_invoices,
                COALESCE(SUM(total_amount - discount), 0.0) as total_revenue,
                COALESCE(SUM(paid_amount), 0.0) as total_collected,
                COALESCE(SUM(CASE WHEN status != 'Paid' THEN (total_amount - discount - paid_amount) ELSE 0 END), 0.0) as total_due
            FROM invoices
        """)
        inv_row = cursor.fetchone()

        # Invoices today
        today_str = date.today().isoformat()
        cursor.execute("SELECT COUNT(*) FROM invoices WHERE DATE(created_at) = DATE(?)", (today_str,))
        today_invoices = cursor.fetchone()[0]

        # Total available test catalog items
        cursor.execute("SELECT COUNT(*) FROM tests")
        total_tests_catalog = cursor.fetchone()[0]

        conn.close()

        return {
            "total_patients": total_patients,
            "total_invoices": inv_row["total_invoices"],
            "today_invoices": today_invoices,
            "total_revenue": inv_row["total_revenue"],
            "total_collected": inv_row["total_collected"],
            "total_due": inv_row["total_due"],
            "total_tests_catalog": total_tests_catalog
        }
