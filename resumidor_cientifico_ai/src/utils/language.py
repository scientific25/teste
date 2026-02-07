from langdetect import detect, LangDetectException


def detect_language(text: str) -> str:
    try:
        lang = detect(text)
    except LangDetectException:
        return "desconhecido"
    if lang.startswith("pt"):
        return "pt"
    if lang.startswith("en"):
        return "en"
    return "outro"
