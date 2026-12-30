"""
Invoices and Reports History Module for Medical Laboratory Management System.
Allows searching historical patient records, updating pending payments, and re-printing invoices/reports.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Dict, Any, List, Optional
from db_manager import DBManager
from ui.theme import COLORS, FONTS
from pdf_generator import generate_invoice_html, generate_batch_invoices_html, generate_report_html, open_document


class PaymentDialog(tk.Toplevel):
    """Modal dialog to collect balance payments."""

    def __init__(self, parent: tk.Widget, invoice: Dict[str, Any]):
        super().__init__(parent)
        self.invoice = invoice
        self.title(f"Receive Payment - INV-{invoice['id']:05d}")
        self.geometry("380x300")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.updated = False
        self.configure(bg=COLORS["card_bg"])
        self._build_ui()
        self.center_window()

    def center_window(self) -> None:
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build_ui(self) -> None:
        padding = tk.Frame(self, bg=COLORS["card_bg"], padx=20, pady=15)
        padding.pack(fill="both", expand=True)

        settings = DBManager.get_settings()
        currency = settings.get("currency", "PKR")

        net = max(0.0, self.invoice["total_amount"] - self.invoice["discount"])
        paid = self.invoice["paid_amount"]
        due = max(0.0, net - paid)

        tk.Label(padding, text=f"Update Payment for INV-{self.invoice['id']:05d}", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"]).pack(anchor="w", pady=(0, 10))

        info_frame = tk.Frame(padding, bg=COLORS["app_bg"], padx=10, pady=8)
        info_frame.pack(fill="x", pady=(0, 10))

        tk.Label(info_frame, text=f"Patient: {self.invoice.get('patient_name', '').upper()}", font=FONTS["body_bold"], bg=COLORS["app_bg"]).pack(anchor="w")
        tk.Label(info_frame, text=f"Net Total: {currency} {net:.2f} | Currently Paid: {currency} {paid:.2f}", font=FONTS["small"], bg=COLORS["app_bg"]).pack(anchor="w")
        tk.Label(info_frame, text=f"Remaining Balance Due: {currency} {due:.2f}", font=FONTS["body_bold"], fg=COLORS["danger"], bg=COLORS["app_bg"]).pack(anchor="w", pady=(2, 0))

        # Additional payment entry
        tk.Label(padding, text=f"New Total Paid Amount ({currency}):", font=FONTS["body_bold"], bg=COLORS["card_bg"]).pack(anchor="w", pady=(6, 2))
        self.paid_var = tk.StringVar(value=f"{net:.2f}")
        ttk.Entry(padding, textvariable=self.paid_var, width=18).pack(anchor="w", pady=(0, 15))

        btn_bar = tk.Frame(padding, bg=COLORS["card_bg"])
        btn_bar.pack(fill="x", side="bottom")

        btn_cancel = ttk.Button(btn_bar, text="Cancel", style="Secondary.TButton", command=self.destroy)
        btn_cancel.pack(side="right", padx=4)

        btn_save = ttk.Button(btn_bar, text="Save Payment", style="Success.TButton", command=self._on_save)
        btn_save.pack(side="right", padx=4)

    def _on_save(self) -> None:
        try:
            val = float(self.paid_var.get().strip())
            if val < 0:
                raise ValueError()
        except ValueError:
            messagebox.showwarning("Invalid Amount", "Please enter a valid positive payment amount.", parent=self)
            return

        DBManager.update_invoice_payment(self.invoice["id"], val)
        self.updated = True
        self.destroy()


class HistoryView(ttk.Frame):
    """Invoices, Patients & Reports Records View."""

    def __init__(self, parent: ttk.Frame, controller: Any = None):
        super().__init__(parent)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._build_header()
        self._build_filters_bar()
        self._build_table_view()
        self._build_action_footer()

        self.load_invoices()

    def _build_header(self) -> None:
        """Top banner."""
        hdr = ttk.Frame(self)
        hdr.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 6))

        tk.Label(hdr, text="Invoices & Reports History", font=FONTS["title"], fg=COLORS["primary"], bg=COLORS["app_bg"]).pack(side="left")

        btn_refresh = ttk.Button(hdr, text="↻ Refresh Records", style="Secondary.TButton", command=self.load_invoices)
        btn_refresh.pack(side="right")

    def _build_filters_bar(self) -> None:
        """Search and status filters."""
        bar = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1, padx=15, pady=8)
        bar.grid(row=1, column=0, sticky="ew", padx=20, pady=6)
        bar.columnconfigure(1, weight=1)

        # Search bar
        self.status_var = tk.StringVar(value="All")
        self.search_var = tk.StringVar()
        s_entry = ttk.Entry(bar, textvariable=self.search_var, width=32)
        s_entry.grid(row=0, column=1, sticky="w", padx=(0, 20))
        s_entry.insert(0, "Patient Name, Phone, or Invoice ID...")
        s_entry.bind("<FocusIn>", lambda e: s_entry.delete(0, "end") if "Patient Name" in self.search_var.get() else None)
        self.search_var.trace_add("write", lambda *args: self.load_invoices())

        # Status filter
        tk.Label(bar, text="Payment Status:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=0, column=2, sticky="e", padx=(0, 6))
        status_combo = ttk.Combobox(bar, textvariable=self.status_var, values=["All", "Paid", "Partial", "Pending"], state="readonly", width=12)
        status_combo.grid(row=0, column=3, sticky="e")
        status_combo.bind("<<ComboboxSelected>>", lambda e: self.load_invoices())

    def _build_table_view(self) -> None:
        """Invoices records treeview table."""
        container = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        container.grid(row=2, column=0, sticky="nsew", padx=20, pady=6)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)

        cols = ("id", "patient", "phone", "doctor", "tests_count", "net", "paid", "due", "status", "date")
        self.tree = ttk.Treeview(container, columns=cols, show="headings", selectmode="extended")

        self.tree.heading("id", text="Invoice #")
        self.tree.heading("patient", text="Patient Name")
        self.tree.heading("phone", text="Phone")
        self.tree.heading("doctor", text="Doctor")
        self.tree.heading("tests_count", text="Tests")
        self.tree.heading("net", text="Net Total")
        self.tree.heading("paid", text="Paid")
        self.tree.heading("due", text="Due")
        self.tree.heading("status", text="Status")
        self.tree.heading("date", text="Date Registered")

        self.tree.column("id", width=80, anchor="center")
        self.tree.column("patient", width=150, anchor="w")
        self.tree.column("phone", width=105, anchor="center")
        self.tree.column("doctor", width=130, anchor="w")
        self.tree.column("tests_count", width=65, anchor="center")
        self.tree.column("net", width=85, anchor="e")
        self.tree.column("paid", width=85, anchor="e")
        self.tree.column("due", width=85, anchor="e")
        self.tree.column("status", width=95, anchor="center")
        self.tree.column("date", width=130, anchor="center")

        scroll_y = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<Double-1>", lambda e: self._open_results())

    def _build_action_footer(self) -> None:
        """Action buttons toolbar."""
        footer = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1, padx=15, pady=10)
        footer.grid(row=3, column=0, sticky="ew", padx=20, pady=(6, 15))

        btn_results = ttk.Button(footer, text="📝 Enter / Edit Results", style="Primary.TButton", command=self._open_results)
        btn_results.pack(side="left", padx=4)

        btn_pay = ttk.Button(footer, text="💵 Receive / Update Payment", style="Secondary.TButton", command=self._update_payment)
        btn_pay.pack(side="left", padx=4)

        btn_rep = ttk.Button(footer, text="🖨️ Preview & Print Report", style="Success.TButton", command=self._print_report)
        btn_rep.pack(side="right", padx=4)

        btn_inv_a4 = ttk.Button(footer, text="Preview & Print Bill (A4)", style="Secondary.TButton", command=lambda: self._print_invoice("A4"))
        btn_inv_a4.pack(side="right", padx=4)

        btn_inv_th = ttk.Button(footer, text="Preview & Print Receipt (Thermal)", style="Secondary.TButton", command=lambda: self._print_invoice("Thermal"))
        btn_inv_th.pack(side="right", padx=4)

    def load_invoices(self) -> None:
        """Query SQLite for invoices matching filters."""
        search = self.search_var.get().strip()
        if "Patient Name" in search:
            search = ""
        status_filter = self.status_var.get()

        invoices = DBManager.get_all_invoices(status_filter=status_filter, search=search)
        settings = DBManager.get_settings()
        currency = settings.get("currency", "PKR")

        for r in self.tree.get_children():
            self.tree.delete(r)

        for inv in invoices:
            net = max(0.0, inv["total_amount"] - inv["discount"])
            paid = inv["paid_amount"]
            due = max(0.0, net - paid)
            t_count = len(inv.get("test_ids", []))
            date_str = inv.get("created_at", "")[:16]

            self.tree.insert("", "end", values=(
                f"INV-{inv['id']:05d}",
                inv.get("patient_name", "").upper(),
                inv.get("patient_phone", "-"),
                inv.get("doctor_name", "Self"),
                f"{t_count} tests",
                f"{currency} {net:.2f}",
                f"{currency} {paid:.2f}",
                f"{currency} {due:.2f}",
                inv.get("status", "Pending"),
                date_str
            ))

    def _get_selected_invoice_id(self) -> Optional[int]:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Selection Required", "Please select an invoice from the list first.")
            return None
        vals = self.tree.item(selected[0], "values")
        try:
            return int(vals[0].replace("INV-", ""))
        except Exception:
            return None

    def _open_results(self) -> None:
        inv_id = self._get_selected_invoice_id()
        if inv_id and self.controller:
            self.controller.open_results_for_invoice(inv_id)

    def _update_payment(self) -> None:
        inv_id = self._get_selected_invoice_id()
        if not inv_id:
            return
        inv = DBManager.get_invoice_by_id(inv_id)
        if not inv:
            return

        dlg = PaymentDialog(self, inv)
        self.wait_window(dlg)
        if dlg.updated:
            self.load_invoices()
            messagebox.showinfo("Payment Updated", f"Payment for INV-{inv_id:05d} updated successfully!")

    def _print_invoice(self, paper_size: str) -> None:
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Selection Required", "Please select an invoice (or up to 3 invoices with Ctrl+Click) from the list first.")
            return
        try:
            inv_ids = [int(self.tree.item(item, "values")[0].replace("INV-", "")) for item in selected]
        except Exception:
            return
        try:
            if len(inv_ids) > 1 and paper_size.lower() != "thermal":
                doc = generate_batch_invoices_html(inv_ids)
            else:
                doc = generate_invoice_html(inv_ids[0], paper_size="Thermal" if paper_size.lower() == "thermal" else "A4")
            open_document(doc)
        except Exception as e:
            messagebox.showerror("Printing Error", f"Could not print invoice: {e}")

    def _print_report(self) -> None:
        inv_id = self._get_selected_invoice_id()
        if not inv_id:
            return
        try:
            doc = generate_report_html(inv_id)
            open_document(doc)
        except Exception as e:
            messagebox.showerror("Printing Error", f"Could not print diagnostic report: {e}")
