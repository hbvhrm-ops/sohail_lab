"""
UI Theme and Styling for Medical Laboratory Management System.
Defines cohesive clinical color palettes, fonts, and ttk widget styles.
"""

import tkinter as tk
from tkinter import ttk

# Cohesive Clinical Design Palette
COLORS = {
    # Brand / Navigation
    "nav_bg": "#0F172A",
    "nav_hover": "#1E293B",
    "nav_active": "#020617",
    "nav_text": "#CBD5E1",
    "nav_text_active": "#FFFFFF",
    "nav_accent": "#14B8A6",

    # Main Application
    "app_bg": "#F1F5F9",
    "card_bg": "#FFFFFF",
    "card_border": "#CBD5E1",
    "header_bg": "#FFFFFF",

    # Typography
    "text_dark": "#0F172A",
    "text_muted": "#64748B",
    "text_light": "#FFFFFF",

    # Status / Alerts
    "primary": "#1D4ED8",
    "primary_hover": "#1E40AF",
    "secondary": "#475569",
    "secondary_hover": "#334155",
    "success": "#0F766E",
    "success_hover": "#115E59",
    "warning": "#D97706",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "info": "#0284C7",

    # Medical Flagging Colors
    "flag_high": "#DC2626",
    "flag_high_bg": "#FEE2E2",
    "flag_low": "#2563EB",
    "flag_low_bg": "#DBEAFE",
    "flag_normal": "#059669",
    "flag_normal_bg": "#D1FAE5",

    # Table styling
    "table_header_bg": "#1E293B",
    "table_header_fg": "#F8FAFC",
    "table_row_even": "#FFFFFF",
    "table_row_odd": "#F8FAFC",
    "table_selected": "#DBEAFE"
}

FONTS = {
    "title": ("Segoe UI", 19, "bold"),
    "subtitle": ("Segoe UI", 13, "bold"),
    "section": ("Segoe UI", 12, "bold"),
    "body": ("Segoe UI", 10),
    "body_bold": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "small_bold": ("Segoe UI", 9, "bold"),
    "badge": ("Segoe UI", 9, "bold"),
    "mono": ("Consolas", 10),
    "stat_value": ("Segoe UI", 26, "bold"),
    "stat_label": ("Segoe UI", 10, "bold")
}


