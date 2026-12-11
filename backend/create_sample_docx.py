from docx import Document

document = Document()

document.add_heading("Introduction", level=1)
document.add_paragraph("This is the introduction section.")

document.add_heading("Requirements", level=1)
document.add_paragraph("Python is required for this project.")

document.save("tests/sample.docx")

print("Sample DOCX created successfully!")