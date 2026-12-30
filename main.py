"""
Main Application Entry Point for Medical Laboratory Management System.
A 100% offline desktop application with SQLite backend and ReportLab PDF reporting.
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Type, Optional

from database import init_database, get_resource_path
from db_manager import DBManager
from ui.theme import COLORS, FONTS, apply_theme
from ui.dashboard_view import DashboardView
from ui.catalog_view import CatalogView
from ui.billing_view import BillingView
from ui.results_entry_view import ResultsEntryView
from ui.history_view import HistoryView
from ui.settings_view import SettingsView


class LabManagementApp(tk.Tk):
    """Main desktop application window and navigation controller."""

    def __init__(self):
        super().__init__()

        # Ensure database is created and seeded
        init_database()

        # Window settings for standard desktop ergonomics
        self.title("Sahil Clinical Laboratory — Medical Management System")
        self.geometry("1380x860")
        self.minsize(1120, 720)

        # Load bundled read-only application icon (uses sys._MEIPASS when frozen)
        icon_path = get_resource_path(os.path.join('assets', 'app_icon.ico'))
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except Exception:
                pass

        # Attempt to open maximized like standard desktop management software
        try:
            self.state("zoomed")
        except Exception:
            pass

        # Configure styles
        self.style = apply_theme(self)
        self.configure(bg=COLORS["app_bg"])

        # Layout configuration
        self.columnconfigure(0, weight=0) # Sidebar
        self.columnconfigure(1, weight=1) # Main Content
        self.rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content_area()
        self.update_branding()

        # Keyboard shortcuts
        self.bind("<F1>", lambda e: self.show_view("DashboardView"))
        self.bind("<F2>", lambda e: self.show_view("BillingView"))
        self.bind("<F3>", lambda e: self.show_view("ResultsEntryView"))
        self.bind("<F4>", lambda e: self.show_view("CatalogView"))
        self.bind("<F5>", lambda e: self.refresh_active_view())

        # Start on Dashboard
        self.show_view("DashboardView")

    def _build_sidebar(self) -> None:
        """Create navigation sidebar."""
        self.sidebar = tk.Frame(self, bg=COLORS["nav_bg"], width=260)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.columnconfigure(0, weight=1)
        self.sidebar.rowconfigure(7, weight=1) # Spacer

        # 1. Branding Header
        brand_frame = tk.Frame(self.sidebar, bg=COLORS["nav_bg"], padx=18, pady=20)
        brand_frame.grid(row=0, column=0, sticky="ew")

        self.brand_logo = tk.Label(
            brand_frame,
            text="⚕ SAHIL LAB",
            font=("Segoe UI", 18, "bold"),
            fg=COLORS["nav_accent"],
            bg=COLORS["nav_bg"]
        )
        self.brand_logo.pack(anchor="w")

        self.brand_sub = tk.Label(
            brand_frame,
            text="CLINICAL DIAGNOSTICS",
            font=("Segoe UI", 9, "bold"),
            fg=COLORS["nav_text"],
            bg=COLORS["nav_bg"]
        )
        self.brand_sub.pack(anchor="w", pady=(3, 0))

        # Divider
        tk.Frame(self.sidebar, bg=COLORS["nav_hover"], height=1).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))

        # 2. Navigation items
        self.nav_buttons: Dict[str, tk.Button] = {}
        nav_items = [
            ("DashboardView", "📊  Dashboard (F1)"),
            ("BillingView", "💳  Billing & Invoices (F2)"),
            ("ResultsEntryView", "🔬  Results Entry (F3)"),
            ("CatalogView", "🧪  Tests Catalog (F4)"),
            ("HistoryView", "📁  History & Records"),
            ("SettingsView", "⚙️  Lab Settings")
        ]

        for idx, (view_key, label_text) in enumerate(nav_items, start=2):
            btn = tk.Button(
                self.sidebar,
                text=label_text,
                font=FONTS["section"],
                fg=COLORS["nav_text"],
                bg=COLORS["nav_bg"],
                activebackground=COLORS["nav_hover"],
                activeforeground="#FFFFFF",
                bd=0,
                padx=18,
                pady=13,
                anchor="w",
                cursor="hand2",
                command=lambda vk=view_key: self.show_view(vk)
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=10, pady=3)
            self.nav_buttons[view_key] = btn

        # 3. Bottom Status Info
        bottom_frame = tk.Frame(self.sidebar, bg=COLORS["nav_bg"], padx=14, pady=14)
        bottom_frame.grid(row=8, column=0, sticky="ew")

        status_lbl = tk.Label(
            bottom_frame,
            text="● Local SQLite: Connected\n100% Offline Mode",
            font=FONTS["badge"],
            fg="#10B981", # Emerald
            bg=COLORS["nav_bg"],
            justify="left"
        )
        status_lbl.pack(anchor="w")

    def _build_content_area(self) -> None:
        """Create container for swapped views."""
        self.content_container = ttk.Frame(self)
        self.content_container.grid(row=0, column=1, sticky="nsew")
        self.content_container.columnconfigure(0, weight=1)
        self.content_container.rowconfigure(0, weight=1)

        self.views: Dict[str, ttk.Frame] = {}

        # Instantiate modular views
        view_classes = {
            "DashboardView": DashboardView,
            "BillingView": BillingView,
            "ResultsEntryView": ResultsEntryView,
            "CatalogView": CatalogView,
            "HistoryView": HistoryView,
            "SettingsView": SettingsView
        }

        for name, cls in view_classes.items():
            view_instance = cls(self.content_container, controller=self)
            self.views[name] = view_instance
            view_instance.grid(row=0, column=0, sticky="nsew")

    def show_view(self, view_name: str) -> None:
        """Raise the specified view to the top and highlight its nav button."""
        if view_name not in self.views:
            return

        # Bring view to front
        view = self.views[view_name]
        view.tkraise()
        self.active_view_name = view_name

        # Highlight sidebar button
        for vk, btn in self.nav_buttons.items():
            if vk == view_name:
                btn.config(bg=COLORS["nav_hover"], fg=COLORS["nav_accent"])
            else:
                btn.config(bg=COLORS["nav_bg"], fg=COLORS["nav_text"])

        # Auto-refresh view data when navigated to
        if hasattr(view, "refresh_data"):
            view.refresh_data()
        elif hasattr(view, "load_catalog"):
            view.load_catalog()
        elif hasattr(view, "load_tests_catalog"):
            view.load_tests_catalog()
        elif hasattr(view, "load_invoice_list"):
            view.load_invoice_list()
        elif hasattr(view, "load_invoices"):
            view.load_invoices()
        elif hasattr(view, "load_settings"):
            view.load_settings()

    def open_results_for_invoice(self, invoice_id: int) -> None:
        """Switch to ResultsEntryView and preselect the given invoice."""
        self.show_view("ResultsEntryView")
        results_view: ResultsEntryView = self.views["ResultsEntryView"]
        results_view.select_invoice_by_id(invoice_id)

    def refresh_active_view(self) -> None:
        """Refresh whichever view is currently active."""
        if hasattr(self, "active_view_name"):
            self.show_view(self.active_view_name)

    def update_branding(self, lab_name: Optional[str] = None, tagline: Optional[str] = None) -> None:
        """Update window title and sidebar branding dynamically."""
        if not lab_name:
            settings = DBManager.get_settings()
            lab_name = settings.get("lab_name", "SAHIL CLINICAL LABORATORY")
            tagline = settings.get("tagline", "CLINICAL DIAGNOSTICS")
        self.title(f"{lab_name} — Medical Management System")
        if hasattr(self, "brand_logo"):
            display_name = lab_name if len(lab_name) <= 18 else (lab_name[:16] + "..")
            self.brand_logo.config(text=f"⚕ {display_name.upper()}")
        if hasattr(self, "brand_sub") and tagline:
            self.brand_sub.config(text=tagline.upper()[:28])


def main():
    """Application launcher with High-DPI scaling enabled."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

    app = LabManagementApp()
    app.mainloop()


if __name__ == "__main__":
    main()
