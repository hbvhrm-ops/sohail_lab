"""
PDF and Print Generator for Medical Laboratory Management System.
Supports professional Diagnostic Test Reports and Billing Invoices in PDF format (using ReportLab)
and offline HTML-based printable format with auto-print triggers.
"""

import os
import sys
import base64
import webbrowser
from datetime import datetime
from typing import Dict, Any, List, Optional
from database import get_user_data_dir, get_resource_path
from db_manager import DBManager

# Try importing ReportLab
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether, Image as RLImage
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm, cm
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def _get_logo_path() -> Optional[str]:
    """Return absolute path to the bundled lab logo PNG if present."""
    p = get_resource_path(os.path.join("assets", "lab_logo.png"))
    return p if os.path.exists(p) else None


def _get_logo_data_uri() -> str:
    """Return inline base64 data URI for the lab logo so HTML works 100% offline."""
    p = _get_logo_path()
    if not p:
        return ""
    try:
        with open(p, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return ""


def get_output_dir() -> str:
    """Ensure and return a writable output directory for generated documents."""
    output_dir = os.path.join(get_user_data_dir(), "generated_docs")
    os.makedirs(output_dir, exist_ok=True)
    return output_dir


def open_document(file_path: str) -> None:
    """Open document in the default native application/viewer offline."""
    abs_path = os.path.abspath(file_path)
    if sys.platform.startswith('win'):
        try:
            os.startfile(abs_path)
            return
        except Exception:
            pass
    webbrowser.open("file:///" + abs_path.replace("\\", "/"))


# -------------------------------------------------------------
# 1. MEDICAL REPORT GENERATION (REPORTLAB PDF)
# -------------------------------------------------------------

def generate_report_pdf(invoice_id: int) -> str:
    """
    Generate professional diagnostic medical report PDF matching reference format.
    Returns the absolute path to the generated PDF.
    """
    invoice = DBManager.get_invoice_by_id(invoice_id)
    if not invoice:
        raise ValueError(f"Invoice #{invoice_id} not found.")

    settings = DBManager.get_settings()
    results_by_test = DBManager.get_test_results_for_invoice(invoice_id)

    filename = f"Medical_Report_INV_{invoice_id:05d}.pdf"
    filepath = os.path.join(get_output_dir(), filename)

    if not REPORTLAB_AVAILABLE:
        # Fallback to pristine offline HTML report
        return generate_report_html(invoice_id)

    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=8 * mm,
        bottomMargin=8 * mm
    )

    styles = getSampleStyleSheet()

    # Custom styles
    inv_top_style = ParagraphStyle(
        'InvTop',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#1A202C'),
        alignment=2 # Right
    )

    banner_style = ParagraphStyle(
        'BannerText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        textColor=colors.white,
        alignment=1 # Center
    )

    reg_style = ParagraphStyle(
        'RegText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#1A202C'),
        alignment=1
    )

    address_style = ParagraphStyle(
        'AddrText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#2D3748'),
        alignment=1
    )

    report_title_style = ParagraphStyle(
        'ReportHeading',
        parent=styles['Normal'],
        fontName='Times-Italic',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#1A202C'),
        alignment=1
    )

    th_style = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1A202C')
    )

    test_banner_style = ParagraphStyle(
        'SubTH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1A202C'),
        alignment=1
    )

    cell_style = ParagraphStyle(
        'CellRegular',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1A202C')
    )

    cell_bold_style = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1A202C')
    )

    story = []

    lab_name = (settings.get("lab_name") or "SAHIL CLINICAL LABORATORY").strip().upper()
    reg_no = (settings.get("tagline") or "").strip()
    address = (settings.get("address") or "").strip()
    phone = (settings.get("phone") or "").strip()
    footer_note = (settings.get("footer_note") or "").strip()

    # 1. Invoice # at top right
    story.append(Paragraph(f"Invoice #: {invoice['id']}", inv_top_style))
    story.append(Spacer(1, 1 * mm))

    # 2. Lab Logo Header (falls back to dark banner if logo missing)
    logo_path = _get_logo_path()
    if logo_path:
        logo_img = RLImage(logo_path, width=54 * mm, height=17.9 * mm)
        logo_tbl = Table([[logo_img]], colWidths=[182 * mm])
        logo_tbl.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        story.append(logo_tbl)
    else:
        banner_table = Table([[Paragraph(lab_name, banner_style)]], colWidths=[182 * mm])
        banner_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#475569')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(banner_table)
    story.append(Spacer(1, 1.5 * mm))

    # 3. Subtext: Reg NO and Address / Phone
    if reg_no:
        story.append(Paragraph(f"Reg NO: {reg_no}", reg_style))
        story.append(Spacer(1, 1 * mm))
    
    contact_parts = []
    if address:
        contact_parts.append(f"Address: {address}")
    if phone:
        contact_parts.append(f"Phone: {phone}")
    contact_text = " / ".join(contact_parts)
    if contact_text:
        story.append(Paragraph(contact_text, address_style))
        story.append(Spacer(1, 4 * mm))
    else:
        story.append(Spacer(1, 2 * mm))

    # 4. Patient Information Card (2 rows x 3 columns)
    created_at = invoice.get("created_at", "")
    date_str = created_at[:10] if created_at else datetime.now().strftime("%Y-%m-%d")
    time_str = created_at[11:19] if len(created_at) >= 19 else datetime.now().strftime("%H:%M:%S")

    patient_table_data = [
        [
            Paragraph(f"<b>Patient Name:</b>&nbsp;&nbsp;{invoice.get('patient_name', '').upper()}", cell_style),
            Paragraph(f"<b>Sex:</b>&nbsp;&nbsp;{invoice.get('patient_gender', '')}", cell_style),
            Paragraph(f"<b>Mob:</b>&nbsp;&nbsp;{invoice.get('patient_phone', '')}", cell_style)
        ],
        [
            Paragraph(f"<b>Date:</b>&nbsp;&nbsp;{date_str}", cell_style),
            Paragraph(f"<b>Time:</b>&nbsp;&nbsp;{time_str}", cell_style),
            Paragraph(f"<b>Ref By:</b>&nbsp;&nbsp;{invoice.get('doctor_name', 'Self / Walk-in')}", cell_style)
        ]
    ]
    p_table = Table(patient_table_data, colWidths=[76 * mm, 46 * mm, 60 * mm])
    p_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor('#718096')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(p_table)
    story.append(Spacer(1, 4 * mm))

    # 5. Centered "Report" Title (Italic)
    story.append(Paragraph("Report", report_title_style))
    story.append(Spacer(1, 3 * mm))

    # 6. Results Tables (one per test; multi-section tests get split tables)
    th_center_style = ParagraphStyle('THCenter', parent=th_style, alignment=1)
    cell_center_style = ParagraphStyle('CellCenter', parent=cell_style, alignment=1)

    def _make_table_header_row():
        return [
            Paragraph("<b>TEST</b>", th_style),
            Paragraph("<b>RESULTS</b>", th_style),
            Paragraph("<b>UNITS</b>", th_style),
            Paragraph("<b>NORMAL RANGE</b>", th_style)
        ]

    BASE_TABLE_STYLE = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#CBD5E1')),
        ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor('#718096')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]
    COL_WIDTHS = [66 * mm, 46 * mm, 30 * mm, 40 * mm]

    def _emit_custom_2d_table(param, saved_item):
        """Render a 2D matrix table in PDF matching report format."""
        import json
        tbl_name = param.get("name", "TABLE")
        columns = param.get("columns", [])
        rows = param.get("rows", [])
        fixed_columns = param.get("fixed_columns") or (saved_item.get("fixed_columns") if saved_item else []) or []
        fixed_cells = param.get("fixed_cells") or (saved_item.get("fixed_cells") if saved_item else {}) or {}
        col_normal_ranges = param.get("col_normal_ranges") or (saved_item.get("col_normal_ranges") if saved_item else {}) or {}

        table_data = {}
        if saved_item:
            if isinstance(saved_item.get("table_data"), dict):
                table_data = saved_item["table_data"]
            else:
                try:
                    table_data = json.loads(saved_item.get("value", "{}"))
                except Exception:
                    table_data = {}

        if not columns or not rows:
            return

        header_row = [Paragraph(f"<b>{tbl_name}</b>", th_style)]
        for c in columns:
            nr = str(col_normal_ranges.get(c, "")).strip() if isinstance(col_normal_ranges, dict) else ""
            if nr:
                header_row.append(Paragraph(f"<b>{c}</b><br/><font size=6.5 color='#E2E8F0'>{nr}</font>", th_center_style))
            else:
                header_row.append(Paragraph(f"<b>{c}</b>", th_center_style))

        matrix_data = [header_row]
        for r in rows:
            row_cells = [Paragraph(f"<b>{r}</b>", cell_bold_style)]
            r_data = table_data.get(r, {}) if isinstance(table_data, dict) else {}
            for c in columns:
                val = r_data.get(c) if isinstance(r_data, dict) else None
                if val is None or str(val).strip() == "" or str(val).strip() == "-":
                    if isinstance(fixed_cells, dict) and r in fixed_cells and c in fixed_cells[r]:
                        val = fixed_cells[r][c]
                val_str = str(val).strip() if val is not None else "-"
                row_cells.append(Paragraph(val_str or "-", cell_center_style))
            matrix_data.append(row_cells)

        num_cols = len(columns)
        first_col_w = min(56 * mm, 182 * mm * 0.32)
        other_col_w = (182 * mm - first_col_w) / max(1, num_cols)
        col_widths = [first_col_w] + [other_col_w] * num_cols

        tbl = Table(matrix_data, colWidths=col_widths)
        t_style = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#475569')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#F8FAFC')),
            ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor('#718096')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ]
        tbl.setStyle(TableStyle(t_style))
        story.append(tbl)
        story.append(Spacer(1, 4 * mm))

    def _emit_section_table(section_name, rows_data, style_cmds):
        """Build and append a single-section results table to story."""
        tdata = [_make_table_header_row()]
        tstyle = list(BASE_TABLE_STYLE)
        cur_row = 1

        # Section banner row
        if section_name:
            tdata.append([Paragraph(section_name.upper(), test_banner_style), "", "", ""])
            tstyle.append(('SPAN', (0, cur_row), (-1, cur_row)))
            tstyle.append(('BACKGROUND', (0, cur_row), (-1, cur_row), colors.HexColor('#E2E8F0')))
            cur_row += 1

        for row in rows_data:
            tdata.append(row)
            cur_row += 1

        tbl = Table(tdata, colWidths=COL_WIDTHS)
        tbl.setStyle(TableStyle(tstyle))
        story.append(tbl)
        story.append(Spacer(1, 4 * mm))

    for test in invoice.get("tests", []):
        test_id = test["id"]
        test_name = test["name"].upper()
        saved_params = results_by_test.get(test_id, [])
        saved_lookup = {item["name"]: item for item in saved_params}

        all_params = test.get("parameters", [])

        # Check if this test has any section dividers
        has_sections = any(p.get("is_section") or p.get("type") == "section" for p in all_params)

        if has_sections:
            # ---- MULTI-SECTION TEST: emit one table per section + one leading test-name banner ----
            # Opening test name table (spanning banner only, no detail rows)
            intro_data = [_make_table_header_row(),
                          [Paragraph(test_name, test_banner_style), "", "", ""]]
            intro_style = list(BASE_TABLE_STYLE) + [
                ('SPAN', (0, 1), (-1, 1)),
                ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#475569')),
            ]
            intro_para = Paragraph(f"<font color='#FFFFFF'><b>{test_name}</b></font>", test_banner_style)
            intro_data[1][0] = intro_para
            intro_tbl = Table(intro_data, colWidths=COL_WIDTHS)
            intro_tbl.setStyle(TableStyle(intro_style))
            story.append(intro_tbl)
            story.append(Spacer(1, 2 * mm))

            # Split parameters by section
            sections = []
            current_section = None
            current_rows = []
            for p in all_params:
                if p.get("is_section") or p.get("type") == "section":
                    if current_section is not None or current_rows:
                        sections.append((current_section, current_rows))
                    current_section = p.get("name", "Section")
                    current_rows = []
                elif p.get("is_table") or p.get("type") == "table":
                    current_rows.append(("table", p))
                else:
                    p_name = p.get("name", "")
                    unit = p.get("unit", "") or ""
                    ref = p.get("ref_range", "") or ""
                    if saved_lookup:
                        item = saved_lookup.get(p_name, {})
                        val = str(item.get("value", "")).strip() if item else "-"
                        unit = item.get("unit", unit) or unit
                        ref = item.get("ref_range", ref) or ref
                        row = [
                            Paragraph(p_name, cell_style),
                            Paragraph(val, cell_bold_style),
                            Paragraph(unit, cell_style),
                            Paragraph(ref, cell_style)
                        ]
                    else:
                        row = [
                            Paragraph(p_name, cell_style),
                            Paragraph("-", cell_style),
                            Paragraph(unit, cell_style),
                            Paragraph(ref, cell_style)
                        ]
                    current_rows.append(("regular", row))
            # Flush last section
            if current_section is not None or current_rows:
                sections.append((current_section, current_rows))

            for sec_name, sec_items in sections:
                if not sec_items:
                    continue
                reg_items = [item[1] for item in sec_items if item[0] == "regular"]
                tbl_items = [item[1] for item in sec_items if item[0] == "table"]
                if reg_items:
                    _emit_section_table(sec_name, reg_items, BASE_TABLE_STYLE)
                for tbl_p in tbl_items:
                    _emit_custom_2d_table(tbl_p, saved_lookup.get(tbl_p.get("name")))

        else:
            # ---- SINGLE-TABLE (no sections) ----
            table_params = [p for p in all_params if p.get("is_table") or p.get("type") == "table"]
            regular_params = [p for p in all_params if not (p.get("is_table") or p.get("type") == "table")]

            if regular_params or not table_params:
                table_data = [_make_table_header_row()]
                table_styles = list(BASE_TABLE_STYLE)
                cur_row = 1

                # Test name sub-header
                table_data.append([Paragraph(test_name, test_banner_style), "", "", ""])
                table_styles.append(('SPAN', (0, cur_row), (-1, cur_row)))
                table_styles.append(('BACKGROUND', (0, cur_row), (-1, cur_row), colors.HexColor('#E2E8F0')))
                cur_row += 1

                if not saved_params:
                    params = regular_params or all_params
                    if params:
                        for p in params:
                            p_name = p.get("name", "")
                            unit = p.get("unit", "") or ""
                            ref = p.get("ref_range", "") or ""
                            table_data.append([
                                Paragraph(p_name, cell_style),
                                Paragraph("-", cell_style),
                                Paragraph(unit, cell_style),
                                Paragraph(ref, cell_style)
                            ])
                            cur_row += 1
                    else:
                        table_data.append([Paragraph("Pending examination results", cell_style), "", "", ""])
                        table_styles.append(('SPAN', (0, cur_row), (-1, cur_row)))
                        cur_row += 1
                else:
                    for item in saved_params:
                        if item.get("is_section") or item.get("type") == "section" or item.get("is_table") or item.get("type") == "table":
                            continue
                        p_name = item.get("name", "")
                        val = str(item.get("value", "")).strip()
                        unit = item.get("unit", "") or ""
                        ref = item.get("ref_range", "") or ""
                        table_data.append([
                            Paragraph(p_name, cell_style),
                            Paragraph(val, cell_bold_style),
                            Paragraph(unit, cell_style),
                            Paragraph(ref, cell_style)
                        ])
                        cur_row += 1

                res_table = Table(table_data, colWidths=COL_WIDTHS)
                res_table.setStyle(TableStyle(table_styles))
                story.append(res_table)
                story.append(Spacer(1, 4 * mm))

            # Emit 2D Matrix Tables
            for tbl_p in table_params:
                _emit_custom_2d_table(tbl_p, saved_lookup.get(tbl_p.get("name")))

    # 7. Signature & Footer Note
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("Signature: __________________________", cell_style))
    if footer_note:
        story.append(Spacer(1, 4 * mm))
        story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor('#718096'), spaceBefore=2, spaceAfter=4))
        story.append(Paragraph(f"<font size=7.5 color='#475569'>{footer_note}</font>", ParagraphStyle('Foot', parent=styles['Normal'], alignment=1)))

    doc.build(story)
    return filepath


