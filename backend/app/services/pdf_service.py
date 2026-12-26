"""PDF upload validation (magic bytes, size) and text extraction via PyPDF2."""
from io import BytesIO

from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError

from app.core.errors import AppError

MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB (FR-5)
MAX_PDF_PAGES = 50


def extract_text_from_pdf_bytes(content: bytes) -> dict:
    """Validate PDF magic bytes/size and extract selectable text using PyPDF2."""
    if len(content) > MAX_PDF_BYTES:
        raise AppError(413, "PDF_TOO_LARGE", "PDF files must be 5 MB or smaller.")
    if not content.startswith(b"%PDF-"):
        raise AppError(400, "INVALID_PDF", "Upload a valid PDF file (invalid file signature).")

    try:
        reader = PdfReader(BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise AppError(400, "ENCRYPTED_PDF", "Password-protected PDFs are not supported.")
        page_count = len(reader.pages)
        if page_count == 0:
            raise AppError(400, "INVALID_PDF", "The uploaded PDF contains no pages.")
        if page_count > MAX_PDF_PAGES:
            raise AppError(400, "PDF_TOO_MANY_PAGES", "PDF files must have 50 pages or fewer.")
        text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    except AppError:
        raise
    except (PdfReadError, EOFError, OSError, ValueError) as exc:
        raise AppError(400, "INVALID_PDF", "The PDF could not be read.") from exc

    warning = None
    if len(text) < 30:
        warning = (
            "No selectable text could be extracted (this may be a scanned or image-based PDF). "
            "Please paste your resume text or upload a text-based PDF."
        )

    return {
        "text": text[:30000],
        "page_count": page_count,
        "has_text": bool(text),
        "warning": warning,
    }
