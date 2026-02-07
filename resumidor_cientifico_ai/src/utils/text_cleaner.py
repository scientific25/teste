import re
from collections import Counter


def normalize_text(text: str) -> str:
    text = text.replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def remove_repeated_lines(text: str, threshold: int = 3) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    counts = Counter(lines)
    filtered = [line for line in lines if counts[line] < threshold]
    return "\n".join(filtered)
