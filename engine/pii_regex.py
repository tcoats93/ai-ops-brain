"""Regex backstop for PII that Presidio's NLP and validators can miss.

Found during the demo run: Presidio dropped an email on a non-public TLD and a
7-digit phone number, while it still caught the person's name. These patterns
add findings in Presidio's result format, so the anonymizer masks them too.
Pure functions with no third-party imports, so they can be unit tested in CI.
"""

import re

PATTERNS = {
    "EMAIL_ADDRESS": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"),
    # NANP numbers with or without area code: 555-0142, (214) 555-0142, +1 214.555.0142
    "PHONE_NUMBER": re.compile(r"(?<![\d-])(?:\+?1[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]\d{4}(?![\d-])"),
    "US_SSN": re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)"),
}
REGEX_SCORE = 0.9


def regex_findings(text: str) -> list[dict]:
    """Return Presidio-style findings for every regex match in text."""
    out = []
    for entity, pattern in PATTERNS.items():
        for m in pattern.finditer(text):
            out.append(
                {"entity_type": entity, "start": m.start(), "end": m.end(), "score": REGEX_SCORE, "source": "regex"}
            )
    return out


def merge_findings(presidio: list[dict], extra: list[dict]) -> list[dict]:
    """Add regex findings that do not overlap anything Presidio already found."""
    merged = list(presidio)
    for f in extra:
        overlaps = any(f["start"] < p["end"] and p["start"] < f["end"] for p in merged)
        if not overlaps:
            merged.append(f)
    return merged


def mask(text: str, findings: list[dict]) -> str:
    """Local fallback masker: replace each finding with <ENTITY_TYPE>."""
    for f in sorted(findings, key=lambda f: f["start"], reverse=True):
        text = text[: f["start"]] + f"<{f['entity_type']}>" + text[f["end"] :]
    return text
