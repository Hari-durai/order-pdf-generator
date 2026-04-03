import os
import io
import csv
import logging
import re
import unicodedata
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.middleware.proxy_fix import ProxyFix
from flask import Flask, render_template, request, send_file, abort
from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm, inch
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

app = Flask(__name__)
# Trust Render's proxy to detect HTTPS correctly
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config.update(
    MAX_CONTENT_LENGTH=int(os.environ.get("MAX_UPLOAD_MB", "5")) * 1024 * 1024,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PREFERRED_URL_SCHEME="https",
)
logging.getLogger("werkzeug").setLevel(logging.WARNING)
app.logger.setLevel(logging.WARNING)


# Tamil font registration - try multiple Windows fonts
TAMIL_FONT = 'Helvetica'
TAMIL_FONT_BOLD = 'Helvetica-Bold'

# Try to register Tamil-supporting fonts from Windows
font_options = [
    ('Nirmala', 'C:\\Windows\\Fonts\\Nirmala.ttf', 'C:\\Windows\\Fonts\\NirmalaB.ttf'),
    ('Latha', 'C:\\Windows\\Fonts\\latha.ttf', 'C:\\Windows\\Fonts\\lathab.ttf'),
    ('Mangal', 'C:\\Windows\\Fonts\\mangal.ttf', 'C:\\Windows\\Fonts\\mangalb.ttf'),
    ('ArialUni', 'C:\\Windows\\Fonts\\ARIALUNI.TTF', None),
    ('Segoe', 'C:\\Windows\\Fonts\\segoeui.ttf', 'C:\\Windows\\Fonts\\segoeuib.ttf'),
]

for font_name, regular_path, bold_path in font_options:
    try:
        if os.path.exists(regular_path):
            pdfmetrics.registerFont(TTFont(font_name, regular_path))
            TAMIL_FONT = font_name
            if bold_path and os.path.exists(bold_path):
                try:
                    pdfmetrics.registerFont(TTFont(f'{font_name}-Bold', bold_path))
                    TAMIL_FONT_BOLD = f'{font_name}-Bold'
                except:
                    TAMIL_FONT_BOLD = font_name
            else:
                TAMIL_FONT_BOLD = font_name
            break
    except:
        continue


def read_csv_from_upload(file_storage):
    data = file_storage.read()
    try:
        text = data.decode("utf-8-sig")
    except Exception:
        text = data.decode("utf-8", errors="ignore")
    rows = list(csv.reader(io.StringIO(text)))
    return rows


def read_csv_as_dict(file_storage):
    """Read CSV and return as list of dictionaries"""
    data = file_storage.read()
    try:
        text = data.decode("utf-8-sig")
    except Exception:
        text = data.decode("utf-8", errors="ignore")
    file_storage.seek(0)  # Reset for potential reuse
    reader = csv.DictReader(io.StringIO(text))
    return list(reader)


def normalize_tamil_text(text):
    """Normalize Tamil Unicode text for proper rendering"""
    if not text:
        return text
    text = unicodedata.normalize('NFC', str(text))
    text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return text


def get_column_value(row, column_name):
    """Get value from row by finding column name (handles BOM and quotes)"""
    for key in row.keys():
        if column_name.lower() in key.lower():
            value = row[key]
            return normalize_tamil_text(value) if value else None
    return None


def try_register_unicode_font():
    """Try to register Unicode font, fallback to already registered Tamil font"""
    # First try custom font if exists
    font_path = os.path.join(app.root_path, "static", "fonts", "NotoSansTamil-Regular.ttf")
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont("NotoSansTamil", font_path))
            return "NotoSansTamil"
        except Exception:
            pass
    # Return already registered Tamil font
    return TAMIL_FONT


def normalize_text(s: str) -> str:
    # Collapse whitespace, remove duplicate spaces/commas, strip control chars
    s = s.replace("\r", "\n")
    s = re.sub(r"[\t\u200b\ufeff]", "", s)
    s = re.sub(r"[ ]{2,}", " ", s)
    s = re.sub(r"\n{2,}", "\n", s)
    s = re.sub(r"\s+,", ",", s)
    s = re.sub(r",\s+", ", ", s)
    return s.strip()


