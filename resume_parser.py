"""
resume_parser.py
----------------
Extract and normalize resume text from PDF, DOCX, or TXT uploads.
"""

import re
import pdfplumber


def extract_text_from_pdf(file) -> str:
    text_chunks = []
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text_chunks.append(page.extract_text() or "")
    return "\n".join(text_chunks)


def extract_text_from_docx(file) -> str:
    from docx import Document
    document = Document(file)
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            parts.append(" ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def clean_text(raw_text: str) -> str:
    text = raw_text.replace("\x00", " ")
    text = re.sub(r"[•●▪◦‣∙◾►]", " ", text)
    text = re.sub(r"[^a-zA-Z0-9+#.,/&:%@'()\-\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_resume_text(uploaded_file) -> str:
    name = getattr(uploaded_file, "name", "").lower()
    if name.endswith(".pdf"):
        raw = extract_text_from_pdf(uploaded_file)
    elif name.endswith(".docx"):
        raw = extract_text_from_docx(uploaded_file)
    elif name.endswith(".txt"):
        raw = uploaded_file.read().decode("utf-8", errors="ignore")
    else:
        raise ValueError("Unsupported resume format. Upload PDF, DOCX, or TXT.")
    return clean_text(raw)
