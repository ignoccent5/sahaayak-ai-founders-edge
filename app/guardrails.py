from __future__ import annotations

import re

_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
_PHONE_RE = re.compile(r"(?:\+91[\s-]?)?[6-9]\d{9}\b")


def redact_pii(text: str) -> str:
    cleaned = _AADHAAR_RE.sub("[REDACTED_ID]", text)
    cleaned = _PAN_RE.sub("[REDACTED_PAN]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    return cleaned