def sanitize_filename(name: str) -> str:
    # Keep only safe characters and ensure non-empty
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")
    return base or "file"


def get_from_text() -> str:
    # Static FROM address as requested by user
    return "\n \n MANNAI FOODS,\n Asesham, mannargudi,\npin-614016,\nph:9344769473"


def wrap_text(c, text, x, y, max_width, line_height, font_name, font_size):
    """Wrap text with Tamil font support"""
    if not text:
        return y
    # Normalize Tamil text
    text = normalize_tamil_text(text) if text else text
    paragraphs = text.replace("\r", "").split("\n")
    for para in paragraphs:
        words = para.split()
        if not words:
            # blank line: keep vertical space
            y -= line_height
            continue
        line = ""
        for w in words:
            test = (line + (" " if line else "") + w)
            width = c.stringWidth(test, font_name, font_size)
            if width <= max_width:
                line = test
            else:
                c.drawString(x, y, line)
                y -= line_height
                line = w
        if line:
            c.drawString(x, y, line)
            y -= line_height
    return y


def build_pdf(rows):
    """Build address label PDF with Tamil font support"""
    global TAMIL_FONT, TAMIL_FONT_BOLD
    font_name = TAMIL_FONT  # Use globally registered Tamil font
    buff = io.BytesIO()
    c = canvas.Canvas(buff, pagesize=A4)
    page_w, page_h = A4
    margin = 12 * mm
    row_gap = 6 * mm
    rows_per_page = 3
    row_h = (page_h - 2 * margin - (rows_per_page - 1) * row_gap) / rows_per_page
    table_w = page_w - 2 * margin
    col_w = table_w / 2.0
    from_text = get_from_text() or ""
    font_size_title = 14
    font_size_text = 12
    line_height = font_size_text + 3
    pad_x = 6 * mm
    pad_y = 6 * mm

    def draw_row(row_index, to_lines):
        y_top = page_h - (margin + row_index * (row_h + row_gap))
        # Outer row border
        c.rect(margin, y_top - row_h, table_w, row_h, stroke=1, fill=0)
        # Middle vertical line splitting TO | FROM
        c.line(margin + col_w, y_top, margin + col_w, y_top - row_h)

        # Left cell: TO
        to_x = margin + pad_x
        to_y = y_top - pad_y
        c.setFont(font_name, font_size_title)
        c.drawString(to_x, to_y, "TO: ")
        c.setFont(font_name, font_size_text)
        yy = to_y - 16
        # Add double blank line after "TO:" label
        yy -= 2 * line_height
        for i, line in enumerate(to_lines):
            yy = wrap_text(c, line, to_x, yy, col_w - 2 * pad_x, line_height, font_name, font_size_text)
            # Add a blank line between TO address lines (but not after the last line)
            if i < len(to_lines) - 1:
                yy -= line_height

        # Right cell: FROM
        from_x = margin + col_w + pad_x
        from_y = y_top - pad_y
        c.setFont(font_name, font_size_title)
        c.drawString(from_x, from_y, "FROM:")
        c.setFont(font_name, font_size_text)
        yy2 = from_y - 16
        # Use Tamil bold font for FROM text
        bold_font = TAMIL_FONT_BOLD
        c.setFont(bold_font, font_size_text)
        # Split into lines and center each line horizontally within the column
        from_lines = from_text.replace("\r", "").split("\n")
        for line in from_lines:
            line_width = c.stringWidth(line, bold_font, font_size_text)
            x_centered = from_x + (col_w - 2 * pad_x - line_width) / 2
            if x_centered < from_x:
                x_centered = from_x  # avoid overflow
            c.drawString(x_centered, yy2, line)
            yy2 -= line_height

    to_blocks = []
    for i, row in enumerate(rows[1:] if rows else []):
        order_id = row[0] if len(row) > 0 else ""
        status = row[1] if len(row) > 1 else ""
        created = row[2] if len(row) > 2 else ""
        customer = row[3] if len(row) > 3 else ""
        email = row[4] if len(row) > 4 else ""
        phone = row[5] if len(row) > 5 else ""
        billing_address = row[6] if len(row) > 6 else ""
        block = []
        if customer:
            block.append(normalize_tamil_text(str(customer)))
        if order_id:
            block.append("Order ID: " + str(order_id))
        if billing_address:
            block.append(normalize_tamil_text(str(billing_address)))
        if phone:
            block.append("Phone: " + str(phone))
        if block:
            to_blocks.append(block)

    idx = 0
    for block in to_blocks:
        draw_row(idx % rows_per_page, block)
        idx += 1
        if idx % rows_per_page == 0:
            c.showPage()
    if idx % rows_per_page != 0:
        c.showPage()
    c.save()
    buff.seek(0)
    return buff


