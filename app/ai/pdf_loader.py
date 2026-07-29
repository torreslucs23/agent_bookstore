from __future__ import annotations

import io

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def extract_pdf_text(raw: bytes) -> str:
    """Extract and concatenate the text of every page in a PDF file."""
    try:
        reader = PdfReader(io.BytesIO(raw))
    except PdfReadError as exc:
        raise ValueError("Could not read the uploaded file as a PDF.") from exc

    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages).strip()