# -------------------------------------------------------------
# 2. INVOICE GENERATION (REPORTLAB PDF)
# -------------------------------------------------------------

def _number_to_words(num: float) -> str:
    """Convert non-negative amount into English words (e.g. 150 -> 'One Hundred and Fifty only')."""
    try:
        n = int(round(float(num)))
    except Exception:
        return "Zero only"
    if n <= 0:
        return "Zero only"

    ones = [
        "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen"
    ]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def _under_thousand(x: int) -> str:
        parts = []
        if x >= 100:
            parts.append(ones[x // 100] + " Hundred")
            x %= 100
            if x > 0:
                parts.append("and")
        if x >= 20:
            t = tens[x // 10]
            o = ones[x % 10]
            parts.append(f"{t} {o}".strip())
        elif x > 0:
            parts.append(ones[x])
        return " ".join(parts)

    scales = [(1000000, "Million"), (1000, "Thousand"), (1, "")]
    words = []
    rem = n
    for div, label in scales:
        if rem >= div:
            chunk = rem // div
            rem %= div
            chunk_str = _under_thousand(chunk)
            if label:
                words.append(f"{chunk_str} {label}")
            else:
                words.append(chunk_str)
    return " ".join(words) + " only"


def generate_invoice_pdf(invoice_id: int, paper_size: str = "A4") -> str:
    """
    Generate compact side-by-side billing receipt / invoice PDF (1/3 A4 height per patient:
    Left = Patient Copy, Right = Lab Record) so 3 patients (6 slips) fit on 1 A4 page.
    """
    invoice = DBManager.get_invoice_by_id(invoice_id)
    if not invoice:
        raise ValueError(f"Invoice #{invoice_id} not found.")

    settings = DBManager.get_settings()
    filename = f"Invoice_INV_{invoice_id:05d}.pdf"
    filepath = os.path.join(get_output_dir(), filename)

    if not REPORTLAB_AVAILABLE:
        return generate_invoice_html(invoice_id, paper_size)

    currency = settings.get("currency", "PKR")
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        rightMargin=6 * mm,
        leftMargin=6 * mm,
        topMargin=6 * mm,
        bottomMargin=6 * mm
    )

    styles = getSampleStyleSheet()
    hdr_title = ParagraphStyle('SlipTitle', parent=styles['Normal'], fontName='Times-Bold', fontSize=11, leading=13, alignment=1)
    hdr_sub = ParagraphStyle('SlipSub', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=9.5, alignment=1)
    copy_lbl_style = ParagraphStyle('CopyTag', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=6.5, leading=8, alignment=2, textColor=colors.HexColor('#334155'))
    cell_s = ParagraphStyle('SlipCell', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=9.5)
    cell_b = ParagraphStyle('SlipCellB', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, leading=9.5)
    cell_c = ParagraphStyle('SlipCellC', parent=styles['Normal'], fontName='Helvetica', fontSize=7.5, leading=9.5, alignment=1)
    cell_cb = ParagraphStyle('SlipCellCB', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, alignment=1)
    cell_r = ParagraphStyle('SlipCellR', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, alignment=2)

    lab_name = (settings.get("lab_name") or "Sahil Clinical Laboratory").strip()
    tagline = (settings.get("tagline") or "").strip()
    address = (settings.get("address") or "").strip()
    phone = (settings.get("phone") or "").strip()

    created_raw = invoice.get("created_at", "")
    try:
        dt_obj = datetime.strptime(created_raw[:19], "%Y-%m-%d %H:%M:%S")
        date_str = dt_obj.strftime("%d %b, %Y")
        time_str = dt_obj.strftime("%I:%M %p")
    except Exception:
        date_str = created_raw[:10] or datetime.now().strftime("%d %b, %Y")
        time_str = created_raw[11:16] or datetime.now().strftime("%I:%M %p")

    total_amount = float(invoice.get("total_amount", 0.0))
    discount = float(invoice.get("discount", 0.0))
    net_payable = max(0.0, total_amount - discount)
    tests_str = " | ".join(t.get("name", "") for t in invoice.get("tests", [])) or "General Investigation"
    words_str = _number_to_words(net_payable)

    def _build_single_slip(copy_label: str) -> Table:
        slip_w = 94 * mm
        sub_lines = []
        if tagline:
            sub_lines.append(f"Reg No: {tagline}")
        if address:
            sub_lines.append(f"Address: {address}")
        if phone:
            sub_lines.append(f"Phone: {phone}")

        meta_tbl = Table([
            [Paragraph("Date", cell_s), Paragraph(date_str, cell_s)],
            [Paragraph("Time", cell_s), Paragraph(time_str, cell_s)],
            [Paragraph("Operator", cell_s), Paragraph("Admin", cell_s)],
            [Paragraph("Invoice #", cell_s), Paragraph(str(invoice["id"]), cell_s)],
        ], colWidths=[18 * mm, 32 * mm])
        meta_tbl.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 1.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]))

        logo_path = _get_logo_path()
        if logo_path:
            emblem_cell = RLImage(logo_path, width=39 * mm, height=12.9 * mm)
        else:
            emblem_cell = Paragraph(f"<b>{lab_name.upper()}</b>", ParagraphStyle('Emb', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=6.5, leading=8, alignment=1))

        emblem_row = Table([
            [emblem_cell, meta_tbl]
        ], colWidths=[42 * mm, 50 * mm])
        emblem_row.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 0), (0, 0), 'CENTER'),
            ('LEFTPADDING', (0, 0), (0, 0), 0),
            ('RIGHTPADDING', (0, 0), (0, 0), 2),
        ]))

        pat_tbl = Table([
            [Paragraph("<b>Patient</b>", cell_b), Paragraph("<b>Sex</b>", cell_b)],
            [Paragraph(invoice.get("patient_name", "").upper(), cell_s), Paragraph(invoice.get("patient_gender", "-"), cell_s)],
        ], colWidths=[64 * mm, 28 * mm])
        pat_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#D1D5DB')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ]))

        inv_tbl = Table([
            [Paragraph("<b>Investigations</b>", cell_cb)],
            [Paragraph(tests_str, cell_s)],
        ], colWidths=[92 * mm])
        inv_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#D1D5DB')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ]))

        tot_tbl = Table([
            [Paragraph("<b>Net Total</b>", cell_b), Paragraph(f"<b>{currency}: {net_payable:.0f}</b>", cell_r)],
            [Paragraph(words_str, cell_c), ""],
        ], colWidths=[60 * mm, 32 * mm])
        tot_tbl.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#D1D5DB')),
            ('SPAN', (0, 1), (1, 1)),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]))

        rows_list = [
            [Paragraph(copy_label, copy_lbl_style)],
            [Paragraph(lab_name, hdr_title)],
            [Paragraph("<br/>".join(sub_lines), hdr_sub)],
            [Spacer(1, 1.5 * mm)],
            [emblem_row],
            [Spacer(1, 1.5 * mm)],
            [pat_tbl],
            [Spacer(1, 1.5 * mm)],
            [inv_tbl],
            [Spacer(1, 1.5 * mm)],
            [tot_tbl],
        ]
        wrapper = Table(rows_list, colWidths=[slip_w])
        wrapper.setStyle(TableStyle([
            ('TOPPADDING', (0, 0), (-1, -1), 0.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 1),
            ('RIGHTPADDING', (0, 0), (-1, -1), 1),
        ]))
        return wrapper

    pair_tbl = Table([
        [_build_single_slip("PATIENT COPY"), "", _build_single_slip("LAB RECORD")]
    ], colWidths=[96 * mm, 6 * mm, 96 * mm])
    pair_tbl.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LINEBEFORE', (1, 0), (1, 0), 0.6, colors.HexColor('#94A3B8')),
    ]))

    doc.build([pair_tbl])
    return filepath


