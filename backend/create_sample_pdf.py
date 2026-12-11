from reportlab.pdfgen import canvas

pdf = canvas.Canvas("tests/sample.pdf")

# First page
pdf.drawString(100, 750, "Document Chat Assistant")
pdf.drawString(100, 720, "This is the first page of our sample PDF.")
pdf.showPage()

# Second page
pdf.drawString(100, 750, "PDF Extraction Testing")
pdf.drawString(100, 720, "This is the second page of our sample PDF.")
pdf.showPage()

pdf.save()

print("Sample PDF created successfully!")