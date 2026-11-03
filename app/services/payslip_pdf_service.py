'''THIS FIILE IS USED FOR GENERATING PDF PAYSLIPS FOR EMPLOYEES.
IT USES THE REPORTLAB LIBRARY TO CREATE A WELL-FORMATTED PDF DOCUMENT IN MEMORY,
WHICH CAN THEN BE SENT TO THE USER OR STORED AS NEEDED.'''
from io import BytesIO
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

# ReportLab styling and layout modules
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Flowable,
)

# Default fallback fonts
_FONT_NAME = "Helvetica"
_FONT_BOLD = "Helvetica-Bold"


def register_fonts():
    """Register system fonts (Arial or DejaVu) so the Indian Rupee symbol (₹) prints properly.

    Standard PDF fonts (like base Helvetica) don't include the ₹ glyph, so we link a TrueType font.
    """
    global _FONT_NAME, _FONT_BOLD

    # Look for common TrueType fonts on Windows and Linux
    candidates = [
        (
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("C:/Windows/Fonts/arialbd.ttf"),
        ),
        (
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ),
    ]

    for regular, bold in candidates:
        if regular.exists() and bold.exists():
            if "PayslipFont" not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont("PayslipFont", str(regular)))
                pdfmetrics.registerFont(TTFont("PayslipFont-Bold", str(bold)))
            _FONT_NAME = "PayslipFont"
            _FONT_BOLD = "PayslipFont-Bold"
            return


class DottedLine(Flowable):
    """Draw a clean, light grey dotted separator line across the page."""

    def __init__(self, width=170 * mm):
        super().__init__()
        self.width = width
        self.height = 5 * mm

    def draw(self):
        self.canv.saveState()
        self.canv.setStrokeColor(colors.HexColor("#9CA3AF"))  # Slate grey
        self.canv.setLineWidth(0.7)
        self.canv.setDash(1.5, 2.5)  # Pattern: 1.5 dot, 2.5 space
        self.canv.line(0, self.height / 2, self.width, self.height / 2)
        self.canv.restoreState()


def format_inr(value):
    """Format a monetary amount using the Indian numbering system with ₹ symbol (e.g., ₹1,23,456.00)."""
    amount = Decimal(str(value)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    sign = "-" if amount < 0 else ""
    whole, paise = f"{abs(amount):.2f}".split(".")

    # Indian comma grouping: first 3 digits from the right, then groups of 2 digits
    if len(whole) > 3:
        last_three = whole[-3:]
        remaining = whole[:-3]
        groups = []

        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]

        whole = ",".join(groups + [last_three])
    return f"{sign}₹{whole}.{paise}"


