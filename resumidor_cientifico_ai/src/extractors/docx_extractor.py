from typing import Tuple
from docx import Document

from src.utils.text_cleaner import normalize_text


def extract_docx_text(path: str) -> Tuple[str, str]:
    try:
        doc = Document(path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n".join(parts)
        return normalize_text(text), ""
    except Exception as exc:
        return "", f"Falha ao ler DOCX: {exc}"
