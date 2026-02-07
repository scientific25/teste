from typing import Tuple
import chardet

from src.utils.text_cleaner import normalize_text


def extract_txt_text(path: str) -> Tuple[str, str]:
    try:
        with open(path, "rb") as f:
            raw = f.read()
        result = chardet.detect(raw)
        encoding = result.get("encoding") or "utf-8"
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            text = raw.decode("utf-8", errors="ignore")
        return normalize_text(text), ""
    except Exception as exc:
        return "", f"Falha ao ler TXT: {exc}"
