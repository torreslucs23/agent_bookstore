"""Unit tests for `extract_pdf_text` — page joining and the invalid-file branch."""

import pytest

from app.ai import pdf_loader
from app.ai.pdf_loader import extract_pdf_text


def test_extract_pdf_text_joins_pages_and_strips(monkeypatch: pytest.MonkeyPatch):
    class _Page:
        def __init__(self, text: str | None) -> None:
            self._text = text

        def extract_text(self) -> str | None:
            return self._text

    class _Reader:
        def __init__(self, *_args, **_kwargs) -> None:
            self.pages = [_Page("  page one  "), _Page(None), _Page("page two")]

    monkeypatch.setattr(pdf_loader, "PdfReader", _Reader)

    assert extract_pdf_text(b"anything") == "page one  \n\n\n\npage two"


def test_extract_pdf_text_rejects_a_non_pdf():
    with pytest.raises(ValueError):
        extract_pdf_text(b"this is definitely not a pdf")
