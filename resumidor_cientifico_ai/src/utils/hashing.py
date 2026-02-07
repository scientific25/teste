import hashlib


def hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_options(options: dict) -> str:
    sorted_items = sorted(options.items())
    payload = "|".join(f"{k}={v}" for k, v in sorted_items)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
