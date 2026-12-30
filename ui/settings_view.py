"""
Laboratory Settings Module for Medical Laboratory Management System.
Allows configuring laboratory letterhead, doctor signatures, contact details, currency, and report notes.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any, Optional
from db_manager import DBManager
from ui.theme import COLORS, FONTS


class SettingsView(ttk.Frame):
    """Laboratory profile and report customization settings."""

    def __init__(self, parent: ttk.Frame, controller: Any = None):
        super().__init__(parent)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_header()
        self._build_form()

        self.load_settings()

    def _build_header(self) -> None:
        """Top banner."""
        hdr = ttk.Frame(self)
        hdr.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 10))

        tk.Label(hdr, text="Laboratory Configuration & Report Letterhead", font=FONTS["title"], fg=COLORS["primary"], bg=COLORS["app_bg"]).pack(side="left")

        # Real-time notice badge
        notice = tk.Label(
            hdr,
            text="⚡ Changes apply immediately to all upcoming test invoices & reports",
            font=FONTS["badge"],
            fg="#166534",
            bg="#DCFCE7",
            padx=10,
            pady=4
        )
        notice.pack(side="right")

    def _build_form(self) -> None:
        """Settings form container."""
        card = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["card_border"], highlightthickness=1)
        card.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        card.columnconfigure(1, weight=1)

        form_frame = tk.Frame(card, bg=COLORS["card_bg"], padx=20, pady=15)
        form_frame.pack(fill="both", expand=True)
        form_frame.columnconfigure(1, weight=1)

        tk.Label(form_frame, text="Report Header & Branding", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"]).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        # 1. Lab Name
        tk.Label(form_frame, text="Laboratory Name *:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=1, column=0, sticky="w", pady=6)
        self.lab_name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.lab_name_var).grid(row=1, column=1, sticky="ew", pady=6)

        # 2. Tagline
        tk.Label(form_frame, text="Tagline / Certification:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=2, column=0, sticky="w", pady=6)
        self.tagline_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.tagline_var).grid(row=2, column=1, sticky="ew", pady=6)

        # 3. Address
        tk.Label(form_frame, text="Facility Address:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=3, column=0, sticky="w", pady=6)
        self.address_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.address_var).grid(row=3, column=1, sticky="ew", pady=6)

        # 4. Phone
        tk.Label(form_frame, text="Phone / Contact Numbers:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=4, column=0, sticky="w", pady=6)
        self.phone_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.phone_var).grid(row=4, column=1, sticky="ew", pady=6)

        # 5. Email
        tk.Label(form_frame, text="Official Email:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=5, column=0, sticky="w", pady=6)
        self.email_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.email_var).grid(row=5, column=1, sticky="ew", pady=6)

        # Divider
        tk.Frame(form_frame, bg=COLORS["card_border"], height=1).grid(row=6, column=0, columnspan=2, sticky="ew", pady=12)

        tk.Label(form_frame, text="Signatures & Billing Customization", font=FONTS["subtitle"], fg=COLORS["primary"], bg=COLORS["card_bg"]).grid(row=7, column=0, columnspan=2, sticky="w", pady=(0, 10))

        # 6. Director / Pathologist
        tk.Label(form_frame, text="Pathologist / Lab Director:", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=8, column=0, sticky="w", pady=6)
        self.director_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.director_var).grid(row=8, column=1, sticky="ew", pady=6)

        # 7. Lab Technologist
        tk.Label(form_frame, text="Senior Lab Technologist:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=9, column=0, sticky="w", pady=6)
        self.tech_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.tech_var).grid(row=9, column=1, sticky="ew", pady=6)

        # 8. Currency Symbol
        tk.Label(form_frame, text="Currency Symbol (e.g. PKR, Rs., $, €):", font=FONTS["body_bold"], bg=COLORS["card_bg"]).grid(row=10, column=0, sticky="w", pady=6)
        self.curr_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.curr_var, width=10).grid(row=10, column=1, sticky="w", pady=6)

        # 9. Footer Note
        tk.Label(form_frame, text="Report Footer Disclaimer:", font=FONTS["body"], bg=COLORS["card_bg"]).grid(row=11, column=0, sticky="w", pady=6)
        self.footer_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.footer_var).grid(row=11, column=1, sticky="ew", pady=6)

        # Save Button
        btn_frame = tk.Frame(form_frame, bg=COLORS["card_bg"], pady=15)
        btn_frame.grid(row=12, column=0, columnspan=2, sticky="ew")

        btn_save = ttk.Button(btn_frame, text="💾 Save Laboratory Settings", style="Primary.TButton", command=self._save_settings)
        btn_save.pack(side="left")

    def load_settings(self) -> None:
        """Fetch current settings from SQLite."""
        settings = DBManager.get_settings()
        self.lab_name_var.set(settings.get("lab_name", ""))
        self.tagline_var.set(settings.get("tagline", ""))
        self.address_var.set(settings.get("address", ""))
        self.phone_var.set(settings.get("phone", ""))
        self.email_var.set(settings.get("email", ""))
        self.director_var.set(settings.get("director", ""))
        self.tech_var.set(settings.get("technician", ""))
        self.curr_var.set(settings.get("currency", "PKR"))
        self.footer_var.set(settings.get("footer_note", ""))

    def _save_settings(self) -> None:
        """Persist settings to SQLite."""
        name = self.lab_name_var.get().strip()
        if not name:
            messagebox.showwarning("Validation Error", "Laboratory Name cannot be blank.")
            return

        settings = {
            "lab_name": name,
            "tagline": self.tagline_var.get().strip(),
            "address": self.address_var.get().strip(),
            "phone": self.phone_var.get().strip(),
            "email": self.email_var.get().strip(),
            "director": self.director_var.get().strip(),
            "technician": self.tech_var.get().strip(),
            "currency": self.curr_var.get().strip() or "PKR",
            "footer_note": self.footer_var.get().strip()
        }

        try:
            DBManager.update_settings(settings)
            if self.controller and hasattr(self.controller, "update_branding"):
                self.controller.update_branding(name, self.tagline_var.get().strip())
            messagebox.showinfo(
                "Settings Saved",
                "Laboratory configuration saved successfully!\n\n"
                "✓ All subsequent test invoices, receipts, and clinical diagnostic reports will immediately use the updated Laboratory Name, Address, and Phone Number."
            )
        except Exception as e:
            messagebox.showerror("Error", f"Could not save settings: {e}")
