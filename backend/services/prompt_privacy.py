"""
Data minimisation before a text leaves for an LLM provider.

Deterministic patterns only: e-mail addresses, phone numbers, IBANs, payment
card numbers, Italian tax codes and credentials are replaced with a label. It
does NOT recognise names or free-text descriptions of people: the UI tells
users not to enter personal data.
"""
import re
from typing import Tuple

_PATTERNS = [
    ("CREDENTIAL", re.compile(r"\b(?:gai_[0-9a-f]{12}_[\w-]{20,}|sk-[\w-]{16,}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}|AKIA[0-9A-Z]{16}|gh[pousr]_\w{20,})")),
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")),
    ("TAX_CODE", re.compile(r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", re.I)),
    ("CARD", re.compile(r"(?<![\d.])(?:\d[ -]?){13,19}(?![\d.])")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+\d{1,3}[ .-]?(?:\d{2,4}[ .-]?){2,4}\d{2,4}|3\d{2}[ .-]?\d{3}[ .-]?\d{3,4})(?!\w)")),
]


def redact(text: str) -> Tuple[str, int]:
    """Return the text with sensitive patterns replaced, and how many were found."""
    total = 0
    for label, pattern in _PATTERNS:
        text, n = pattern.subn(f"[{label}]", text)
        total += n
    return text, total