@app.route("/")
def index():
    return render_template("index.html")


def build_detailed_pdf(orders):
    """Generate detailed PDF from CSV orders (order cards with full info)"""
    global TAMIL_FONT, TAMIL_FONT_BOLD
    
    buff = io.BytesIO()
    doc = SimpleDocTemplate(
        buff,
        pagesize=letter,
        rightMargin=0.4*inch,
        leftMargin=0.4*inch,
        topMargin=0.4*inch,
        bottomMargin=0.4*inch
    )
    
    styles = getSampleStyleSheet()
    available_width = letter[0] - 0.8*inch
    
    # Try to use Tamil font
    font_name = try_register_unicode_font()
    if font_name != "Helvetica":
        TAMIL_FONT = font_name
        TAMIL_FONT_BOLD = font_name
    
    title = Paragraph(
        f"<font size=20 color='#2C3E50'><b>Order List</b></font><br/>"
        f"<font size=10 color='#7F8C8D'>Total: {len(orders)} orders</font>", 
        styles['Normal']
    )
    
    story = [title, Spacer(1, 0.2*inch)]
    
    for order in orders:
        order_id = get_column_value(order, 'Order ID') or 'N/A'
        status = get_column_value(order, 'Status') or 'N/A'
        created = get_column_value(order, 'Created') or 'N/A'
        customer = get_column_value(order, 'Customer') or 'N/A'
        phone = get_column_value(order, 'Phone') or 'N/A'
        billing = get_column_value(order, 'Billing Address') or 'N/A'
        items = get_column_value(order, 'Items Ordered') or 'N/A'
        total = get_column_value(order, 'Total') or 'N/A'
        payment = get_column_value(order, 'Payment Method') or 'N/A'
        
        item_count = len([i for i in items.split(';') if i.strip()]) if items != 'N/A' else 0
        
        box_content = []
        
        # Header
        header_data = [[Paragraph(f"Order #{order_id}", 
            ParagraphStyle('header', parent=styles['Normal'], fontSize=11, 
                          textColor=white, alignment=TA_CENTER, fontName='Helvetica-Bold'))]]
        header = Table(header_data, colWidths=[available_width])
        header.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), HexColor('#2C3E50')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        box_content.append(header)
        
        # Info rows
        info_style = ParagraphStyle('info', parent=styles['Normal'], fontSize=9, fontName='Helvetica')
        customer_style = ParagraphStyle('customer', parent=styles['Normal'], fontSize=9, fontName=TAMIL_FONT)
        bold_style = ParagraphStyle('bold', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold')
        
        info_data = [
            [
                Paragraph(f"<font color='#7F8C8D' size=8>Status:</font> <b>{status}</b>", info_style),
                Paragraph(f"<font color='#7F8C8D' size=8>Date:</font> <b>{created}</b>", info_style)
            ],
            [
                Paragraph(f"<font color='#7F8C8D' size=8>Customer:</font> <font name='{TAMIL_FONT_BOLD}'>{customer}</font>", customer_style),
                Paragraph(f"<font color='#7F8C8D' size=8>Phone:</font> <b>{phone}</b>", info_style)
            ],
            [
                Paragraph(f"<font color='#7F8C8D' size=8>Total:</font> <font color='#27AE60'><b>₹{total}</b></font>", bold_style),
                Paragraph(f"<font color='#7F8C8D' size=8>Items Count:</font> <font color='#E74C3C'><b>{item_count}</b></font>", bold_style)
            ],
            [
                Paragraph(f"<font color='#7F8C8D' size=8>Payment:</font> <b>{payment}</b>", info_style),
                Paragraph("", info_style)
            ]
        ]
        info_table = Table(info_data, colWidths=[available_width/2, available_width/2])
        info_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        box_content.append(info_table)
        
        # Address
        address_label = Paragraph("<font color='#7F8C8D' size=8>Address:</font>", 
            ParagraphStyle('label', parent=styles['Normal'], fontSize=8, textColor=HexColor('#7F8C8D')))
        address_text = Paragraph(f"<font name='{TAMIL_FONT_BOLD}' size=9>{billing}</font>",
            ParagraphStyle('address', parent=styles['Normal'], fontSize=9, fontName=TAMIL_FONT_BOLD,
                          wordWrap='LTR', leading=11))
        address_data = [[address_label], [address_text]]
        address_table = Table(address_data, colWidths=[available_width])
        address_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ]))
        box_content.append(address_table)
        
        # Items
        items_label = Paragraph("<font color='#7F8C8D' size=8>Items:</font>",
            ParagraphStyle('label', parent=styles['Normal'], fontSize=8, textColor=HexColor('#7F8C8D')))
        
        if items != 'N/A':
            item_list = [i.strip() for i in items.split(';') if i.strip()]
            numbered_items = '<br/>'.join([f"{idx}. {item}" for idx, item in enumerate(item_list, 1)])
        else:
            numbered_items = "N/A"
        
        items_text = Paragraph(f"<font name='{TAMIL_FONT_BOLD}' size=9>{numbered_items}</font>",
            ParagraphStyle('items', parent=styles['Normal'], fontSize=9, fontName=TAMIL_FONT_BOLD,
                          wordWrap='LTR', leading=12))
        items_data = [[items_label], [items_text]]
        items_table = Table(items_data, colWidths=[available_width])
        items_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        box_content.append(items_table)
        
        # Main box with border
        order_box = Table([[element] for element in box_content], colWidths=[available_width])
        order_box.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 1, HexColor('#BDC3C7')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        
        story.append(order_box)
        story.append(Spacer(1, 0.06*inch))
    
    doc.build(story)
    buff.seek(0)
    return buff