# -------------------------------------------------------------
# 3. COMPREHENSIVE OFFLINE HTML REPORT & INVOICE FALLBACKS
# -------------------------------------------------------------

def generate_report_html(invoice_id: int) -> str:
    """Offline HTML medical report exactly matching reference format."""
    invoice = DBManager.get_invoice_by_id(invoice_id)
    if not invoice:
        raise ValueError(f"Invoice #{invoice_id} not found.")

    settings = DBManager.get_settings()
    results_by_test = DBManager.get_test_results_for_invoice(invoice_id)

    filename = f"Medical_Report_INV_{invoice_id:05d}.html"
    filepath = os.path.join(get_output_dir(), filename)

    created_at = invoice.get("created_at", "")
    date_str = created_at[:10] if created_at else datetime.now().strftime("%Y-%m-%d")
    time_str = created_at[11:19] if len(created_at) >= 19 else datetime.now().strftime("%H:%M:%S")

    lab_name = (settings.get("lab_name") or "SAHIL CLINICAL LABORATORY").strip().upper()
    reg_no = (settings.get("tagline") or "").strip()
    address = (settings.get("address") or "").strip()
    phone = (settings.get("phone") or "").strip()
    footer_note = (settings.get("footer_note") or "").strip()

    def _render_custom_2d_table_html(param, saved_item):
        """Render a 2D matrix table in HTML matching diagnostic report format."""
        import json
        tbl_name = param.get("name", "TABLE")
        columns = param.get("columns", [])
        rows = param.get("rows", [])
        fixed_columns = param.get("fixed_columns") or (saved_item.get("fixed_columns") if saved_item else []) or []
        fixed_cells = param.get("fixed_cells") or (saved_item.get("fixed_cells") if saved_item else {}) or {}
        col_normal_ranges = param.get("col_normal_ranges") or (saved_item.get("col_normal_ranges") if saved_item else {}) or {}

        table_data = {}
        if saved_item:
            if isinstance(saved_item.get("table_data"), dict):
                table_data = saved_item["table_data"]
            else:
                try:
                    table_data = json.loads(saved_item.get("value", "{}"))
                except Exception:
                    table_data = {}

        if not columns or not rows:
            return ""

        th_parts = []
        for c in columns:
            nr = str(col_normal_ranges.get(c, "")).strip() if isinstance(col_normal_ranges, dict) else ""
            nr_html = f'<div style="font-size:9.5px; font-weight:normal; color:#e2e8f0; margin-top:2px;">{nr}</div>' if nr else ''
            th_parts.append(f'<th style="padding:6px 8px; border:1px solid #334155; text-align:center; font-size:11px; letter-spacing:0.4px;"><div>{c}</div>{nr_html}</th>')
        th_cols = "".join(th_parts)

        tbody_rows = ""
        for r in rows:
            r_data = table_data.get(r, {}) if isinstance(table_data, dict) else {}
            cells_html = ""
            for c in columns:
                val = r_data.get(c) if isinstance(r_data, dict) else None
                if val is None or str(val).strip() == "" or str(val).strip() == "-":
                    if isinstance(fixed_cells, dict) and r in fixed_cells and c in fixed_cells[r]:
                        val = fixed_cells[r][c]
                val_str = str(val).strip() if val is not None else "-"
                is_fixed = (c in fixed_columns) or (isinstance(fixed_cells, dict) and r in fixed_cells and c in fixed_cells[r])
                if is_fixed:
                    cell_style = "padding:6px 8px; border:1px solid #cbd5e1; text-align:center; font-size:11px; font-weight:600; color:#0369a1; background:#f8fafc;"
                else:
                    cell_style = "padding:6px 8px; border:1px solid #cbd5e1; text-align:center; font-size:11px; font-weight:600; color:#0f172a;"
                cells_html += f'<td class="cell-value" style="{cell_style}">{val_str or "-"}</td>'
            tbody_rows += f"""
            <tr>
                <td class="row-header" style="padding:6px 8px; border:1px solid #cbd5e1; font-weight:bold; font-size:11px; background:#f8fafc; color:#1e293b;">{r}</td>
                {cells_html}
            </tr>
            """

        return f"""
        <div style="margin: 8px 0 14px 0;">
            <table class="report-matrix-table" style="width:100%; border-collapse:collapse; margin-bottom:4px; font-size:11px; border:1px solid #718096;">
                <thead>
                    <tr style="background:#475569; color:#ffffff;">
                        <th class="col-0" style="padding:6px 8px; border:1px solid #334155; text-align:left; font-size:11px; width:28%;">{tbl_name.upper()}</th>
                        {th_cols}
                    </tr>
                </thead>
                <tbody>
                    {tbody_rows}
                </tbody>
            </table>
        </div>
        """

    # Build results HTML: multi-section tests get split into separate tables
    def _build_test_html(test, saved_params):
        test_name = test["name"].upper()
        all_params = test.get("parameters", [])
        saved_lookup = {item["name"]: item for item in saved_params}
        has_sections = any(p.get("is_section") or p.get("type") == "section" for p in all_params)

        TABLE_HEADER = """
        <table class="results-table">
          <thead>
            <tr>
              <th style="width:35%">TEST</th>
              <th style="width:20%">RESULTS</th>
              <th style="width:15%">UNITS</th>
              <th style="width:30%">NORMAL RANGE</th>
            </tr>
          </thead>
          <tbody>
        """
        TABLE_FOOTER = "  </tbody></table>\n"

        if has_sections:
            # Outer banner for the test name
            html = f"""
            <table class="results-table" style="margin-bottom:4px;">
              <thead><tr><th colspan="4">{test_name}</th></tr></thead>
            </table>
            """
            # Split by sections
            sections = []
            cur_sec = None
            cur_rows = []
            for p in all_params:
                if p.get("is_section") or p.get("type") == "section":
                    if cur_sec is not None or cur_rows:
                        sections.append((cur_sec, cur_rows))
                    cur_sec = p.get("name", "SECTION")
                    cur_rows = []
                elif p.get("is_table") or p.get("type") == "table":
                    cur_rows.append(("table", p))
                else:
                    cur_rows.append(("regular", p))
            if cur_sec is not None or cur_rows:
                sections.append((cur_sec, cur_rows))

            for sec_name, items in sections:
                if not items:
                    continue
                reg_params = [item[1] for item in items if item[0] == "regular"]
                tbl_params = [item[1] for item in items if item[0] == "table"]

                if reg_params:
                    html += TABLE_HEADER
                    if sec_name:
                        html += f'<tr class="test-header-row"><td colspan="4">{sec_name.upper()}</td></tr>\n'
                    for p in reg_params:
                        p_name = p.get("name", "")
                        unit = p.get("unit", "") or ""
                        ref = p.get("ref_range", "") or ""
                        if saved_lookup:
                            item = saved_lookup.get(p_name, {})
                            val = str(item.get("value", "")).strip() if item else "-"
                            unit = item.get("unit", unit) or unit
                            ref = item.get("ref_range", ref) or ref
                        else:
                            val = "-"
                        html += f"""<tr>
                            <td class="param-name">{p_name}</td>
                            <td class="param-val">{val}</td>
                            <td class="param-unit">{unit}</td>
                            <td class="param-ref">{ref}</td>
                        </tr>\n"""
                    html += TABLE_FOOTER

                for tbl_p in tbl_params:
                    html += _render_custom_2d_table_html(tbl_p, saved_lookup.get(tbl_p.get("name")))

            return html
        else:
            table_params = [p for p in all_params if p.get("is_table") or p.get("type") == "table"]
            regular_params = [p for p in all_params if not (p.get("is_table") or p.get("type") == "table")]

            html = ""
            if regular_params or not table_params:
                html += TABLE_HEADER
                html += f'<tr class="test-header-row"><td colspan="4">{test_name}</td></tr>\n'
                if not saved_params:
                    params = regular_params or all_params
                    if params:
                        for p in params:
                            p_name = p.get("name", "")
                            unit = p.get("unit", "") or ""
                            ref = p.get("ref_range", "") or ""
                            html += f"""<tr>
                                <td class="param-name">{p_name}</td>
                                <td class="param-val">-</td>
                                <td class="param-unit">{unit}</td>
                                <td class="param-ref">{ref}</td>
                            </tr>\n"""
                    else:
                        html += '<tr><td colspan="4" style="text-align:center;padding:10px;color:#718096;font-style:italic;">Pending examination entry</td></tr>\n'
                else:
                    for item in saved_params:
                        if item.get("is_section") or item.get("type") == "section" or item.get("is_table") or item.get("type") == "table":
                            continue
                        p_name = item.get("name", "")
                        val = str(item.get("value", "")).strip()
                        unit = item.get("unit", "") or ""
                        ref = item.get("ref_range", "") or ""
                        html += f"""<tr>
                            <td class="param-name">{p_name}</td>
                            <td class="param-val">{val}</td>
                            <td class="param-unit">{unit}</td>
                            <td class="param-ref">{ref}</td>
                        </tr>\n"""
                html += TABLE_FOOTER

            # Emit 2D Matrix Tables
            for tbl_p in table_params:
                html += _render_custom_2d_table_html(tbl_p, saved_lookup.get(tbl_p.get("name")))

            return html

    table_rows = ""
    for test in invoice.get("tests", []):
        test_id = test["id"]
        saved_params = results_by_test.get(test_id, [])
        table_rows += _build_test_html(test, saved_params)


    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Diagnostic Report - INV-{invoice['id']:05d}</title>
