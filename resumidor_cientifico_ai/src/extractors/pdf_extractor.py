from typing import Tuple
from pypdf import PdfReader
import pdfplumber

from src.utils.text_cleaner import normalize_text, remove_repeated_lines


def extract_pdf_text(path: str) -> Tuple[str, str]:
    text_parts = []
    error = ""

    try:
        reader = PdfReader(path)
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text:
                text_parts.append(page_text)
    except Exception as exc:
        error = f"Falha ao ler PDF com pypdf: {exc}"

    if not text_parts:
        try:
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text() or ""
                    if page_text:
                        text_parts.append(page_text)
        except Exception as exc:
            error = f"Falha ao ler PDF com pdfplumber: {exc}"

    raw_text = "\n".join(text_parts)
    cleaned = normalize_text(remove_repeated_lines(raw_text))

    if not cleaned.strip():
        return "", "Este PDF parece ser uma imagem. OCR ainda não está habilitado."

    return cleaned, error
