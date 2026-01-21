import io
from django.http import HttpResponse

   
try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet
except ImportError:
    canvas = None

def generate_excel(bookings):
    if not openpyxl:
        raise ImportError("openpyxl is not installed. Please run 'pip install openpyxl'")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Bookings"

  
    headers = ["Booking ID", "Date", "Time", "Customer", "Service", "Status", "Price"]
    ws.append(headers)

    for booking in bookings:
        row = [
            booking.id,
            booking.slot.date,
            f"{booking.slot.start_time} - {booking.slot.end_time}",
            booking.customer.username,
            booking.service.name,
            booking.status,
            booking.service.price
        ]
        ws.append(row)

  
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column_letter].width = adjusted_width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output

def generate_pdf(bookings):
    if not canvas:
        raise ImportError("reportlab is not installed. Please run 'pip install reportlab'")

    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter)
    elements = []

    styles = getSampleStyleSheet()
    elements.append(Paragraph("Booking Report", styles['Title']))

    data = [["ID", "Date", "Customer", "Service", "Status", "Price"]]
    
    for booking in bookings:
        data.append([
            str(booking.id),
            str(booking.slot.date),
            booking.customer.username,
            booking.service.name,
            booking.status,
            str(booking.service.price)
        ])

    table = Table(data)
    
    style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ])
    
    table.setStyle(style)
    elements.append(table)
    
    doc.build(elements)
    output.seek(0)
    return output

def generate_html(bookings):
    html = """
    <html>
    <head>
        <style>
            table {
                font-family: Arial, sans-serif;
                border-collapse: collapse;
                width: 100%;
            }
            td, th {
                border: 1px solid #dddddd;
                text-align: left;
                padding: 8px;
            }
            tr:nth-child(even) {
                background-color: #dddddd;
            }
            th {
                background-color: #4CAF50;
                color: white;
            }
            h2 {
                font-family: Arial, sans-serif;
            }
        </style>
    </head>
    <body>

    <h2>Booking Report</h2>

    <table>
      <tr>
        <th>ID</th>
        <th>Date</th>
        <th>Time</th>
        <th>Customer</th>
        <th>Service</th>
        <th>Status</th>
        <th>Price</th>
      </tr>
    """

    for booking in bookings:
        html += f"""
      <tr>
        <td>{booking.id}</td>
        <td>{booking.slot.date}</td>
        <td>{booking.slot.start_time} - {booking.slot.end_time}</td>
        <td>{booking.customer.username}</td>
        <td>{booking.service.name}</td>
        <td>{booking.status}</td>
        <td>{booking.service.price}</td>
      </tr>
        """

    html += """
    </table>

    </body>
    </html>
    """
    
    return html