def amount_in_words(value):
    """Convert a numeric pay amount into words using the Indian numbering scale (Lakhs, Crores, Rupees, and Paise)."""
    number = Decimal(str(value)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    if number < 0:
        return "Negative amounts are not supported in words."

    integer = int(number)
    paise = int((number - integer) * 100)

    ones = [
        "zero", "one", "two", "three", "four", "five", "six",
        "seven", "eight", "nine", "ten", "eleven", "twelve",
        "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
        "eighteen", "nineteen",
    ]
    tens = [
        "", "", "twenty", "thirty", "forty", "fifty",
        "sixty", "seventy", "eighty", "ninety",
    ]

    def under_thousand(n):
        """Helper to convert any number between 1 and 999 into words."""
        parts = []
        if n >= 100:
            parts.extend([ones[n // 100], "hundred"])
            n %= 100
        if n >= 20:
            parts.append(tens[n // 10])
            if n % 10:
                parts.append(ones[n % 10])
        elif n:
            parts.append(ones[n])
        return " ".join(parts)

    def indian_words(n):
        """Break down large numbers by Crores, Lakhs, and Thousands."""
        if n == 0:
            return "zero"

        parts = []
        for divisor, label in [
            (10000000, "crore"),
            (100000, "lakh"),
            (1000, "thousand"),
            (1, ""),
        ]:
            chunk = n // divisor
            n %= divisor
            if chunk:
                parts.append(under_thousand(chunk))
                if label:
                    parts.append(label)
        return " ".join(parts)

    # Build the full sentence with rupees and paise
    result = f"{indian_words(integer)} rupees"
    if paise:
        result += f" and {indian_words(paise)} paise"
    return result.capitalize()


def generate_payslip_pdf(payroll_item, payroll_run, employee_name):
    """Generate an A4 payslip PDF in memory and return its raw byte contents."""
    # Ensure Unicode font is registered for ₹ symbols
    register_fonts()

    # Create an in-memory byte stream to write the PDF without saving to disk
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=22 * mm,
        bottomMargin=22 * mm,
        title=f"Payslip {payroll_item.employee_id} {payroll_item.run_id}",
    )

    # Define reusable text styles (fonts, sizes, colors, alignments)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="CompanyTitle",
        fontName=_FONT_BOLD,
        fontSize=17,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17324D"),  # Deep navy blue
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="PayslipTitle",
        fontName=_FONT_BOLD,
        fontSize=12,
        leading=16,
        alignment=TA_CENTER,
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="SectionTitle",
        fontName=_FONT_BOLD,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#17324D"),
        spaceBefore=3,
        spaceAfter=7,
    ))
    styles.add(ParagraphStyle(
        name="SmallText",
        fontName=_FONT_NAME,
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#4B5563"),  # Muted grey
    ))
    styles.add(ParagraphStyle(
        name="NetLabel",
        fontName=_FONT_BOLD,
        fontSize=11,
        leading=15,
        textColor=colors.white,
    ))
    styles.add(ParagraphStyle(
        name="NetAmount",
        fontName=_FONT_BOLD,
        fontSize=19,
        leading=24,
        alignment=TA_RIGHT,
        textColor=colors.white,
    ))

    # Helper shortcuts for cleaner code
    def p(text, style="Normal"):
        return Paragraph(str(text), styles[style])

    def money(value):
        return format_inr(value or Decimal("0"))

    def salary_table(rows, widths):
        """Helper to create standard, cleanly aligned tables for earnings and deductions."""
        table = Table(rows, colWidths=widths, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("LEADING", (0, 0), (-1, -1), 13),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),  # Right-align monetary amounts
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return table

    # 1. Header Section: Company title and payslip heading
    content = [
        p("LedgerForge", "CompanyTitle"),
        p("EMPLOYEE PAYSLIP", "PayslipTitle"),
        DottedLine(),
        Spacer(1, 3 * mm),
    ]

    # 2. Employee & Pay Run Information block
    employee_details = [
        [
            p("<b>Employee Name</b>", "SmallText"),
            p("<b>Employee ID</b>", "SmallText"),
        ],
        [
            p(employee_name),
            p(payroll_item.employee_id),
        ],
        [
            p("<b>Payroll Period</b>", "SmallText"),
            p("<b>Payroll Run</b>", "SmallText"),
        ],
        [
            p(
                payroll_run.period_start.strftime("%B %Y")
                if payroll_run.period_start
                else "Not specified"
            ),
            p(payroll_item.run_id),
        ],
    ]

    details = Table(
        employee_details,
        colWidths=[85 * mm, 85 * mm],
        hAlign="LEFT",
    )
    details.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    # 3. Earnings and Deductions tables
    content.extend([
        details,
        DottedLine(),
        Spacer(1, 4 * mm),
        # Earnings Breakdown
        p("Earnings", "SectionTitle"),
        salary_table([
            ["Fixed pay earned", money(payroll_item.earned_fixed_pay)],
            ["Overtime pay", money(payroll_item.overtime_pay)],
            ["Variable pay", money(payroll_item.variable_pay)],
            [p("<b>Gross pay</b>"), p(f"<b>{money(payroll_item.gross_pay)}</b>")],
        ], [105 * mm, 65 * mm]),
        Spacer(1, 5 * mm),
        # Deductions Breakdown
        p("Deductions", "SectionTitle"),
        salary_table([
            ["Employee PF", money(payroll_item.pf_employee)],
            ["Employee ESI", money(payroll_item.esi_employee)],
            ["Professional tax", money(payroll_item.professional_tax)],
            ["TDS", money(payroll_item.tds)],
            ["Other deductions", money(payroll_item.other_deductions)],
            [
                p("<b>Total deductions</b>"),
                p(f"<b>{money(payroll_item.total_deductions)}</b>"),
            ],
        ], [105 * mm, 65 * mm]),
        Spacer(1, 4 * mm),
        DottedLine(),
        Spacer(1, 3 * mm),
    ])

    # 4. Highlighted Net Pay Card (Dark navy bar with clear white text)
    net_table = Table(
        [[
            p("NET PAY", "NetLabel"),
            p(money(payroll_item.net_pay), "NetAmount"),
        ]],
        colWidths=[75 * mm, 95 * mm],
    )
    net_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#17324D")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    # 5. Append Net Pay Card and Amount in Words
    content.extend([
        net_table,
        Spacer(1, 3 * mm),
        p(amount_in_words(payroll_item.net_pay), "SmallText"),
    ])

    # Build the document into bytes and return
    document.build(content)
    buffer.seek(0)
    return buffer.getvalue()