<style>
    @page {{
        size: A4 portrait;
        margin: 7mm 10mm;
    }}
    * {{
        box-sizing: border-box;
    }}
    body {{
        font-family: Arial, Helvetica, sans-serif;
        color: #1a202c;
        margin: 0;
        padding: 20px 25px;
        background: #fff;
    }}
    .no-print {{
        position: fixed;
        top: 15px;
        right: 15px;
        z-index: 999;
    }}
    .btn-print {{
        background: #2d3748;
        color: #fff;
        border: none;
        padding: 9px 18px;
        font-size: 13px;
        border-radius: 4px;
        cursor: pointer;
        font-weight: bold;
        box-shadow: 0 2px 4px rgba(0,0,0,0.15);
    }}
    .invoice-top {{
        text-align: right;
        font-size: 13px;
        font-weight: 500;
        margin-bottom: 4px;
        color: #1a202c;
    }}
    .lab-banner {{
        background: #475569;
        color: #ffffff;
        text-align: center;
        font-size: 21px;
        font-weight: 800;
        letter-spacing: 1.5px;
        padding: 8px 10px;
        border-radius: 2px;
        text-transform: uppercase;
    }}
    .lab-subtext {{
        text-align: center;
        margin-top: 6px;
        margin-bottom: 14px;
        line-height: 1.45;
    }}
    .lab-subtext .reg {{
        font-size: 12.5px;
        font-weight: bold;
        color: #1a202c;
    }}
    .lab-subtext .contact {{
        font-size: 12px;
        color: #2d3748;
    }}
    .patient-table {{
        width: 100%;
        border-collapse: collapse;
        border: 1px solid #718096;
        margin-bottom: 12px;
    }}
    .patient-table td {{
        border: 1px solid #cbd5e1;
        padding: 5px 10px;
        font-size: 12.5px;
        color: #1a202c;
    }}
    .patient-table td strong {{
        color: #000;
        font-weight: 600;
    }}
    .report-heading {{
        text-align: center;
        font-family: "Times New Roman", Times, Georgia, serif;
        font-size: 24px;
        font-style: italic;
        margin: 10px 0 12px 0;
        color: #1a202c;
    }}
    .results-table {{
        width: 100%;
        border-collapse: collapse;
        border: 1px solid #718096;
        margin-bottom: 30px;
    }}
    .results-table th {{
        background: #cbd5e1;
        color: #1a202c;
        font-size: 12px;
        font-weight: bold;
        padding: 6px 10px;
        border: 1px solid #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        text-align: left;
    }}
    .results-table td {{
        border: 1px solid #cbd5e1;
        padding: 5px 10px;
        font-size: 12.5px;
        color: #1a202c;
    }}
    .results-table tr.test-header-row td {{
        background: #e2e8f0;
        font-weight: bold;
        text-align: center;
        font-size: 12px;
        padding: 6px;
        border: 1px solid #94a3b8;
        letter-spacing: 0.8px;
    }}
    .param-name {{
        width: 36%;
        font-weight: 500;
    }}
    .param-val {{
        width: 26%;
        font-weight: 600;
    }}
    .param-unit {{
        width: 16%;
        color: #334155;
    }}
    .param-ref {{
        width: 22%;
        color: #334155;
    }}
    .report-matrix-table {{
        width: 100%;
        border-collapse: collapse;
        border: 1px solid #718096;
        margin-bottom: 22px;
    }}
    .report-matrix-table th {{
        background: #475569;
        color: #ffffff;
        font-size: 11px;
        font-weight: bold;
        padding: 6px 8px;
        border: 1px solid #334155;
        text-align: center;
        letter-spacing: 0.5px;
    }}
    .report-matrix-table th.col-0 {{
        text-align: left;
        background: #334155;
    }}
    .report-matrix-table td {{
        border: 1px solid #cbd5e1;
        padding: 5px 8px;
        font-size: 11px;
        color: #1a202c;
    }}
    .report-matrix-table td.row-header {{
        font-weight: bold;
        background: #f8fafc;
        color: #1e293b;
        text-align: left;
    }}
    .report-matrix-table td.cell-value {{
        text-align: center;
        font-weight: 600;
        color: #0f172a;
    }}
    .signature-area {{
        margin-top: 50px;
        font-size: 13px;
        color: #1a202c;
    }}
    .signature-line {{
        display: inline-block;
        width: 260px;
        border-bottom: 1px solid #1a202c;
        margin-left: 6px;
    }}
    .footer-divider {{
        border: none;
        border-top: 1px solid #718096;
        margin: 25px 0 8px 0;
    }}
    .footer-credit {{
        text-align: center;
        font-size: 11px;
        color: #475569;
        font-weight: 500;
    }}
    @media print {{
        .no-print {{ display: none !important; }}
        html, body {{
            padding: 0 !important;
            margin: 0 !important;
            height: auto !important;
        }}
        .report-page-wrap {{
            width: 100%;
            page-break-inside: avoid;
            break-inside: avoid;
        }}
        .report-logo-img {{ max-height: 56px; }}
        .lab-banner {{ font-size: 18px; padding: 6px 8px; }}
        .lab-subtext {{ margin-top: 4px; margin-bottom: 8px; line-height: 1.3; }}
        .patient-table {{ margin-bottom: 8px; }}
        .patient-table td {{ padding: 4px 8px; font-size: 11.5px; }}
        .report-heading {{ font-size: 20px; margin: 6px 0 8px 0; }}
        .results-table {{ margin-bottom: 12px; }}
        .results-table th {{ padding: 4px 8px; font-size: 11px; }}
        .results-table td {{ padding: 3.5px 8px; font-size: 11.5px; }}
        .report-matrix-table {{ margin-bottom: 10px; }}
        .report-matrix-table th, .report-matrix-table td {{ padding: 4px 6px; font-size: 10.5px; }}
        .signature-area {{ margin-top: 20px; font-size: 12px; }}
        .footer-divider {{ margin: 10px 0 5px 0; }}
    }}
