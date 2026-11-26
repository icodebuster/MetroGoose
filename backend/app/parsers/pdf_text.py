"""Turn a PDF into text, and work out what kind of document it is."""
import io
import shutil
import subprocess
import tempfile

import pdfplumber


def plumber_text(data: bytes) -> str:
    """Layout-preserving text using pdfplumber."""
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n".join(p.extract_text(layout=True) or "" for p in pdf.pages)


def poppler_text(data: bytes) -> str | None:
    """Layout-preserving text using `pdftotext -layout` (poppler).

    Returns None when poppler is not installed, so the caller can fall back.
    """
    exe = shutil.which("pdftotext")
    if not exe:
        return None
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        out = subprocess.run([exe, "-layout", f.name, "-"], capture_output=True, timeout=60)
    if out.returncode != 0:
        return None
    return out.stdout.decode("utf-8", errors="replace")


def extract_text(data: bytes) -> str:
    """Text for the parsers. poppler reads both document types; pdfplumber is the fallback
    for bank statements when poppler is not installed."""
    text = poppler_text(data)
    return text if text is not None else plumber_text(data)


def detect_kind(text: str) -> str:
    """bank_statement, receipt or unknown, from the words on the page."""
    head = text[:4000]
    if "Coles Supermarkets" in head or ("Tax Invoice" in head and "Store:" in head):
        return "receipt"
    if "Account Number" in head and "Transaction details" in head:
        return "bank_statement"
    if "Account number" in head and "BSB" in head and "Balance" in head:
        return "bank_statement"
    return "unknown"
