"""
Dynamic Test Catalog Module for Medical Laboratory Management System.
Allows users to create, modify, and delete medical tests and their dynamic clinical parameters
with an inline same-screen editor (inputs, sections, and 2D tables).
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any, List, Optional
from db_manager import DBManager
from ui.theme import COLORS, FONTS


class CatalogView(ttk.Frame):
    """Dynamic Test Catalog with inline same-screen parameter & table management."""

    def __init__(self, parent: ttk.Frame, controller: Any = None):
        super().__init__(parent)
        self.controller = controller

        self.current_test_id: Optional[int] = None
        self.parameters_list: List[Dict[str, Any]] = []
        self._inline_editors: List[Dict[str, Any]] = []

        self.columnconfigure(0, weight=4)  # Catalog List
        self.columnconfigure(1, weight=6)  # Inline Editor Pane
        self.rowconfigure(0, weight=1)

        self._build_catalog_pane()
        self._build_editor_pane()

        self.load_catalog()

    def _build_catalog_pane(self) -> None:
        """Left panel: Test search and list of tests."""
        left_frame = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(15, 8), pady=15)
        left_frame.columnconfigure(0, weight=1)
        left_frame.rowconfigure(2, weight=1)

        hdr = tk.Frame(left_frame, bg=COLORS["card_bg"], padx=12, pady=10)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.columnconfigure(0, weight=1)

        tk.Label(hdr, text="Medical Tests Catalog", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"]).grid(row=0, column=0, sticky="w")
        ttk.Button(hdr, text="+ New Test", style="Primary.TButton", command=self.clear_editor).grid(row=0, column=1, sticky="e")

        filter_frame = tk.Frame(left_frame, bg=COLORS["card_bg"], padx=12, pady=4)
        filter_frame.grid(row=1, column=0, sticky="ew")
        filter_frame.columnconfigure(0, weight=1)

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filter_frame, textvariable=self.search_var)
        search_entry.pack(fill="x", padx=4)
        search_entry.insert(0, "Search test...")
        search_entry.bind("<FocusIn>", lambda e: search_entry.delete(0, "end") if self.search_var.get() == "Search test..." else None)
        self.search_var.trace_add("write", lambda *args: self.load_catalog())

        tree_container = ttk.Frame(left_frame)
        tree_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=8)
        tree_container.columnconfigure(0, weight=1)
        tree_container.rowconfigure(0, weight=1)

        cols = ("id", "name", "price", "params_count")
        self.tree = ttk.Treeview(tree_container, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("id", text="#")
        self.tree.heading("name", text="Test Name")
        self.tree.heading("price", text="Price (PKR)")
        self.tree.heading("params_count", text="Report Inputs")

        self.tree.column("id", width=35, anchor="center")
        self.tree.column("name", width=180, anchor="w")
        self.tree.column("price", width=85, anchor="e")
        self.tree.column("params_count", width=105, anchor="center")

        scroll_y = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<<TreeviewSelect>>", self._on_select_test)

        footer = tk.Frame(left_frame, bg=COLORS["card_bg"], padx=12, pady=10)
        footer.grid(row=3, column=0, sticky="ew")
        ttk.Button(footer, text="Delete Selected Test", style="Danger.TButton", command=self._delete_selected_test).pack(side="left")

    def _build_editor_pane(self) -> None:
        """Right panel: Test metadata & inline same-screen parameters/table editor."""
        right_frame = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 15), pady=15)
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(2, weight=1)

        hdr = tk.Frame(right_frame, bg=COLORS["card_bg"], padx=14, pady=10)
        hdr.grid(row=0, column=0, sticky="ew")

        self.editor_title_lbl = tk.Label(
            hdr,
            text="Add New Medical Test",
            font=FONTS["subtitle"],
            fg=COLORS["primary"],
            bg=COLORS["card_bg"]
        )
        self.editor_title_lbl.pack(anchor="w")

        meta_frame = tk.Frame(right_frame, bg=COLORS["card_bg"], padx=14, pady=6)
        meta_frame.grid(row=1, column=0, sticky="ew")
        meta_frame.columnconfigure(1, weight=3)
        meta_frame.columnconfigure(3, weight=1)

        tk.Label(meta_frame, text="Test Name *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=0, column=0, sticky="w", pady=4, padx=(0, 6))
        self.test_name_var = tk.StringVar()
        self.test_name_entry = ttk.Entry(meta_frame, textvariable=self.test_name_var)
        self.test_name_entry.grid(row=0, column=1, columnspan=3, sticky="ew", pady=4)

        tk.Label(meta_frame, text="Price (PKR) *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=1, column=0, sticky="w", pady=4, padx=(0, 6))
        self.test_price_var = tk.StringVar(value="0.00")
        self.test_price_entry = ttk.Entry(meta_frame, textvariable=self.test_price_var, width=14)
        self.test_price_entry.grid(row=1, column=1, sticky="w", pady=4)

        # Dynamic Inline Parameters & Tables Section
        params_section = tk.Frame(right_frame, bg=COLORS["card_bg"], padx=14, pady=8)
        params_section.grid(row=2, column=0, sticky="nsew")
        params_section.columnconfigure(0, weight=1)
        params_section.rowconfigure(1, weight=1)

        ptoolbar = tk.Frame(params_section, bg=COLORS["card_bg"])
        ptoolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        tk.Label(ptoolbar, text="Test Report Input Fields", font=FONTS["section"], fg=COLORS["primary"], bg=COLORS["card_bg"]).pack(side="left")

        ttk.Button(ptoolbar, text="+ Add Input", style="Success.TButton", command=self._add_parameter).pack(side="right", padx=3)
        ttk.Button(ptoolbar, text="＋ Add Section", style="Primary.TButton", command=self._add_section).pack(side="right", padx=3)
        ttk.Button(ptoolbar, text="▦ Add Table", style="Primary.TButton", command=self._add_table).pack(side="right", padx=3)

        # Scrollable inline editor canvas
        editor_wrap = tk.Frame(params_section, bg=COLORS["app_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        editor_wrap.grid(row=1, column=0, sticky="nsew")
        editor_wrap.columnconfigure(0, weight=1)
        editor_wrap.rowconfigure(0, weight=1)

        self.params_canvas = tk.Canvas(editor_wrap, bg=COLORS["app_bg"], highlightthickness=0)
        p_scroll_y = ttk.Scrollbar(editor_wrap, orient="vertical", command=self.params_canvas.yview)
        self.params_scroll_frame = tk.Frame(self.params_canvas, bg=COLORS["app_bg"], padx=8, pady=8)

        self.params_scroll_frame.bind(
            "<Configure>",
            lambda e: self.params_canvas.configure(scrollregion=self.params_canvas.bbox("all"))
        )
        self._canvas_window = self.params_canvas.create_window((0, 0), window=self.params_scroll_frame, anchor="nw")
        self.params_canvas.configure(yscrollcommand=p_scroll_y.set)
        self.params_canvas.bind("<Configure>", lambda e: self.params_canvas.itemconfig(self._canvas_window, width=e.width))

        self.params_canvas.grid(row=0, column=0, sticky="nsew")
        p_scroll_y.grid(row=0, column=1, sticky="ns")

        # Bottom Bar
        bottom_bar = tk.Frame(right_frame, bg=COLORS["card_bg"], padx=14, pady=12)
        bottom_bar.grid(row=3, column=0, sticky="ew")

        ttk.Button(bottom_bar, text="💾 Save Medical Test & Inputs", style="Primary.TButton", command=self._save_test).pack(side="right", padx=4)
        ttk.Button(bottom_bar, text="Reset Form", style="Secondary.TButton", command=self.clear_editor).pack(side="right", padx=4)

    def load_catalog(self) -> None:
        """Fetch tests from SQLite and display in list."""
        search = self.search_var.get().strip()
        if search == "Search test...":
            search = ""

        tests = DBManager.get_all_tests(search=search)
        curr = DBManager.get_settings().get("currency", "PKR")

        for row in self.tree.get_children():
            self.tree.delete(row)

        for t in tests:
            p_count = len(t.get("parameters", []))
            self.tree.insert("", "end", values=(
                t["id"],
                t["name"],
                f"{curr} {t['price']:.2f}",
                f"{p_count} input(s)"
            ))

    def _on_select_test(self, event) -> None:
        """Populate inline editor with selected test."""
        selected = self.tree.selection()
        if not selected:
            return
        item_vals = self.tree.item(selected[0], "values")
        test_id = int(item_vals[0])
        test = DBManager.get_test_by_id(test_id)
        if not test:
            return

        self.current_test_id = test["id"]
        self.editor_title_lbl.config(text=f"Edit Medical Test: {test['name']}")
        self.test_name_var.set(test["name"])
        self.test_price_var.set(f"{test['price']:.2f}")

        self.parameters_list = test.get("parameters", [])
        self._refresh_params_tree()

    def clear_editor(self) -> None:
        """Reset editor form for creating a new test and focus the Test Name field."""
        self.current_test_id = None
        self.editor_title_lbl.config(text="Add New Medical Test")
        self.test_name_var.set("")
        self.test_price_var.set("0.00")
        self.parameters_list = []
        self._inline_editors = []
        self._refresh_params_tree()
        sel = self.tree.selection()
        if sel:
            self.tree.selection_remove(*sel)
        if hasattr(self, "params_canvas"):
            self.params_canvas.yview_moveto(0)
        if hasattr(self, "test_name_entry"):
            self.test_name_entry.focus_set()

    def _sync_params_from_widgets(self) -> None:
        """Read current values from all inline editable widgets into self.parameters_list."""
        if not self._inline_editors:
            return

        updated: List[Dict[str, Any]] = []
        for ed in self._inline_editors:
            kind = ed["kind"]
            if kind == "section":
                updated.append({
                    "name": ed["name_var"].get().strip().upper(),
                    "type": "section",
                    "is_section": True
                })
            elif kind == "table":
                cols: List[str] = []
                col_normal_ranges: Dict[str, str] = {}
                for cv, nv in zip(ed["col_vars"], ed["col_nr_vars"]):
                    c_name = cv.get().strip()
                    if not c_name:
                        c_name = "Col"
                    cols.append(c_name)
                    nr_val = nv.get().strip()
                    if nr_val:
                        col_normal_ranges[c_name] = nr_val

                rows = [rv.get().strip() or "Row" for rv in ed["row_vars"]]
                item: Dict[str, Any] = {
                    "name": ed["name_var"].get().strip().upper() or "TEST MATRIX TABLE",
                    "type": "table",
                    "is_table": True,
                    "columns": cols,
                    "rows": rows,
                    "col_normal_ranges": col_normal_ranges,
                    "fixed_columns": ed.get("fixed_columns", []),
                    "fixed_cells": ed.get("fixed_cells", {})
                }
                updated.append(item)
            else:
                updated.append({
                    "name": ed["name_var"].get().strip(),
                    "unit": ed["unit_var"].get().strip(),
                    "ref_range": ed["ref_var"].get().strip(),
                    "type": "text"
                })
        self.parameters_list = updated

    def _refresh_params_tree(self) -> None:
        """Render all inputs, sections, and 2D tables as inline editable controls on the same screen."""
        for child in self.params_scroll_frame.winfo_children():
            child.destroy()
        self._inline_editors = []

        if not self.parameters_list:
            tk.Label(
                self.params_scroll_frame,
                text="No inputs added yet. Click '+ Add Input', '＋ Add Section', or '▦ Add Table' above to build this test inline.",
                font=FONTS["small"],
                fg=COLORS["text_muted"],
                bg=COLORS["app_bg"],
                pady=20
            ).pack(fill="x")
            return

        for idx, p in enumerate(self.parameters_list):
            if p.get("is_section") or p.get("type") == "section":
                self._render_inline_section(idx, p)
            elif p.get("is_table") or p.get("type") == "table":
                self._render_inline_table(idx, p)
            else:
                self._render_inline_input(idx, p)

    def _render_inline_input(self, idx: int, p: Dict[str, Any]) -> None:
        row_card = tk.Frame(self.params_scroll_frame, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1, padx=8, pady=6)
        row_card.pack(fill="x", pady=3)
        row_card.columnconfigure(1, weight=3)
        row_card.columnconfigure(3, weight=1)
        row_card.columnconfigure(5, weight=2)

        name_var = tk.StringVar(value=p.get("name", ""))
        unit_var = tk.StringVar(value=p.get("unit", ""))
        ref_var = tk.StringVar(value=p.get("ref_range", ""))

        tk.Label(row_card, text="Input:", font=FONTS["small_bold"], fg=COLORS["primary"], bg=COLORS["card_bg"]).grid(row=0, column=0, sticky="w", padx=(0, 4))
        name_ent = ttk.Entry(row_card, textvariable=name_var)
        name_ent.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        tk.Label(row_card, text="Unit:", font=FONTS["small_bold"], fg=COLORS["text_muted"], bg=COLORS["card_bg"]).grid(row=0, column=2, sticky="w", padx=(0, 4))
        ttk.Entry(row_card, textvariable=unit_var, width=10).grid(row=0, column=3, sticky="ew", padx=(0, 8))

        tk.Label(row_card, text="Normal Range:", font=FONTS["small_bold"], fg=COLORS["text_muted"], bg=COLORS["card_bg"]).grid(row=0, column=4, sticky="w", padx=(0, 4))
        ttk.Entry(row_card, textvariable=ref_var, width=16).grid(row=0, column=5, sticky="ew", padx=(0, 8))

        act = tk.Frame(row_card, bg=COLORS["card_bg"])
        act.grid(row=0, column=6, sticky="e")
        ttk.Button(act, text="▲", style="Secondary.TButton", width=3, command=lambda i=idx: self._move_item(i, -1)).pack(side="left", padx=1)
        ttk.Button(act, text="▼", style="Secondary.TButton", width=3, command=lambda i=idx: self._move_item(i, 1)).pack(side="left", padx=1)
        ttk.Button(act, text="✕", style="Danger.TButton", width=3, command=lambda i=idx: self._remove_item(i)).pack(side="left", padx=1)

        self._inline_editors.append({
            "kind": "input",
            "name_var": name_var,
            "unit_var": unit_var,
            "ref_var": ref_var,
            "focus_widget": name_ent
        })

    def _render_inline_section(self, idx: int, p: Dict[str, Any]) -> None:
        sec_card = tk.Frame(self.params_scroll_frame, bg="#E2E8F0", highlightbackground="#94A3B8", highlightthickness=1, padx=8, pady=6)
        sec_card.pack(fill="x", pady=4)
        sec_card.columnconfigure(1, weight=1)

        name_var = tk.StringVar(value=p.get("name", ""))
        tk.Label(sec_card, text="📁 SECTION:", font=FONTS["small_bold"], fg=COLORS["nav_bg"], bg="#E2E8F0").grid(row=0, column=0, sticky="w", padx=(0, 6))
        sec_ent = ttk.Entry(sec_card, textvariable=name_var)
        sec_ent.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        act = tk.Frame(sec_card, bg="#E2E8F0")
        act.grid(row=0, column=2, sticky="e")
        ttk.Button(act, text="▲", style="Secondary.TButton", width=3, command=lambda i=idx: self._move_item(i, -1)).pack(side="left", padx=1)
        ttk.Button(act, text="▼", style="Secondary.TButton", width=3, command=lambda i=idx: self._move_item(i, 1)).pack(side="left", padx=1)
        ttk.Button(act, text="✕", style="Danger.TButton", width=3, command=lambda i=idx: self._remove_item(i)).pack(side="left", padx=1)

        self._inline_editors.append({
            "kind": "section",
            "name_var": name_var,
            "focus_widget": sec_ent
        })

    def _render_inline_table(self, idx: int, p: Dict[str, Any]) -> None:
        tbl_card = tk.Frame(self.params_scroll_frame, bg="#F0FDFA", highlightbackground="#0D9488", highlightthickness=1, padx=10, pady=8)
        tbl_card.pack(fill="x", pady=5)
        tbl_card.columnconfigure(0, weight=1)

        cols = list(p.get("columns") or ["1:20", "1:40", "1:80", "1:160"])
        rows = list(p.get("rows") or ["S. Typhi 'O'", "S. Typhi 'H'"])
        col_nrs = p.get("col_normal_ranges") or {}

        name_var = tk.StringVar(value=p.get("name", "WIDAL AGGLUTINATION TEST"))
        r_count_var = tk.IntVar(value=max(1, len(rows)))
        c_count_var = tk.IntVar(value=max(1, len(cols)))

        # Header row: Table Name + Rows/Cols Spinboxes + Move/Delete
        hdr = tk.Frame(tbl_card, bg="#F0FDFA")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        hdr.columnconfigure(1, weight=1)

        tk.Label(hdr, text="▦ TABLE:", font=FONTS["small_bold"], fg="#0F766E", bg="#F0FDFA").grid(row=0, column=0, sticky="w", padx=(0, 6))
        tbl_ent = ttk.Entry(hdr, textvariable=name_var)
        tbl_ent.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        size_box = tk.Frame(hdr, bg="#F0FDFA")
        size_box.grid(row=0, column=2, sticky="e")
        tk.Label(size_box, text="Rows:", font=FONTS["small_bold"], bg="#F0FDFA").pack(side="left", padx=(0, 2))
        tk.Spinbox(size_box, from_=1, to=25, textvariable=r_count_var, width=3, font=FONTS["small"]).pack(side="left", padx=(0, 6))
        tk.Label(size_box, text="Cols:", font=FONTS["small_bold"], bg="#F0FDFA").pack(side="left", padx=(0, 2))
        tk.Spinbox(size_box, from_=1, to=12, textvariable=c_count_var, width=3, font=FONTS["small"]).pack(side="left", padx=(0, 6))
        ttk.Button(size_box, text="Apply Size", style="Secondary.TButton", command=lambda i=idx, rv=r_count_var, cv=c_count_var: self._resize_table(i, rv, cv)).pack(side="left", padx=(0, 6))
        ttk.Button(size_box, text="▲", style="Secondary.TButton", width=3, command=lambda i=idx: self._move_item(i, -1)).pack(side="left", padx=1)
        ttk.Button(size_box, text="▼", style="Secondary.TButton", width=3, command=lambda i=idx: self._move_item(i, 1)).pack(side="left", padx=1)
        ttk.Button(size_box, text="✕", style="Danger.TButton", width=3, command=lambda i=idx: self._remove_item(i)).pack(side="left", padx=1)

        # Horizontal scrollable grid wrapper
        grid_holder = tk.Frame(tbl_card, bg="#FFFFFF", highlightbackground="#99F6E4", highlightthickness=1)
        grid_holder.grid(row=1, column=0, sticky="ew")
        grid_holder.columnconfigure(0, weight=2)
        for c_i in range(len(cols)):
            grid_holder.columnconfigure(c_i + 1, weight=1)

        # Top-left corner cell
        tk.Label(
            grid_holder,
            text="Test Input Name\n(Locked in Results)",
            font=FONTS["small_bold"],
            fg="#FFFFFF",
            bg="#0F766E",
            padx=6,
            pady=6,
            justify="center"
        ).grid(row=0, column=0, sticky="nsew", padx=1, pady=1)

        col_vars: List[tk.StringVar] = []
        col_nr_vars: List[tk.StringVar] = []
        for c_i, c_name in enumerate(cols):
            c_var = tk.StringVar(value=c_name)
            nr_var = tk.StringVar(value=str(col_nrs.get(c_name, "")))
            col_vars.append(c_var)
            col_nr_vars.append(nr_var)

            top_cell = tk.Frame(grid_holder, bg="#CCFBF1", padx=4, pady=4)
            top_cell.grid(row=0, column=c_i + 1, sticky="nsew", padx=1, pady=1)
            ttk.Entry(top_cell, textvariable=c_var, width=12, justify="center").pack(fill="x", pady=(0, 3))
            tk.Label(top_cell, text="Normal Range:", font=("Segoe UI", 8, "bold"), fg="#0F766E", bg="#CCFBF1").pack(anchor="w")
            ttk.Entry(top_cell, textvariable=nr_var, width=12, justify="center").pack(fill="x")

        row_vars: List[tk.StringVar] = []
        for r_i, r_name in enumerate(rows):
            r_var = tk.StringVar(value=r_name)
            row_vars.append(r_var)

            r_cell = tk.Frame(grid_holder, bg="#F8FAFC", padx=4, pady=4)
            r_cell.grid(row=r_i + 1, column=0, sticky="nsew", padx=1, pady=1)
            ttk.Entry(r_cell, textvariable=r_var, width=18).pack(fill="x")

            for c_i in range(len(cols)):
                tk.Label(
                    grid_holder,
                    text="Input Only",
                    font=FONTS["small"],
                    fg=COLORS["text_muted"],
                    bg="#F8FAFC",
                    padx=4,
                    pady=4,
                    relief="groove",
                    bd=1
                ).grid(row=r_i + 1, column=c_i + 1, sticky="nsew", padx=2, pady=2)

        self._inline_editors.append({
            "kind": "table",
            "name_var": name_var,
            "col_vars": col_vars,
            "col_nr_vars": col_nr_vars,
            "row_vars": row_vars,
            "fixed_columns": p.get("fixed_columns", []),
            "fixed_cells": p.get("fixed_cells", {}),
            "focus_widget": tbl_ent
        })

    def _resize_table(self, idx: int, r_count_var: tk.IntVar, c_count_var: tk.IntVar) -> None:
        self._sync_params_from_widgets()
        try:
            target_r = max(1, min(25, int(r_count_var.get())))
            target_c = max(1, min(12, int(c_count_var.get())))
        except (ValueError, tk.TclError):
            messagebox.showwarning("Invalid Size", "Please enter valid numbers for Rows and Columns.")
            return

        tbl = self.parameters_list[idx]
        cols = list(tbl.get("columns") or [])
        rows = list(tbl.get("rows") or [])
        col_nrs = dict(tbl.get("col_normal_ranges") or {})

        while len(cols) < target_c:
            cols.append(f"Col {len(cols) + 1}")
        cols = cols[:target_c]

        while len(rows) < target_r:
            rows.append(f"Parameter {len(rows) + 1}")
        rows = rows[:target_r]

        tbl["columns"] = cols
        tbl["rows"] = rows
        tbl["col_normal_ranges"] = {c: col_nrs.get(c, "") for c in cols if col_nrs.get(c, "")}
        self._refresh_params_tree()

    def _add_section(self) -> None:
        """Append a new inline editable section row on the same screen."""
        self._sync_params_from_widgets()
        self.parameters_list.append({
            "name": "NEW SECTION",
            "type": "section",
            "is_section": True
        })
        self._refresh_params_tree()
        if self._inline_editors and "focus_widget" in self._inline_editors[-1]:
            self._inline_editors[-1]["focus_widget"].focus_set()

    def _add_parameter(self) -> None:
        """Append a new inline editable input row on the same screen."""
        self._sync_params_from_widgets()
        self.parameters_list.append({
            "name": "",
            "unit": "",
            "ref_range": "",
            "type": "text"
        })
        self._refresh_params_tree()
        if self._inline_editors and "focus_widget" in self._inline_editors[-1]:
            self._inline_editors[-1]["focus_widget"].focus_set()

    def _add_table(self) -> None:
        """Append a new inline editable 2D table block on the same screen."""
        self._sync_params_from_widgets()
        self.parameters_list.append({
            "name": "WIDAL AGGLUTINATION TEST",
            "type": "table",
            "is_table": True,
            "columns": ["1:20", "1:40", "1:80", "1:160"],
            "rows": ["S. Typhi 'O'", "S. Typhi 'H'", "S. Paratyphi 'AH'", "S. Paratyphi 'BH'"],
            "col_normal_ranges": {
                "1:20": "Negative (<1:80)",
                "1:40": "Negative (<1:80)",
                "1:80": "Negative (<1:80)",
                "1:160": "Negative (<1:80)"
            },
            "fixed_columns": [],
            "fixed_cells": {}
        })
        self._refresh_params_tree()
        if self._inline_editors and "focus_widget" in self._inline_editors[-1]:
            self._inline_editors[-1]["focus_widget"].focus_set()

    def _remove_item(self, idx: int) -> None:
        self._sync_params_from_widgets()
        if 0 <= idx < len(self.parameters_list):
            del self.parameters_list[idx]
            self._refresh_params_tree()

    def _move_item(self, idx: int, delta: int) -> None:
        self._sync_params_from_widgets()
        new_idx = idx + delta
        if 0 <= idx < len(self.parameters_list) and 0 <= new_idx < len(self.parameters_list):
            self.parameters_list[idx], self.parameters_list[new_idx] = (
                self.parameters_list[new_idx], self.parameters_list[idx]
            )
            self._refresh_params_tree()

    def _save_test(self) -> None:
        """Validate and commit test definition to SQLite."""
        self._sync_params_from_widgets()
        name = self.test_name_var.get().strip()
        price_str = self.test_price_var.get().strip()

        if not name:
            messagebox.showwarning("Validation Error", "Test Name is required.")
            return
        try:
            price = float(price_str)
            if price < 0:
                raise ValueError()
        except ValueError:
            messagebox.showwarning("Validation Error", "Price must be a positive number.")
            return

        cleaned_params = [
            p for p in self.parameters_list
            if p.get("is_table") or p.get("is_section") or p.get("name", "").strip()
        ]

        if not cleaned_params:
            if not messagebox.askyesno("No Inputs", "This test has no inputs defined. Save anyway?"):
                return

        try:
            if self.current_test_id:
                DBManager.update_test(self.current_test_id, name, "General", price, cleaned_params)
                messagebox.showinfo("Success", f"Test '{name}' updated successfully!")
            else:
                new_id = DBManager.add_test(name, "General", price, cleaned_params)
                self.current_test_id = new_id
                messagebox.showinfo("Success", f"Test '{name}' created successfully!")

            self.parameters_list = cleaned_params
            self._refresh_params_tree()
            self.load_catalog()
        except Exception as e:
            messagebox.showerror("Error Saving Test", f"Could not save test: {e}")

    def _delete_selected_test(self) -> None:
        """Delete currently selected test."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Select Test", "Please select a test from the list to delete.")
            return
        vals = self.tree.item(selected[0], "values")
        test_id = int(vals[0])
        name = vals[1]

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to permanently delete '{name}'?"):
            try:
                DBManager.delete_test(test_id)
                self.clear_editor()
                self.load_catalog()
                messagebox.showinfo("Deleted", f"Test '{name}' was deleted.")
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete test: {e}")