</style>
</head>
<body>
<div class="no-print">
    <button class="btn-print" onclick="printSinglePage()">Print / Save PDF</button>
</div>

<div class="report-page-wrap" id="report-page-wrap">
<div class="invoice-top">
    Invoice #: {invoice['id']}
</div>

{(f'<div style="text-align:center; margin-bottom:6px;"><img src="{_get_logo_data_uri()}" alt="{lab_name}" class="report-logo-img" style="max-height:70px; width:auto;"></div>' if _get_logo_data_uri() else f'<div class="lab-banner">{lab_name}</div>')}

<div class="lab-subtext">
    {f'<div class="reg">Reg NO: {reg_no}</div>' if reg_no else ''}
    <div class="contact">Address: {address}{f" / Phone: {phone}" if phone else ""}</div>
</div>

<table class="patient-table">
    <tr>
        <td style="width: 42%;"><strong>Patient Name:</strong>&nbsp;&nbsp;{invoice.get('patient_name', '').upper()}</td>
        <td style="width: 26%;"><strong>Sex:</strong>&nbsp;&nbsp;{invoice.get('patient_gender', '')}</td>
        <td style="width: 32%;"><strong>Mob:</strong>&nbsp;&nbsp;{invoice.get('patient_phone', '')}</td>
    </tr>
    <tr>
        <td><strong>Date:</strong>&nbsp;&nbsp;{date_str}</td>
        <td><strong>Time:</strong>&nbsp;&nbsp;{time_str}</td>
        <td><strong>Ref By:</strong>&nbsp;&nbsp;{invoice.get('doctor_name', 'Self / Walk-in')}</td>
    </tr>
