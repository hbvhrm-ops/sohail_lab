"""
Test Results Entry and Medical Report Printing Module.
Provides interactive parameter entry grids with real-time automatic abnormal (HIGH/LOW) flagging
and one-click diagnostic report generation.
"""

import json
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any, List, Optional
from db_manager import DBManager
from ui.theme import COLORS, FONTS
from pdf_generator import generate_report_html, open_document


class ResultsEntryView(ttk.Frame):
    """Parameter results data entry with real-time range evaluation and PDF reporting."""

    def __init__(self, parent: ttk.Frame, controller: Any = None):
        super().__init__(parent)
        self.controller = controller

        self.current_invoice: Optional[Dict[str, Any]] = None
        self.current_test: Optional[Dict[str, Any]] = None
        self.param_widgets: List[Dict[str, Any]] = []

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_top_invoice_bar()
        self._build_main_entry_area()
        self._build_bottom_actions()

    def _build_top_invoice_bar(self) -> None:
        """Top selector and patient overview header."""
        bar = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1, padx=15, pady=10)
        bar.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 8))
        bar.columnconfigure(1, weight=1)

        # Left: Search invoice
        search_frame = tk.Frame(bar, bg=COLORS["card_bg"])
        search_frame.grid(row=0, column=0, sticky="w")

        tk.Label(search_frame, text="Select Invoice #:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).pack(side="left", padx=(0, 6))

        self.invoice_combo_var = tk.StringVar()
        self.invoice_combo = ttk.Combobox(search_frame, textvariable=self.invoice_combo_var, width=32, state="readonly")
        self.invoice_combo.pack(side="left", padx=(0, 6))
        self.invoice_combo.bind("<<ComboboxSelected>>", self._on_invoice_selected)

        btn_refresh = ttk.Button(search_frame, text="↻", style="Secondary.TButton", width=3, command=self.load_invoice_list)
        btn_refresh.pack(side="left")

        # Right: Patient Details Banner
        self.patient_info_frame = tk.Frame(bar, bg=COLORS["card_bg"])
        self.patient_info_frame.grid(row=0, column=1, sticky="e")

        self.patient_summary_lbl = tk.Label(
            self.patient_info_frame,
            text="No invoice selected. Choose an invoice above to enter laboratory results.",
            font=FONTS["body_bold"],
            fg=COLORS["text_muted"],
            bg=COLORS["card_bg"]
        )
        self.patient_summary_lbl.pack(side="right")

    def _build_main_entry_area(self) -> None:
        """Split view: Left has tests under this invoice, Right has parameter entry table."""
        split_frame = ttk.Frame(self)
        split_frame.grid(row=1, column=0, sticky="nsew", padx=15, pady=4)
        split_frame.columnconfigure(0, weight=3) # Test selector
        split_frame.columnconfigure(1, weight=7) # Parameter grid
        split_frame.rowconfigure(0, weight=1)

        # 1. Left: Tests under this invoice
        left_box = tk.Frame(split_frame, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        left_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left_box.columnconfigure(0, weight=1)
        left_box.rowconfigure(1, weight=1)

        l_hdr = tk.Frame(left_box, bg=COLORS["card_bg"], padx=12, pady=10)
        l_hdr.grid(row=0, column=0, sticky="ew")
        tk.Label(l_hdr, text="Tests in Selected Invoice", font=FONTS["section"], fg=COLORS["primary"], bg=COLORS["card_bg"]).pack(anchor="w")

        # Tests listbox/tree
        self.tests_tree = ttk.Treeview(left_box, columns=("test_name", "status"), show="headings", selectmode="browse")
        self.tests_tree.heading("test_name", text="Test Name")
        self.tests_tree.heading("status", text="Result Status")
        self.tests_tree.column("test_name", width=150, anchor="w")
        self.tests_tree.column("status", width=90, anchor="center")

        t_scroll = ttk.Scrollbar(left_box, orient="vertical", command=self.tests_tree.yview)
        self.tests_tree.configure(yscrollcommand=t_scroll.set)

        self.tests_tree.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        t_scroll.grid(row=1, column=1, sticky="ns")

        self.tests_tree.bind("<<TreeviewSelect>>", self._on_test_selected)

        # 2. Right: Parameter entry grid with scrollable canvas
        right_box = tk.Frame(split_frame, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        right_box.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right_box.columnconfigure(0, weight=1)
        right_box.rowconfigure(1, weight=1)

        r_hdr = tk.Frame(right_box, bg=COLORS["card_bg"], padx=14, pady=10)
        r_hdr.grid(row=0, column=0, sticky="ew")
        self.test_heading_lbl = tk.Label(r_hdr, text="Select a test from the left list to enter values", font=FONTS["section"], fg=COLORS["primary"], bg=COLORS["card_bg"])
        self.test_heading_lbl.pack(anchor="w")

        # Scrollable canvas for parameters
        self.canvas_container = tk.Frame(right_box, bg=COLORS["card_bg"])
        self.canvas_container.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.canvas_container.columnconfigure(0, weight=1)
        self.canvas_container.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(self.canvas_container, bg=COLORS["card_bg"], highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.canvas_container, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg=COLORS["card_bg"])

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")

    def _build_bottom_actions(self) -> None:
        """Bottom action toolbar."""
        bar = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1, padx=15, pady=10)
        bar.grid(row=2, column=0, sticky="ew", padx=15, pady=(6, 15))

        self.save_status_lbl = tk.Label(
            bar,
            text="Entered results are auto-saved when you switch tests or click Save & Preview.",
            font=FONTS["small"],
            fg=COLORS["text_muted"],
            bg=COLORS["card_bg"]
        )
        self.save_status_lbl.pack(side="left", padx=4)

        btn_save_preview = ttk.Button(
            bar,
            text="💾 Save Results & Preview / Print Report 🖨️",
            style="Success.TButton",
            command=self._save_and_preview_report
        )
        btn_save_preview.pack(side="right", padx=4)

    def load_invoice_list(self) -> None:
        """Populate the invoice dropdown with recent invoices."""
        invoices = DBManager.get_all_invoices()
        self.invoice_map = {}
        display_values = []

        for inv in invoices:
            completed, total = DBManager.get_invoice_result_status(inv["id"])
            status_tag = "✓ Completed" if (total > 0 and completed >= total) else f"{completed}/{total} Entered"
            txt = f"INV-{inv['id']:05d} : {inv.get('patient_name', '').upper()} ({status_tag})"
            self.invoice_map[txt] = inv["id"]
            display_values.append(txt)

        self.invoice_combo.config(values=display_values)

    def select_invoice_by_id(self, invoice_id: int) -> None:
        """Programmatically switch to a specific invoice."""
        self.load_invoice_list()
        for txt, i_id in self.invoice_map.items():
            if i_id == invoice_id:
                self.invoice_combo_var.set(txt)
                self._load_invoice_data(invoice_id)
                break

    def _on_invoice_selected(self, event) -> None:
        """Handle user selecting an invoice from dropdown."""
        txt = self.invoice_combo_var.get()
        inv_id = self.invoice_map.get(txt)
        if inv_id:
            self._load_invoice_data(inv_id)

    def _load_invoice_data(self, invoice_id: int) -> None:
        """Load invoice details and populate tests."""
        invoice = DBManager.get_invoice_by_id(invoice_id)
        if not invoice:
            return
        self.current_invoice = invoice

        # Update patient overview label
        self.patient_summary_lbl.config(
            text=f"Patient: {invoice.get('patient_name', '').upper()} | Age/Sex: {invoice.get('patient_age')}Y/{invoice.get('patient_gender')} | Doctor: {invoice.get('doctor_name', 'Self')}",
            fg=COLORS["primary"]
        )

        # Populate tests list
        for r in self.tests_tree.get_children():
            self.tests_tree.delete(r)

        results_by_test = DBManager.get_test_results_for_invoice(invoice_id)
        first_item = None

        for idx, t in enumerate(invoice.get("tests", [])):
            t_id = t["id"]
            if self.tests_tree.exists(str(t_id)):
                continue
            has_results = t_id in results_by_test and len(results_by_test[t_id]) > 0
            status_txt = "✓ Completed" if has_results else "Pending"

            item_id = self.tests_tree.insert("", "end", iid=str(t_id), values=(
                t["name"],
                status_txt
            ))
            if first_item is None:
                first_item = item_id

        # Auto select first test
        if first_item:
            self.tests_tree.selection_set(first_item)
            self._load_test_parameters(int(first_item))

    def _on_test_selected(self, event) -> None:
        """Handle user clicking a test in the left tree."""
        selected = self.tests_tree.selection()
        if not selected:
            return
        test_id = int(selected[0])
        if (
            self.current_invoice
            and self.current_test
            and self.current_test.get("id") != test_id
            and self._has_unsaved_changes()
        ):
            self._save_current_results(silent=True)
        self._load_test_parameters(test_id)

    def _load_test_parameters(self, test_id: int) -> None:
        """Render the dynamic parameters entry form for selected test."""
        if not self.current_invoice:
            return

        test_data = None
        for t in self.current_invoice.get("tests", []):
            if t["id"] == test_id:
                test_data = t
                break

        if not test_data:
            return

        self.current_test = test_data
        self.test_heading_lbl.config(text=f"Entering Parameters for: {test_data['name'].upper()} ({test_data.get('category', '')})")

        # Clear existing parameter widgets
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.param_widgets = []

        # Load previously saved results if available
        saved_results = DBManager.get_test_results_for_invoice(self.current_invoice["id"]).get(test_id, [])
        saved_lookup = {item["name"]: item for item in saved_results}

        # Header Row in grid
        # Header Row in grid (4 columns)
        self.scrollable_frame.columnconfigure(0, weight=4) # Param Name
        self.scrollable_frame.columnconfigure(1, weight=4) # Value input container
        self.scrollable_frame.columnconfigure(2, weight=2) # Unit
        self.scrollable_frame.columnconfigure(3, weight=3) # Ref range

        headers = ["INPUT NAME / PARAMETER", "REPORT INPUT CONTAINER (VALUE)", "UNIT", "REFERENCE RANGE"]
        for col_idx, h in enumerate(headers):
            h_lbl = tk.Label(
                self.scrollable_frame,
                text=h,
                font=FONTS["small_bold"],
                fg=COLORS["text_muted"],
                bg=COLORS["card_bg"],
                anchor="w" if col_idx == 0 else ("center" if col_idx == 2 else "w")
            )
            h_lbl.grid(row=0, column=col_idx, sticky="ew", padx=8, pady=(6, 10))

        # Build rows for each parameter
        parameters = test_data.get("parameters", [])
        grid_row = 1
        for p in parameters:
            p_name = p.get("name", "")
            unit = p.get("unit", "")
            ref_range = p.get("ref_range", "")
            p_type = p.get("type", "text")

            # --- Section Header Row ---
            if p.get("is_section") or p_type == "section":
                sec_frame = tk.Frame(self.scrollable_frame, bg=COLORS.get("primary_dark", "#1E3A5F"), pady=4)
                sec_frame.grid(row=grid_row, column=0, columnspan=4, sticky="ew", padx=4, pady=(10, 2))
                tk.Label(
                    sec_frame,
                    text=f"  {p_name.upper()}",
                    font=FONTS["body_bold"],
                    fg="#FFFFFF",
                    bg=COLORS.get("primary_dark", "#1E3A5F"),
                    anchor="w"
                ).pack(fill="x", padx=6)
                grid_row += 1
                continue

            # --- 2D Table Matrix Row ---
            if p.get("is_table") or p_type == "table":
                cols = p.get("columns", []) or []
                rows = p.get("rows", []) or []
                fixed_cols = p.get("fixed_columns") or []
                fixed_cells = p.get("fixed_cells") or {}
                col_normal_ranges = p.get("col_normal_ranges") or {}
                saved_item = saved_lookup.get(p_name, {})
                saved_table = saved_item.get("table_data")
                if not isinstance(saved_table, dict):
                    try:
                        saved_table = json.loads(saved_item.get("value", "{}")) if saved_item.get("value") else {}
                    except Exception:
                        saved_table = {}

                tbl_card = tk.Frame(self.scrollable_frame, bg="#F8FAFC", highlightbackground="#CBD5E1", highlightthickness=1, padx=8, pady=8)
                tbl_card.grid(row=grid_row, column=0, columnspan=4, sticky="ew", padx=6, pady=(8, 6))

                tk.Label(
                    tbl_card,
                    text=f"▦ {p_name.upper()}",
                    font=FONTS["body_bold"],
                    fg="#0F766E",
                    bg="#F8FAFC",
                    anchor="w"
                ).pack(fill="x", pady=(0, 6))

                grid_holder = tk.Frame(tbl_card, bg="#F8FAFC")
                grid_holder.pack(fill="x")
                grid_holder.columnconfigure(0, weight=2)
                for c_idx in range(len(cols)):
                    grid_holder.columnconfigure(c_idx + 1, weight=1)

                tk.Label(
                    grid_holder,
                    text=p_name.upper(),
                    font=FONTS["small_bold"],
                    fg="#FFFFFF",
                    bg="#0B192C",
                    padx=6,
                    pady=5,
                    anchor="w"
                ).grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

                for c_idx, c_name in enumerate(cols):
                    nr = str(col_normal_ranges.get(c_name, "")).strip() if isinstance(col_normal_ranges, dict) else ""
                    hdr_txt = f"{c_name} 🔒" if c_name in fixed_cols else c_name
                    if nr:
                        hdr_txt = f"{hdr_txt}\n{nr}"
                    tk.Label(
                        grid_holder,
                        text=hdr_txt,
                        font=FONTS["small_bold"],
                        fg="#FFFFFF",
                        bg="#0F2C59",
                        padx=6,
                        pady=5,
                        anchor="center",
                        justify="center"
                    ).grid(row=0, column=c_idx + 1, sticky="nsew", padx=1, pady=1)

                cell_vars: Dict[str, Dict[str, tk.StringVar]] = {}
                for r_idx, r_name in enumerate(rows):
                    tk.Label(
                        grid_holder,
                        text=r_name,
                        font=FONTS["small_bold"],
                        fg="#1E293B",
                        bg="#F1F5F9",
                        padx=6,
                        pady=5,
                        anchor="w"
                    ).grid(row=r_idx + 1, column=0, sticky="nsew", padx=1, pady=1)

                    cell_vars[r_name] = {}
                    r_saved = saved_table.get(r_name, {}) if isinstance(saved_table, dict) else {}
                    for c_idx, c_name in enumerate(cols):
                        is_fixed = (c_name in fixed_cols) or (isinstance(fixed_cells, dict) and r_name in fixed_cells and c_name in fixed_cells[r_name])
                        fixed_val = fixed_cells.get(r_name, {}).get(c_name, "") if isinstance(fixed_cells, dict) else ""
                        init_cell = r_saved.get(c_name, "") if isinstance(r_saved, dict) else ""
                        if not init_cell and is_fixed:
                            init_cell = fixed_val

                        c_var = tk.StringVar(value=str(init_cell or ""))
                        cell_vars[r_name][c_name] = c_var

                        if is_fixed:
                            tk.Label(
                                grid_holder,
                                text=f"{init_cell or '-'} 🔒",
                                font=FONTS["small_bold"],
                                fg="#0369A1",
                                bg="#E0F2FE",
                                padx=6,
                                pady=5,
                                anchor="center"
                            ).grid(row=r_idx + 1, column=c_idx + 1, sticky="nsew", padx=1, pady=1)
                        else:
                            ent = ttk.Entry(grid_holder, textvariable=c_var, width=12, justify="center")
                            ent.grid(row=r_idx + 1, column=c_idx + 1, sticky="ew", padx=2, pady=2)

                self.param_widgets.append({
                    "name": p_name,
                    "is_table": True,
                    "columns": cols,
                    "rows": rows,
                    "fixed_columns": fixed_cols,
                    "fixed_cells": fixed_cells,
                    "col_normal_ranges": col_normal_ranges,
                    "cell_vars": cell_vars
                })
                grid_row += 1
                continue

            # Check if previously saved
            saved_item = saved_lookup.get(p_name, {})
            initial_val = saved_item.get("value", "")

            # 1. Parameter Label
            lbl = tk.Label(self.scrollable_frame, text=p_name, font=FONTS["body_bold"], bg=COLORS["card_bg"], anchor="w")
            lbl.grid(row=grid_row, column=0, sticky="w", padx=8, pady=6)

            # 2. Input Container Field
            val_var = tk.StringVar(value=initial_val)

            if p_type == "choice" and p.get("options"):
                opts = [o.strip() for o in p["options"].split(",")]
                entry_widget = ttk.Combobox(self.scrollable_frame, textvariable=val_var, values=opts, state="readonly", width=26)
            else:
                entry_widget = ttk.Entry(self.scrollable_frame, textvariable=val_var, width=28)

            entry_widget.grid(row=grid_row, column=1, sticky="ew", padx=8, pady=6)

            # 3. Unit
            u_lbl = tk.Label(self.scrollable_frame, text=unit or "-", font=FONTS["body"], fg=COLORS["text_muted"], bg=COLORS["card_bg"], anchor="center")
            u_lbl.grid(row=grid_row, column=2, sticky="ew", padx=8, pady=6)

            # 4. Ref Range
            r_lbl = tk.Label(self.scrollable_frame, text=ref_range or "-", font=FONTS["body"], fg=COLORS["text_muted"], bg=COLORS["card_bg"])
            r_lbl.grid(row=grid_row, column=3, sticky="w", padx=8, pady=6)

            self.param_widgets.append({
                "name": p_name,
                "unit": unit,
                "ref_range": ref_range,
                "val_var": val_var
            })
            grid_row += 1

        self._initial_param_snapshot = self._capture_param_snapshot()

    def _capture_param_snapshot(self) -> List[Any]:
        """Capture current entered parameter values to detect unsaved edits."""
        snapshot: List[Any] = []
        for pw in self.param_widgets:
            if pw.get("is_table"):
                snapshot.append((
                    pw["name"],
                    tuple(
                        (r_name, tuple((c_name, var.get().strip()) for c_name, var in col_map.items()))
                        for r_name, col_map in pw["cell_vars"].items()
                    )
                ))
            else:
                snapshot.append((pw["name"], pw["val_var"].get().strip()))
        return snapshot

    def _has_unsaved_changes(self) -> bool:
        """Return True if any current test field differs from its initially loaded state."""
        initial = getattr(self, "_initial_param_snapshot", None)
        if initial is None:
            return False
        return self._capture_param_snapshot() != initial

    def _save_current_results(self, silent: bool = False) -> bool:
        """Save results for current test into SQLite. Returns True on success."""
        if not self.current_invoice or not self.current_test:
            if not silent:
                messagebox.showinfo("Select Test", "Please select an invoice and test first.")
            return False

        results_data = []
        for pw in self.param_widgets:
            if pw.get("is_table"):
                table_data = {
                    r_name: {c_name: var.get().strip() for c_name, var in col_map.items()}
                    for r_name, col_map in pw["cell_vars"].items()
                }
                results_data.append({
                    "name": pw["name"],
                    "type": "table",
                    "is_table": True,
                    "columns": pw["columns"],
                    "rows": pw["rows"],
                    "fixed_columns": pw["fixed_columns"],
                    "fixed_cells": pw["fixed_cells"],
                    "col_normal_ranges": pw.get("col_normal_ranges", {}),
                    "table_data": table_data,
                    "value": json.dumps(table_data),
                    "flag": "Normal"
                })
            else:
                val = pw["val_var"].get().strip()
                results_data.append({
                    "name": pw["name"],
                    "value": val,
                    "unit": pw["unit"],
                    "ref_range": pw["ref_range"],
                    "flag": "Normal"
                })

        invoice_id = self.current_invoice["id"]
        test_id = self.current_test["id"]

        try:
            DBManager.save_test_result(invoice_id, test_id, results_data)
            self._initial_param_snapshot = self._capture_param_snapshot()
            if self.tests_tree.exists(str(test_id)):
                self.tests_tree.set(str(test_id), "status", "✓ Completed")
            self.load_invoice_list()
            for txt, i_id in self.invoice_map.items():
                if i_id == invoice_id:
                    self.invoice_combo_var.set(txt)
                    break
            if hasattr(self, "save_status_lbl"):
                self.save_status_lbl.config(
                    text=f"✓ Auto-saved '{self.current_test['name']}' for INV-{invoice_id:05d}",
                    fg=COLORS["success"]
                )
            if not silent:
                messagebox.showinfo("Results Saved", f"Results for '{self.current_test['name']}' saved successfully!")
            return True
        except Exception as e:
            messagebox.showerror("Error Saving Results", f"Could not save test results: {e}")
            return False

    def _save_and_preview_report(self) -> None:
        """Auto-save currently entered test results and open report preview & print view."""
        if not self.current_invoice:
            messagebox.showinfo("Select Invoice", "Please select an invoice first.")
            return

        if self.current_test and not self._save_current_results(silent=True):
            return

        self._open_report_html()

    def _print_medical_report_pdf(self) -> None:
        """Preview and print HTML medical report."""
        self._save_and_preview_report()

    def _open_report_html(self) -> None:
        """Generate offline HTML report with auto-print."""
        if not self.current_invoice:
            messagebox.showinfo("Select Invoice", "Please select an invoice first.")
            return

        inv_id = self.current_invoice["id"]
        try:
            html_path = generate_report_html(inv_id)
            open_document(html_path)
        except Exception as e:
            messagebox.showerror("Printing Error", f"Could not generate HTML report: {e}")
