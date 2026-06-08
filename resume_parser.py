"""
resume_parser.py
─────────────────
Extracts clean text from uploaded PDF or DOCX resume files.
"""

import io
import re
from typing import Union


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes using pdfplumber (best quality)."""
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            pages = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)
            return "\n\n".join(pages)
    except Exception:
        # Fallback to pypdf
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(file_bytes))
            return "\n\n".join(
                page.extract_text() or "" for page in reader.pages
            )
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {e}")


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX bytes using python-docx."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)
        return "\n".join(paragraphs)
    except Exception as e:
        raise ValueError(f"Failed to parse DOCX: {e}")


def clean_text(text: str) -> str:
    """Normalize whitespace while preserving meaningful line breaks."""
    # Collapse runs of 3+ newlines to 2
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Collapse horizontal whitespace runs
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text.strip()


def parse_resume(file_bytes: bytes, filename: str) -> str:
    """
    Public entry point. Detects file type by extension and returns clean text.
    
    Args:
        file_bytes: Raw bytes of the uploaded file.
        filename:   Original filename (used to detect extension).
    
    Returns:
        Cleaned plain-text representation of the resume.
    
    Raises:
        ValueError: For unsupported file types or parse errors.
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "pdf":
        raw = extract_text_from_pdf(file_bytes)
    elif ext in ("docx", "doc"):
        raw = extract_text_from_docx(file_bytes)
    else:
        raise ValueError(
            f"Unsupported file type '.{ext}'. Please upload a PDF or DOCX file."
        )

    cleaned = clean_text(raw)
    if len(cleaned) < 50:
        raise ValueError(
            "Extracted text is too short — the file may be scanned/image-only. "
            "Please use a text-based PDF or DOCX."
        )
    return cleaned