</table>

<div class="report-heading">Report</div>

{table_rows}

<div class="signature-area">
    Signature: <span class="signature-line"></span>
</div>

{f'<hr class="footer-divider"><div class="footer-credit">{footer_note}</div>' if footer_note else ''}
</div>

<script>
function fitReportToOnePage() {{
    const wrap = document.getElementById('report-page-wrap');
    if (!wrap) return;
    wrap.style.zoom = '1';
    // A4 portrait printable height at 96 DPI with 7mm top/bottom margins: (297 - 14) * 96 / 25.4 ≈ 1069px
    const maxPrintHeight = 1045;
    const actualHeight = wrap.scrollHeight;
    if (actualHeight > maxPrintHeight) {{
        const scale = Math.max(0.55, (maxPrintHeight / actualHeight) * 0.98);
        wrap.style.zoom = scale.toFixed(4);
    }}
}}
function resetReportZoom() {{
    const wrap = document.getElementById('report-page-wrap');
    if (wrap) wrap.style.zoom = '1';
}}
function printSinglePage() {{
    fitReportToOnePage();
    window.print();
}}
window.addEventListener('beforeprint', fitReportToOnePage);
window.addEventListener('afterprint', resetReportZoom);
</script>
</body>
</html>
"""

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
    return filepath


def _render_invoice_pair_html(invoice: Dict[str, Any], settings: Dict[str, str], currency: str) -> str:
    """Render one patient row containing 2 side-by-side slips (Patient Copy + Lab Record), sized to 1/3 A4 height."""
    total_amount = float(invoice.get("total_amount", 0.0))
    discount = float(invoice.get("discount", 0.0))
    net_payable = max(0.0, total_amount - discount)

    lab_name = (settings.get("lab_name") or "Sahil Clinical Laboratory").strip()
    tagline = (settings.get("tagline") or "").strip()
    address = (settings.get("address") or "").strip()
    phone = (settings.get("phone") or "").strip()

    created_raw = invoice.get("created_at", "")
    try:
        dt_obj = datetime.strptime(created_raw[:19], "%Y-%m-%d %H:%M:%S")
        date_str = dt_obj.strftime("%d %b, %Y")
        time_str = dt_obj.strftime("%I:%M %p")
    except Exception:
        date_str = created_raw[:10] or datetime.now().strftime("%d %b, %Y")
        time_str = created_raw[11:16] or datetime.now().strftime("%I:%M %p")

    patient_name = invoice.get("patient_name", "").upper()
    patient_gender = invoice.get("patient_gender", "-")
    tests_str = " | ".join(t.get("name", "Test") for t in invoice.get("tests", [])) or "General Investigation"
    words_str = _number_to_words(net_payable)

    sub_lines = []
    if tagline:
        sub_lines.append(f"<div>Reg No: {tagline}</div>")
    if address:
        sub_lines.append(f"<div>Address: {address}</div>")
    if phone:
        sub_lines.append(f"<div>Phone: {phone}</div>")
    sub_html = "".join(sub_lines)

    logo_uri = _get_logo_data_uri()
    if logo_uri:
        emblem_html = f'<img src="{logo_uri}" alt="{lab_name}" class="inv-logo-img">'
    else:
        emblem_html = f'<div class="emblem-txt">{lab_name.upper()}</div>'

    def _slip(copy_label: str) -> str:
        return f"""
        <div class="slip">
            <div class="copy-tag">{copy_label}</div>
            <div class="slip-top-hdr">
                <div class="lab-title">{lab_name}</div>
                <div class="lab-sub">{sub_html}</div>
            </div>

            <div class="mid-row">
                <div class="emblem-box">
                    {emblem_html}
                </div>
                <table class="meta-tbl">
                    <tr><td class="m-lbl">Date</td><td class="m-val">{date_str}</td></tr>
                    <tr><td class="m-lbl">Time</td><td class="m-val">{time_str}</td></tr>
                    <tr><td class="m-lbl">Operator</td><td class="m-val">Admin</td></tr>
                    <tr><td class="m-lbl">Invoice #</td><td class="m-val">{invoice['id']}</td></tr>
                </table>
            </div>

            <table class="box-tbl">
                <tr class="gray-hdr"><th style="width:70%; text-align:left;">Patient</th><th style="width:30%; text-align:left;">Sex</th></tr>
                <tr><td>{patient_name}</td><td>{patient_gender}</td></tr>
            </table>

            <table class="box-tbl">
                <tr class="gray-hdr"><th style="text-align:center;">Investigations</th></tr>
                <tr><td class="inv-cell">{tests_str}</td></tr>
            </table>

            <table class="box-tbl">
                <tr class="gray-hdr">
                    <th style="width:65%; text-align:left;">Net Total</th>
                    <th style="width:35%; text-align:right;">{currency}: {net_payable:.0f}</th>
                </tr>
                <tr><td colspan="2" style="text-align:center; font-weight:600;">{words_str}</td></tr>
            </table>
        </div>
        """

    return f"""
    <div class="invoice-pair-row">
        {_slip("PATIENT COPY")}
        <div class="cut-col"><div class="cut-line"></div></div>
        {_slip("LAB RECORD")}
    </div>
    """


def _wrap_invoices_document(title: str, pages_html: str, is_thermal: bool = False) -> str:
    if is_thermal:
        page_css = "@page { size: 80mm auto; margin: 3mm; } body { max-width: 80mm; margin: 0 auto; padding: 4px; } .invoice-pair-row { flex-direction: column; height: auto !important; } .cut-col { width: 100%; height: 10px; border-top: 1px dashed #94a3b8; margin: 6px 0; } .cut-line { display: none; }"
    else:
        page_css = "@page { size: A4 portrait; margin: 5mm 6mm; } body { max-width: 198mm; margin: 0 auto; padding: 6px; background: #f1f5f9; }"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
    * {{ box-sizing: border-box; }}
    body {{ font-family: Arial, Helvetica, sans-serif; color: #0f172a; }}
    {page_css}
    .no-print {{ position: fixed; top: 8px; right: 12px; z-index: 999; }}
    .btn-print {{ background: #0f2c59; color: #fff; border: none; padding: 7px 14px; font-size: 12px; border-radius: 4px; cursor: pointer; font-weight: bold; }}
    .page-sheet {{ background: #fff; padding: 2px; margin-bottom: 10px; }}
    .page-break {{ page-break-after: always; }}
    .invoice-pair-row {{
        display: flex;
        flex-direction: row;
        justify-content: space-between;
        align-items: stretch;
        width: 100%;
        height: 91mm;
        padding: 2mm 0;
        border-bottom: 1px dashed #cbd5e1;
        page-break-inside: avoid;
        break-inside: avoid;
    }}
    .invoice-pair-row:last-child {{ border-bottom: none; }}
    .slip {{
        width: 49%;
        position: relative;
        padding: 3px 5px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}
    .cut-col {{ width: 2%; position: relative; }}
    .cut-line {{ position: absolute; top: 0; bottom: 0; left: 50%; border-left: 1px dashed #94a3b8; }}
    .copy-tag {{ position: absolute; top: 2px; right: 4px; font-size: 7.5px; font-weight: 700; color: #475569; letter-spacing: 0.4px; }}
    .slip-top-hdr {{ text-align: center; line-height: 1.25; margin-bottom: 3px; }}
    .lab-title {{ font-family: Georgia, "Times New Roman", serif; font-size: 13.5px; font-weight: 700; color: #000; }}
    .lab-sub {{ font-size: 8.5px; color: #1e293b; }}
    .mid-row {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 3px; }}
    .emblem-box {{ width: 42%; display: flex; align-items: center; justify-content: center; gap: 4px; }}
    .inv-logo-img {{ max-width: 100%; max-height: 44px; width: auto; height: auto; object-fit: contain; }}
    .emblem-txt {{ font-size: 6.5px; font-weight: 700; color: #334155; line-height: 1.15; max-width: 68px; }}
    .meta-tbl {{ width: 58%; border-collapse: collapse; font-size: 8.5px; }}
    .meta-tbl td {{ border: 1px solid #334155; padding: 1.5px 5px; }}
    .meta-tbl .m-lbl {{ width: 44%; }}
    .box-tbl {{ width: 100%; border-collapse: collapse; font-size: 9px; margin-bottom: 3px; }}
    .box-tbl th, .box-tbl td {{ border: 1px solid #334155; padding: 2.5px 5px; }}
    .box-tbl .gray-hdr th {{ background: #d1d5db; color: #000; font-weight: 700; }}
    .box-tbl .inv-cell {{ font-size: 8.8px; line-height: 1.25; }}
    @media print {{
        .no-print {{ display: none !important; }}
        body {{ background: #fff !important; padding: 0 !important; margin: 0 !important; }}
        .page-sheet {{ margin: 0 !important; padding: 0 !important; }}
    }}
</style>
</head>
<body>
<div class="no-print">
    <button class="btn-print" onclick="window.print()">🖨️ Print Invoices</button>
</div>
{pages_html}
</body>
</html>"""


