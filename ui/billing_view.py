"""
Billing and Invoice Generation Module for Medical Laboratory Management System.
Handles patient registration/lookup, multi-test selection, automatic pricing, discount adjustment,
and thermal/A4 invoice printing.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any, List, Optional
from db_manager import DBManager
from ui.theme import COLORS, FONTS
from pdf_generator import generate_invoice_html, open_document


class BillingView(ttk.Frame):
    """Patient registration, test selection, and billing checkout."""

    def __init__(self, parent: ttk.Frame, controller: Any = None):
        super().__init__(parent)
        self.controller = controller

        self.selected_patient_id: Optional[int] = None
        self.selected_tests: List[Dict[str, Any]] = []
        self.current_invoice_id: Optional[int] = None

        self.columnconfigure(0, weight=3) # Patient Info
        self.columnconfigure(1, weight=4) # Catalog Selection
        self.columnconfigure(2, weight=4) # Bill Summary
        self.rowconfigure(0, weight=1)

        self._build_patient_pane()
        self._build_catalog_pane()
        self._build_invoice_pane()

        self.load_tests_catalog()

    def _build_patient_pane(self) -> None:
        """Left panel: Patient registration and lookup."""
        pane = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        pane.grid(row=0, column=0, sticky="nsew", padx=(15, 6), pady=15)
        pane.columnconfigure(1, weight=1)

        # Header
        hdr = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=10)
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew")
        hdr.columnconfigure(0, weight=1)

        tk.Label(hdr, text="1. Patient Information", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"]).grid(row=0, column=0, sticky="w")
        btn_clear = ttk.Button(hdr, text="New / Clear", style="Secondary.TButton", command=self.clear_patient_form)
        btn_clear.grid(row=0, column=1, sticky="e")

        # Patient Lookup
        lookup_frame = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=4)
        lookup_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
        lookup_frame.columnconfigure(0, weight=1)

        tk.Label(lookup_frame, text="Quick Search Existing Patient:", font=FONTS["small_bold"], fg=COLORS["text_muted"], bg=COLORS["card_bg"]).pack(anchor="w")
        self.lookup_var = tk.StringVar()
        lookup_entry = ttk.Entry(lookup_frame, textvariable=self.lookup_var)
        lookup_entry.pack(fill="x", pady=2)
        lookup_entry.bind("<KeyRelease>", self._on_patient_search)

        # Search suggestion dropdown/listbox
        self.patient_listbox = tk.Listbox(lookup_frame, height=3, font=FONTS["small"], selectmode="browse")
        self.patient_listbox.pack(fill="x", pady=(0, 6))
        self.patient_listbox.bind("<<ListboxSelect>>", self._on_select_existing_patient)
        self.patient_listbox.pack_forget() # Initially hidden

        # Form fields
        form = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=6)
        form.grid(row=2, column=0, columnspan=2, sticky="ew")
        form.columnconfigure(1, weight=1)

        # Patient Name
        tk.Label(form, text="Full Name *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=0, column=0, sticky="w", pady=5)
        self.name_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.name_var).grid(row=0, column=1, sticky="ew", pady=5)

        # Age
        tk.Label(form, text="Age (Years) *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=1, column=0, sticky="w", pady=5)
        self.age_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.age_var).grid(row=1, column=1, sticky="ew", pady=5)

        # Gender
        tk.Label(form, text="Gender *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=2, column=0, sticky="w", pady=5)
        self.gender_var = tk.StringVar(value="Male")
        gender_combo = ttk.Combobox(form, textvariable=self.gender_var, values=["Male", "Female", "Other"], state="readonly")
        gender_combo.grid(row=2, column=1, sticky="ew", pady=5)

        # Phone
        tk.Label(form, text="Contact Phone *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=3, column=0, sticky="w", pady=5)
        self.phone_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.phone_var).grid(row=3, column=1, sticky="ew", pady=5)

        # Referring Doctor
        tk.Label(form, text="Referred Doctor:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=4, column=0, sticky="w", pady=5)
        self.doc_var = tk.StringVar(value="Self / Walk-in")
        ttk.Entry(form, textvariable=self.doc_var).grid(row=4, column=1, sticky="ew", pady=5)

        self.patient_status_lbl = tk.Label(pane, text="Registering New Patient", font=FONTS["badge"], fg=COLORS["info"], bg=COLORS["card_bg"])
        self.patient_status_lbl.grid(row=3, column=0, columnspan=2, sticky="w", padx=12, pady=6)

    def _build_catalog_pane(self) -> None:
        """Middle panel: Test catalog search and selection."""
        pane = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        pane.grid(row=0, column=1, sticky="nsew", padx=6, pady=15)
        pane.columnconfigure(0, weight=1)
        pane.rowconfigure(2, weight=1)

        # Header
        hdr = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=10)
        hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(hdr, text="2. Select Diagnostic Tests", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"]).pack(anchor="w")

        # Filters
        filter_frame = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=4)
        filter_frame.grid(row=1, column=0, sticky="ew")
        filter_frame.columnconfigure(0, weight=1)
        filter_frame.columnconfigure(1, weight=1)

        self.test_search_var = tk.StringVar()
        t_entry = ttk.Entry(filter_frame, textvariable=self.test_search_var)
        t_entry.pack(fill="x", padx=4)
        t_entry.insert(0, "Filter tests...")
        t_entry.bind("<FocusIn>", lambda e: t_entry.delete(0, "end") if self.test_search_var.get() == "Filter tests..." else None)
        self.test_search_var.trace_add("write", lambda *args: self.load_tests_catalog())

        # Catalog Table
        tree_container = ttk.Frame(pane)
        tree_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=6)
        tree_container.columnconfigure(0, weight=1)
        tree_container.rowconfigure(0, weight=1)

        cols = ("id", "name", "price")
        self.catalog_tree = ttk.Treeview(tree_container, columns=cols, show="headings", selectmode="browse")

        self.catalog_tree.heading("id", text="#")
        self.catalog_tree.heading("name", text="Test Name")
        self.catalog_tree.heading("price", text="Price")

        self.catalog_tree.column("id", width=35, anchor="center")
        self.catalog_tree.column("name", width=230, anchor="w")
        self.catalog_tree.column("price", width=75, anchor="e")

        c_scroll = ttk.Scrollbar(tree_container, orient="vertical", command=self.catalog_tree.yview)
        self.catalog_tree.configure(yscrollcommand=c_scroll.set)

        self.catalog_tree.grid(row=0, column=0, sticky="nsew")
        c_scroll.grid(row=0, column=1, sticky="ns")

        self.catalog_tree.bind("<Double-1>", lambda e: self._add_selected_test_to_bill())

        # Add button
        btn_bar = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=10)
        btn_bar.grid(row=3, column=0, sticky="ew")

        tip = tk.Label(btn_bar, text="Double-click test to add", font=FONTS["small"], fg=COLORS["text_muted"], bg=COLORS["card_bg"])
        tip.pack(side="left")

        btn_add = ttk.Button(btn_bar, text="Add To Bill ➔", style="Primary.TButton", command=self._add_selected_test_to_bill)
        btn_add.pack(side="right")

    def _build_invoice_pane(self) -> None:
        """Right panel: Selected tests, discount, total, checkout buttons."""
        pane = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        pane.grid(row=0, column=2, sticky="nsew", padx=(6, 15), pady=15)
        pane.columnconfigure(0, weight=1)
        pane.rowconfigure(1, weight=1)

        # Header
        hdr = tk.Frame(pane, bg=COLORS["card_bg"], padx=12, pady=10)
        hdr.grid(row=0, column=0, sticky="ew")
        self.inv_title_lbl = tk.Label(hdr, text="3. Invoice & Checkout", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"])
        self.inv_title_lbl.pack(anchor="w")

        # Selected tests table
        tree_container = ttk.Frame(pane)
        tree_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=4)
        tree_container.columnconfigure(0, weight=1)
        tree_container.rowconfigure(0, weight=1)

        cols = ("idx", "name", "price")
        self.bill_tree = ttk.Treeview(tree_container, columns=cols, show="headings", selectmode="browse")

        self.bill_tree.heading("idx", text="#")
        self.bill_tree.heading("name", text="Test Description")
        self.bill_tree.heading("price", text="Price")

        self.bill_tree.column("idx", width=30, anchor="center")
        self.bill_tree.column("name", width=190, anchor="w")
        self.bill_tree.column("price", width=70, anchor="e")

        b_scroll = ttk.Scrollbar(tree_container, orient="vertical", command=self.bill_tree.yview)
        self.bill_tree.configure(yscrollcommand=b_scroll.set)

        self.bill_tree.grid(row=0, column=0, sticky="nsew")
        b_scroll.grid(row=0, column=1, sticky="ns")

        # Remove item button
        rm_bar = tk.Frame(pane, bg=COLORS["card_bg"], padx=10, pady=2)
        rm_bar.grid(row=2, column=0, sticky="ew")
        btn_rm = ttk.Button(rm_bar, text="Remove Selected Test", style="Danger.TButton", command=self._remove_test_from_bill)
        btn_rm.pack(side="right")

        # Checkout Calculations Panel
        calc_frame = tk.Frame(pane, bg=COLORS["app_bg"], padx=12, pady=8, highlightbackground=COLORS["card_border"], highlightthickness=1)
        calc_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=6)
        calc_frame.columnconfigure(1, weight=1)

        # Gross Total
        tk.Label(calc_frame, text="Gross Subtotal:", font=FONTS["body_bold"], bg=COLORS["app_bg"]).grid(row=0, column=0, sticky="w", pady=3)
        self.gross_lbl = tk.Label(calc_frame, text="PKR 0.00", font=FONTS["body_bold"], fg=COLORS["primary"], bg=COLORS["app_bg"])
        self.gross_lbl.grid(row=0, column=1, sticky="e", pady=3)

        # Discount
        tk.Label(calc_frame, text="Discount:", font=FONTS["body_bold"], bg=COLORS["app_bg"]).grid(row=1, column=0, sticky="w", pady=4)
        self.discount_var = tk.StringVar(value="0.00")
        self.discount_var.trace_add("write", lambda *args: self._update_totals())
        discount_entry = ttk.Entry(calc_frame, textvariable=self.discount_var, width=12, justify="right")
        discount_entry.grid(row=1, column=1, sticky="e", pady=4)

        # Net Payable
        tk.Label(calc_frame, text="Net Payable:", font=FONTS["subtitle"], bg=COLORS["app_bg"]).grid(row=2, column=0, sticky="w", pady=4)
        self.net_lbl = tk.Label(calc_frame, text="PKR 0.00", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["app_bg"])
        self.net_lbl.grid(row=2, column=1, sticky="e", pady=4)

        # Amount Paid
        tk.Label(calc_frame, text="Paid Amount:", font=FONTS["body_bold"], bg=COLORS["app_bg"]).grid(row=3, column=0, sticky="w", pady=4)
        self.paid_var = tk.StringVar(value="0.00")
        self.paid_var.trace_add("write", lambda *args: self._update_totals())
        paid_entry = ttk.Entry(calc_frame, textvariable=self.paid_var, width=12, justify="right")
        paid_entry.grid(row=3, column=1, sticky="e", pady=4)

        # Balance Due
        tk.Label(calc_frame, text="Balance Due:", font=FONTS["subtitle"], bg=COLORS["app_bg"]).grid(row=4, column=0, sticky="w", pady=4)
        self.due_lbl = tk.Label(calc_frame, text="PKR 0.00", font=FONTS["subtitle"], fg=COLORS["success"], bg=COLORS["app_bg"])
        self.due_lbl.grid(row=4, column=1, sticky="e", pady=4)

        # Action Buttons
        actions_frame = tk.Frame(pane, bg=COLORS["card_bg"], padx=10, pady=8)
        actions_frame.grid(row=4, column=0, sticky="ew")

        btn_save = ttk.Button(actions_frame, text="💾 Save Invoice", style="Primary.TButton", command=self._save_invoice)
        btn_save.pack(fill="x", pady=2)

        btn_print_a4 = ttk.Button(actions_frame, text="🖨️ Preview & Print Bill (A4)", style="Secondary.TButton", command=lambda: self._print_invoice("A4"))
        btn_print_a4.pack(fill="x", pady=2)

        btn_print_thermal = ttk.Button(actions_frame, text="🧾 Preview & Print Receipt (Thermal)", style="Secondary.TButton", command=lambda: self._print_invoice("Thermal"))
        btn_print_thermal.pack(fill="x", pady=2)

        self.btn_results = ttk.Button(actions_frame, text="➔ Enter Test Results Now", style="Success.TButton", command=self._enter_results_now)
        self.btn_results.pack(fill="x", pady=(4, 0))

    def load_tests_catalog(self) -> None:
        """Fetch catalog from SQLite into table."""
        search = self.test_search_var.get().strip()
        if search == "Filter tests...":
            search = ""

        tests = DBManager.get_all_tests(search=search)

        for r in self.catalog_tree.get_children():
            self.catalog_tree.delete(r)

        curr = DBManager.get_settings().get("currency", "PKR")
        for t in tests:
            self.catalog_tree.insert("", "end", values=(
                t["id"],
                t["name"],
                f"{curr} {t['price']:.2f}"
            ))

    def _on_patient_search(self, event) -> None:
        """Dynamic patient search autocomplete."""
        query = self.lookup_var.get().strip()
        if not query:
            self.patient_listbox.pack_forget()
            return

        results = DBManager.search_patients(query)
        self.patient_listbox.delete(0, "end")
        self.matched_patients = results

        if results:
            self.patient_listbox.pack(fill="x", pady=(0, 6))
            for p in results:
                self.patient_listbox.insert("end", f"#{p['id']} - {p['name']} ({p['phone']})")
        else:
            self.patient_listbox.pack_forget()

    def _on_select_existing_patient(self, event) -> None:
        """Load selected patient from search suggestions into form."""
        selected = self.patient_listbox.curselection()
        if not selected or not hasattr(self, "matched_patients"):
            return
        p = self.matched_patients[selected[0]]

        self.selected_patient_id = p["id"]
        self.name_var.set(p["name"])
        self.age_var.set(str(p["age"]))
        self.gender_var.set(p["gender"])
        self.phone_var.set(p["phone"])
        self.doc_var.set(p.get("doctor_name", "Self / Walk-in"))

        self.patient_status_lbl.config(
            text=f"Existing Patient Selected: ID #{p['id']}",
            fg=COLORS["success"]
        )
        self.patient_listbox.pack_forget()

    def clear_patient_form(self) -> None:
        """Reset patient fields."""
        self.selected_patient_id = None
        self.name_var.set("")
        self.age_var.set("")
        self.gender_var.set("Male")
        self.phone_var.set("")
        self.doc_var.set("Self / Walk-in")
        self.lookup_var.set("")
        self.patient_status_lbl.config(text="Registering New Patient", fg=COLORS["info"])
        self.patient_listbox.pack_forget()

    def _add_selected_test_to_bill(self) -> None:
        """Add selected catalog test to current bill."""
        selected = self.catalog_tree.selection()
        if not selected:
            messagebox.showinfo("Select Test", "Please select a test from the catalog.")
            return

        vals = self.catalog_tree.item(selected[0], "values")
        test_id = int(vals[0])

        # Check if already added
        if any(t["id"] == test_id for t in self.selected_tests):
            messagebox.showinfo("Already Added", "This test is already included in the bill.")
            return

        test_data = DBManager.get_test_by_id(test_id)
        if test_data:
            self.selected_tests.append(test_data)
            self._refresh_bill_tree()

    def _remove_test_from_bill(self) -> None:
        """Remove test from invoice."""
        selected = self.bill_tree.selection()
        if not selected:
            messagebox.showinfo("Select Item", "Please select a test from the bill to remove.")
            return
        idx = int(selected[0])
        del self.selected_tests[idx]
        self._refresh_bill_tree()

    def _refresh_bill_tree(self) -> None:
        """Re-render current bill treeview and recalculate financial totals."""
        for r in self.bill_tree.get_children():
            self.bill_tree.delete(r)

        curr = DBManager.get_settings().get("currency", "PKR")
        for idx, t in enumerate(self.selected_tests):
            self.bill_tree.insert("", "end", iid=str(idx), values=(
                idx + 1,
                t["name"],
                f"{curr} {t['price']:.2f}"
            ))

        # Auto-set paid amount to net total if it was equal to previous net
        self._update_totals(auto_fill_paid=True)

    def _update_totals(self, auto_fill_paid: bool = False) -> None:
        """Recalculate gross, discount, net, and balance due."""
        settings = DBManager.get_settings()
        currency = settings.get("currency", "PKR")

        gross = sum(float(t.get("price", 0.0)) for t in self.selected_tests)
        self.gross_lbl.config(text=f"{currency} {gross:.2f}")

        try:
            discount = float(self.discount_var.get().strip() or 0.0)
        except ValueError:
            discount = 0.0

        net = max(0.0, gross - discount)
        self.net_lbl.config(text=f"{currency} {net:.2f}")

        if auto_fill_paid:
            self.paid_var.set(f"{net:.2f}")

        try:
            paid = float(self.paid_var.get().strip() or 0.0)
        except ValueError:
            paid = 0.0

        due = max(0.0, net - paid)
        self.due_lbl.config(
            text=f"{currency} {due:.2f}",
            fg=COLORS["danger"] if due > 0 else COLORS["success"]
        )

    def _save_invoice(self) -> Optional[int]:
        """Validate, register/update patient, and save invoice in SQLite."""
        name = self.name_var.get().strip()
        age_str = self.age_var.get().strip()
        gender = self.gender_var.get().strip()
        phone = self.phone_var.get().strip()
        doctor = self.doc_var.get().strip() or "Self / Walk-in"

        if not name:
            messagebox.showwarning("Validation Error", "Patient Full Name is required.")
            return None
        try:
            age = int(age_str)
            if age < 0 or age > 130:
                raise ValueError()
        except ValueError:
            messagebox.showwarning("Validation Error", "Please enter a valid age.")
            return None
        if not phone:
            messagebox.showwarning("Validation Error", "Patient Contact Phone is required.")
            return None

        if not self.selected_tests:
            messagebox.showwarning("Validation Error", "Please select at least one test for the invoice.")
            return None

        # Patient handling
        if not self.selected_patient_id:
            patient_id = DBManager.add_patient(name, age, gender, phone, doctor)
            self.selected_patient_id = patient_id
        else:
            patient_id = self.selected_patient_id
            DBManager.update_patient(patient_id, name, age, gender, phone, doctor)

        # Financials
        test_ids = [t["id"] for t in self.selected_tests]
        total_amount = sum(float(t.get("price", 0.0)) for t in self.selected_tests)

        try:
            discount = float(self.discount_var.get().strip() or 0.0)
        except ValueError:
            discount = 0.0

        try:
            paid_amount = float(self.paid_var.get().strip() or 0.0)
        except ValueError:
            paid_amount = 0.0

        try:
            inv_id = DBManager.create_invoice(patient_id, test_ids, total_amount, discount, paid_amount)
            self.current_invoice_id = inv_id
            self.inv_title_lbl.config(text=f"Invoice Saved: #INV-{inv_id:05d}")
            messagebox.showinfo("Invoice Saved", f"Invoice #INV-{inv_id:05d} generated successfully!")
            return inv_id
        except Exception as e:
            messagebox.showerror("Error Saving Invoice", f"Could not generate invoice: {e}")
            return None

    def _print_invoice(self, paper_size: str) -> None:
        """Save invoice if not yet saved, then generate and open printable format."""
        inv_id = self.current_invoice_id
        if not inv_id:
            inv_id = self._save_invoice()
            if not inv_id:
                return

        try:
            doc_path = generate_invoice_html(inv_id, paper_size="Thermal" if paper_size.lower() == "thermal" else "A4")
            open_document(doc_path)
        except Exception as e:
            messagebox.showerror("Printing Error", f"Could not print invoice: {e}")

    def _enter_results_now(self) -> None:
        """Save invoice if needed, then switch straight to Results Entry."""
        inv_id = self.current_invoice_id
        if not inv_id:
            inv_id = self._save_invoice()
            if not inv_id:
                return

        if self.controller:
            self.controller.open_results_for_invoice(inv_id)
