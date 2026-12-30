"""
Dashboard View for Medical Laboratory Management System.
Displays laboratory metrics, quick actions, and recent activity.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from db_manager import DBManager
from ui.theme import COLORS, FONTS
from pdf_generator import generate_invoice_html, generate_report_html, open_document
from typing import Any, Optional

class DashboardView(ttk.Frame):
    """Dashboard presenting statistics, quick shortcuts, and recent invoices."""

    def __init__(self, parent: ttk.Frame, controller: Any = None):
        super().__init__(parent)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self._build_header()
        self._build_stats_cards()
        self._build_recent_invoices_table()

    def _build_header(self) -> None:
        """Build top welcome banner."""
        header_frame = ttk.Frame(self)
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 10))
        header_frame.columnconfigure(0, weight=1)

        title_lbl = ttk.Label(
            header_frame,
            text="Laboratory Overview & Clinical Dashboard",
            font=FONTS["title"],
            foreground=COLORS["primary"]
        )
        title_lbl.grid(row=0, column=0, sticky="w")

        date_str = datetime.now().strftime("%A, %d %B %Y")
        subtitle_lbl = ttk.Label(
            header_frame,
            text=f"System Date: {date_str} | Offline Local Mode Active",
            font=FONTS["small"],
            foreground=COLORS["text_muted"]
        )
        subtitle_lbl.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # Quick refresh button
        refresh_btn = ttk.Button(
            header_frame,
            text="↻ Refresh Data",
            style="Secondary.TButton",
            command=self.refresh_data
        )
        refresh_btn.grid(row=0, column=1, rowspan=2, sticky="e")

    def _build_stats_cards(self) -> None:
        """Build responsive metric summary cards."""
        self.cards_frame = ttk.Frame(self)
        self.cards_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=10)

        for i in range(4):
            self.cards_frame.columnconfigure(i, weight=1, uniform="stat_cards")

        # Placeholders for dynamic labels
        self.stat_widgets = {}

        cards_spec = [
            ("patients", "TOTAL PATIENTS", "0", "#0284C7", "#E0F2FE"),
            ("invoices", "INVOICES ISSUED", "0", "#0D9488", "#CCFBF1"),
            ("revenue", "COLLECTED REVENUE", "PKR 0.00", "#10B981", "#D1FAE5"),
            ("due", "OUTSTANDING DUE", "PKR 0.00", "#DC2626", "#FEE2E2")
        ]

        for idx, (key, title, default_val, text_color, bg_color) in enumerate(cards_spec):
            card = tk.Frame(self.cards_frame, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
            card.grid(row=0, column=idx, sticky="nsew", padx=6, pady=4)
            card.columnconfigure(0, weight=1)

            # Top accent line
            accent = tk.Frame(card, bg=text_color, height=4)
            accent.pack(fill="x")

            inner = tk.Frame(card, bg=COLORS["card_bg"], padx=18, pady=16)
            inner.pack(fill="both", expand=True)

            title_lbl = tk.Label(inner, text=title, font=FONTS["stat_label"], fg=COLORS["text_muted"], bg=COLORS["card_bg"])
            title_lbl.pack(anchor="w")

            val_lbl = tk.Label(inner, text=default_val, font=FONTS["stat_value"], fg=text_color, bg=COLORS["card_bg"])
            val_lbl.pack(anchor="w", pady=(8, 4))

            sub_lbl = tk.Label(inner, text="Realtime SQLite Database", font=FONTS["badge"], fg=COLORS["text_muted"], bg=COLORS["card_bg"])
            sub_lbl.pack(anchor="w")

            self.stat_widgets[key] = (val_lbl, sub_lbl)

    def _build_recent_invoices_table(self) -> None:
        """Build recent invoices table with direct action buttons."""
        main_container = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        main_container.grid(row=2, column=0, sticky="nsew", padx=20, pady=(5, 15))
        main_container.columnconfigure(0, weight=1)
        main_container.rowconfigure(1, weight=1)

        # Action header inside card
        header_bar = tk.Frame(main_container, bg=COLORS["card_bg"], padx=15, pady=12)
        header_bar.grid(row=0, column=0, sticky="ew")
        header_bar.columnconfigure(0, weight=1)

        lbl = tk.Label(header_bar, text="Recent Patient Registrations & Pending Invoices", font=FONTS["section"], fg=COLORS["primary"], bg=COLORS["card_bg"])
        lbl.grid(row=0, column=0, sticky="w")

        # Shortcuts bar
        shortcuts = tk.Frame(header_bar, bg=COLORS["card_bg"])
        shortcuts.grid(row=0, column=1, sticky="e")

        btn_new_bill = ttk.Button(shortcuts, text="+ New Patient Bill", style="Primary.TButton", command=lambda: self.controller.show_view("BillingView"))
        btn_new_bill.pack(side="left", padx=4)

        btn_results = ttk.Button(shortcuts, text="Enter Test Results", style="Success.TButton", command=lambda: self.controller.show_view("ResultsEntryView"))
        btn_results.pack(side="left", padx=4)

        # Table & Scrollbar container
        table_container = ttk.Frame(main_container)
        table_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        table_container.columnconfigure(0, weight=1)
        table_container.rowconfigure(0, weight=1)

        columns = ("inv_id", "patient", "phone", "doctor", "tests_count", "net_amount", "paid", "status", "created_at")
        self.tree = ttk.Treeview(table_container, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("inv_id", text="Invoice #")
        self.tree.heading("patient", text="Patient Name")
        self.tree.heading("phone", text="Phone")
        self.tree.heading("doctor", text="Referred Doctor")
        self.tree.heading("tests_count", text="Tests")
        self.tree.heading("net_amount", text="Total Net")
        self.tree.heading("paid", text="Paid")
        self.tree.heading("status", text="Payment Status")
        self.tree.heading("created_at", text="Registered Time")

        self.tree.column("inv_id", width=95, anchor="center")
        self.tree.column("patient", width=190, anchor="w")
        self.tree.column("phone", width=125, anchor="center")
        self.tree.column("doctor", width=155, anchor="w")
        self.tree.column("tests_count", width=75, anchor="center")
        self.tree.column("net_amount", width=110, anchor="e")
        self.tree.column("paid", width=105, anchor="e")
        self.tree.column("status", width=120, anchor="center")
        self.tree.column("created_at", width=145, anchor="center")

        scroll_y = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")

        # Double click to enter results
        self.tree.bind("<Double-1>", self._on_row_double_click)

        # Action button toolbar at bottom of table
        action_bar = tk.Frame(main_container, bg=COLORS["card_bg"], padx=15, pady=8)
        action_bar.grid(row=2, column=0, sticky="ew")

        tip_lbl = tk.Label(
            action_bar,
            text="Tip: Double-click any row to enter test parameters. Select row to Print Invoice or Medical Report.",
            font=FONTS["small"],
            fg=COLORS["text_muted"],
            bg=COLORS["card_bg"]
        )
        tip_lbl.pack(side="left")

        btn_print_inv = ttk.Button(action_bar, text="🖨️ Preview & Print Bill", style="Secondary.TButton", command=self._print_selected_invoice)
        btn_print_inv.pack(side="right", padx=4)

        btn_print_rep = ttk.Button(action_bar, text="🖨️ Preview & Print Report", style="Primary.TButton", command=self._print_selected_report)
        btn_print_rep.pack(side="right", padx=4)

    def _get_selected_invoice_id(self) -> Optional[int]:
        """Return the invoice id from the selected row, or None."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Selection Required", "Please select an invoice from the table first.")
            return None
        values = self.tree.item(selected[0], "values")
        try:
            inv_str = values[0] # e.g. "INV-00001"
            return int(inv_str.replace("INV-", ""))
        except Exception:
            return None

    def _on_row_double_click(self, event) -> None:
        """Handle row double-click to navigate straight to Results Entry."""
        inv_id = self._get_selected_invoice_id()
        if inv_id and self.controller:
            self.controller.open_results_for_invoice(inv_id)

    def _print_selected_invoice(self) -> None:
        """Generate and open selected invoice HTML preview."""
        inv_id = self._get_selected_invoice_id()
        if not inv_id:
            return
        try:
            doc_path = generate_invoice_html(inv_id, paper_size="A4")
            open_document(doc_path)
        except Exception as e:
            messagebox.showerror("Error Printing Invoice", f"Could not generate invoice: {e}")

    def _print_selected_report(self) -> None:
        """Generate and open selected diagnostic report HTML preview."""
        inv_id = self._get_selected_invoice_id()
        if not inv_id:
            return
        try:
            doc_path = generate_report_html(inv_id)
            open_document(doc_path)
        except Exception as e:
            messagebox.showerror("Error Printing Report", f"Could not generate report: {e}")

    def refresh_data(self) -> None:
        """Reload all metrics and invoice rows from SQLite."""
        stats = DBManager.get_dashboard_stats()
        settings = DBManager.get_settings()
        currency = settings.get("currency", "PKR")

        # Update metric cards
        self.stat_widgets["patients"][0].config(text=str(stats["total_patients"]))
        self.stat_widgets["invoices"][0].config(text=f"{stats['total_invoices']} ({stats['today_invoices']} Today)")
        self.stat_widgets["revenue"][0].config(text=f"{currency} {stats['total_collected']:.2f}")
        self.stat_widgets["due"][0].config(text=f"{currency} {stats['total_due']:.2f}")

        # Update Invoices Table
        for row in self.tree.get_children():
            self.tree.delete(row)

        invoices = DBManager.get_all_invoices()
        for inv in invoices:
            net = max(0.0, inv["total_amount"] - inv["discount"])
            paid = inv["paid_amount"]
            test_count = len(inv.get("test_ids", []))
            created_str = inv["created_at"][:16] if inv.get("created_at") else ""

            self.tree.insert("", "end", values=(
                f"INV-{inv['id']:05d}",
                inv.get("patient_name", "").upper(),
                inv.get("patient_phone", "-"),
                inv.get("doctor_name", "Self"),
                f"{test_count} Test(s)",
                f"{currency} {net:.2f}",
                f"{currency} {paid:.2f}",
                inv.get("status", "Pending"),
                created_str
            ))