def apply_theme(root: tk.Tk) -> ttk.Style:
    """Configure modern ttk styles for the entire desktop application."""
    # Set default options so standard tk widgets (Listbox, Entry, Label) inherit proper readable sizes
    root.option_add("*Font", FONTS["body"])
    root.option_add("*Entry.Font", FONTS["body"])
    root.option_add("*Combobox.Font", FONTS["body"])
    root.option_add("*Listbox.Font", FONTS["body"])
    root.option_add("*Button.Font", FONTS["body_bold"])
    root.option_add("*Label.Font", FONTS["body"])

    style = ttk.Style(root)
    style.theme_use("clam")

    # Global styles
    style.configure(".", background=COLORS["app_bg"], foreground=COLORS["text_dark"], font=FONTS["body"])

    # Frame styles
    style.configure("TFrame", background=COLORS["app_bg"])
    style.configure("Card.TFrame", background=COLORS["card_bg"], relief="flat")
    style.configure("Nav.TFrame", background=COLORS["nav_bg"])

    # Label styles
    style.configure("TLabel", background=COLORS["app_bg"], foreground=COLORS["text_dark"], font=FONTS["body"])
    style.configure("Card.TLabel", background=COLORS["card_bg"], foreground=COLORS["text_dark"], font=FONTS["body"])
    style.configure("CardMuted.TLabel", background=COLORS["card_bg"], foreground=COLORS["text_muted"], font=FONTS["small"])
    style.configure("Title.TLabel", background=COLORS["app_bg"], foreground=COLORS["text_dark"], font=FONTS["title"])
    style.configure("CardTitle.TLabel", background=COLORS["card_bg"], foreground=COLORS["primary"], font=FONTS["subtitle"])

    # Entry and Combobox styles (crisp borders & focus highlight)
    style.configure(
        "TEntry",
        fieldbackground="#FFFFFF",
        foreground=COLORS["text_dark"],
        bordercolor="#CBD5E1",
        lightcolor="#FFFFFF",
        darkcolor="#CBD5E1",
        padding=(8, 6),
        font=FONTS["body"]
    )
    style.map("TEntry", bordercolor=[("focus", COLORS["primary"]), ("hover", "#94A3B8")])

    style.configure(
        "TCombobox",
        fieldbackground="#FFFFFF",
        background="#F8FAFC",
        foreground=COLORS["text_dark"],
        bordercolor="#CBD5E1",
        arrowcolor=COLORS["secondary"],
        padding=(8, 6),
        font=FONTS["body"]
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#FFFFFF")],
        bordercolor=[("focus", COLORS["primary"]), ("hover", "#94A3B8")]
    )

    # Modern Button Styles (no dotted focus ring, crisp hover states)
    style.configure(
        "Primary.TButton",
        background=COLORS["primary"],
        foreground="#FFFFFF",
        borderwidth=0,
        focuscolor=COLORS["primary"],
        font=FONTS["body_bold"],
        padding=(14, 8),
        relief="flat"
    )
    style.map("Primary.TButton",
        background=[("active", COLORS["primary_hover"]), ("pressed", COLORS["primary_hover"])],
        foreground=[("active", "#FFFFFF")]
    )

    style.configure(
        "Success.TButton",
        background=COLORS["success"],
        foreground="#FFFFFF",
        borderwidth=0,
        focuscolor=COLORS["success"],
        font=FONTS["body_bold"],
        padding=(14, 8),
        relief="flat"
    )
    style.map("Success.TButton",
        background=[("active", COLORS["success_hover"]), ("pressed", COLORS["success_hover"])],
        foreground=[("active", "#FFFFFF")]
    )

    style.configure(
        "Danger.TButton",
        background=COLORS["danger"],
        foreground="#FFFFFF",
        borderwidth=0,
        focuscolor=COLORS["danger"],
        font=FONTS["body_bold"],
        padding=(14, 8),
        relief="flat"
    )
    style.map("Danger.TButton",
        background=[("active", COLORS["danger_hover"]), ("pressed", COLORS["danger_hover"])],
        foreground=[("active", "#FFFFFF")]
    )

    style.configure(
        "Secondary.TButton",
        background=COLORS["secondary"],
        foreground="#FFFFFF",
        borderwidth=0,
        focuscolor=COLORS["secondary"],
        font=FONTS["body_bold"],
        padding=(14, 8),
        relief="flat"
    )
    style.map("Secondary.TButton",
        background=[("active", COLORS["secondary_hover"]), ("pressed", COLORS["secondary_hover"])],
        foreground=[("active", "#FFFFFF")]
    )

    # Treeview (Spacious, clean clinical table)
    style.configure(
        "Treeview",
        background=COLORS["card_bg"],
        foreground=COLORS["text_dark"],
        bordercolor=COLORS["card_border"],
        borderwidth=0,
        rowheight=34,
        fieldbackground=COLORS["card_bg"],
        font=FONTS["body"]
    )
    style.configure(
        "Treeview.Heading",
        background=COLORS["table_header_bg"],
        foreground=COLORS["table_header_fg"],
        borderwidth=0,
        relief="flat",
        font=FONTS["body_bold"],
        padding=(10, 9)
    )
    style.map("Treeview",
        background=[("selected", COLORS["table_selected"])],
        foreground=[("selected", COLORS["text_dark"])]
    )
    style.map("Treeview.Heading",
        background=[("active", COLORS["nav_hover"])]
    )

    # Clean modern Scrollbar
    style.configure(
        "Vertical.TScrollbar",
        background="#CBD5E1",
        troughcolor="#F1F5F9",
        borderwidth=0,
        arrowcolor=COLORS["secondary"]
    )
    style.map("Vertical.TScrollbar", background=[("active", "#94A3B8")])

    # Notebook
    style.configure("TNotebook", background=COLORS["app_bg"], tabmargins=[2, 5, 2, 0])
    style.configure("TNotebook.Tab", background="#E2E8F0", foreground=COLORS["text_dark"], padding=[14, 8], font=FONTS["body_bold"])
    style.map("TNotebook.Tab",
        background=[("selected", COLORS["card_bg"])],
        foreground=[("selected", COLORS["primary"])]
    )

    return style