@app.route("/process", methods=["POST"])
def process():
    """Generate address label PDF (TO/FROM format)"""
    if "file" not in request.files:
        abort(400, "CSV file missing")
    f = request.files["file"]
    if not f.filename.lower().endswith(".csv"):
        abort(400, "Please upload a .csv file")
    rows = read_csv_from_upload(f)
    if not rows:
        abort(400, "CSV is empty")
    pdf_buf = build_pdf(rows)
    base_name = os.path.splitext(f.filename)[0]
    base_name = sanitize_filename(base_name)
    return send_file(
        pdf_buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{base_name}_address_labels.pdf",
    )


@app.route("/process-detailed", methods=["POST"])
def process_detailed():
    """Generate detailed order PDF (order cards with full info)"""
    if "file" not in request.files:
        abort(400, "CSV file missing")
    f = request.files["file"]
    if not f.filename.lower().endswith(".csv"):
        abort(400, "Please upload a .csv file")
    orders = read_csv_as_dict(f)
    if not orders:
        abort(400, "CSV is empty")
    pdf_buf = build_detailed_pdf(orders)
    base_name = os.path.splitext(f.filename)[0]
    base_name = sanitize_filename(base_name)
    return send_file(
        pdf_buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{base_name}_orders.pdf",
    )


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(e):
    mb = int(os.environ.get("MAX_UPLOAD_MB", "5"))
    return (f"File too large. Max {mb} MB.", 413)


@app.after_request
def add_security_headers(resp):
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    if request.is_secure:
        resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return resp


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
