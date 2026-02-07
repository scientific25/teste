import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.utils.hashing import hash_text, hash_options


def test_hash_text_changes():
    assert hash_text("a") != hash_text("b")


def test_hash_options_order_independent():
    a = {"b": 2, "a": 1}
    b = {"a": 1, "b": 2}
    assert hash_options(a) == hash_options(b)
