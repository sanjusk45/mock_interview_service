# app/utils/file_reader_utils.py
"""
"File reader" half of the bulk-question-upload pipeline.

Takes the raw bytes of an uploaded question-bank file (.txt, .pdf, .docx)
and returns plain text. Does not try to understand the content — that's
utils/question_extraction_utils.py's job.
"""

import io
import os


class UnsupportedFileType(Exception):
    pass


def _read_txt(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8", errors="ignore")


def _read_pdf(file_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise RuntimeError(
            "PDF support requires the 'pypdf' package. Install it with: pip install pypdf"
        ) from e

    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = []
    for page in reader.pages:
        try:
            pages_text.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n".join(pages_text)


def _read_docx(file_bytes: bytes) -> str:
    try:
        import docx
    except ImportError as e:
        raise RuntimeError(
            "DOCX support requires the 'python-docx' package. Install it with: pip install python-docx"
        ) from e

    document = docx.Document(io.BytesIO(file_bytes))
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            cells_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells_text:
                parts.append(" | ".join(cells_text))
    return "\n".join(parts)


EXTENSION_READERS = {
    ".txt": _read_txt,
    ".pdf": _read_pdf,
    ".docx": _read_docx,
}


def extract_text(filename: str, file_bytes: bytes) -> str:
    ext = os.path.splitext(filename or "")[1].lower()
    reader = EXTENSION_READERS.get(ext)
    if reader is None:
        raise UnsupportedFileType(
            f"Unsupported file type '{ext or '(none)'}'. Supported: {', '.join(EXTENSION_READERS)}"
        )
    text = reader(file_bytes)
    if not text or not text.strip():
        raise ValueError(
            "Could not extract any readable text from this file (it may be a scanned/image-only PDF)."
        )
    return text