def generate_invoice_html(invoice_id: int, paper_size: str = "A4") -> str:
    """Offline HTML invoice in compact side-by-side format (Patient Copy + Lab Record), 1/3 A4 height."""
    invoice = DBManager.get_invoice_by_id(invoice_id)
    if not invoice:
        raise ValueError(f"Invoice #{invoice_id} not found.")

    settings = DBManager.get_settings()
    currency = settings.get("currency", "PKR")
    filepath = os.path.join(get_output_dir(), f"Invoice_INV_{invoice_id:05d}.html")

    is_thermal = (paper_size.lower() == "thermal")
    pair_html = _render_invoice_pair_html(invoice, settings, currency)
    pages_html = f'<div class="page-sheet">{pair_html}</div>'
    html_content = _wrap_invoices_document(f"Billing Invoice - INV-{invoice_id:05d}", pages_html, is_thermal=is_thermal)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
    return filepath


def generate_batch_invoices_html(invoice_ids: List[int]) -> str:
    """Render up to 3 different patient invoices per A4 page (2 side-by-side slips per row = 6 slips/page)."""
    if not invoice_ids:
        raise ValueError("No invoices provided.")

    settings = DBManager.get_settings()
    currency = settings.get("currency", "PKR")
    invoices = [DBManager.get_invoice_by_id(i) for i in invoice_ids]
    invoices = [inv for inv in invoices if inv]
    if not invoices:
        raise ValueError("No valid invoices found.")

    pages = []
    for i in range(0, len(invoices), 3):
        chunk = invoices[i:i + 3]
        rows_html = "".join(_render_invoice_pair_html(inv, settings, currency) for inv in chunk)
        brk_cls = " page-break" if (i + 3) < len(invoices) else ""
        pages.append(f'<div class="page-sheet{brk_cls}">{rows_html}</div>')

    filepath = os.path.join(get_output_dir(), f"Invoices_Batch_{len(invoices)}.html")
    html_content = _wrap_invoices_document("Batch Invoices (3 per Page)", "".join(pages), is_thermal=False)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html_content)
    return filepath
