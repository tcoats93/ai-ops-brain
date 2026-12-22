"""Unit tests for the regex PII backstop (engine/pii_regex.py)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))

from pii_regex import mask, merge_findings, regex_findings  # noqa: E402

CANARY = "User Dana Whitfield (dana.whitfield@northwind.example, phone 555-0142) is locked out. SSN 123-45-6789."


def test_catches_what_presidio_missed_in_the_demo():
    types = {f["entity_type"] for f in regex_findings(CANARY)}
    assert {"EMAIL_ADDRESS", "PHONE_NUMBER", "US_SSN"} <= types


def test_masked_text_has_no_canary_values_and_keeps_placeholders():
    out = mask(CANARY, merge_findings([], regex_findings(CANARY)))
    for value in ("dana.whitfield@northwind.example", "555-0142", "123-45-6789"):
        assert value not in out
    assert "<EMAIL_ADDRESS>" in out and "<PHONE_NUMBER>" in out and "<US_SSN>" in out
    assert "is locked out" in out  # non-PII text survives


def test_phone_formats():
    for p in ("555-0142", "(214) 555-0142", "214.555.0142", "+1 214 555 0142"):
        assert regex_findings(f"call {p} now"), p


def test_does_not_flag_ticket_ids_dates_or_ips():
    text = "TICK-2041 opened 2026-10-06 on 192.0.2.12, build 26100.2000"
    assert [f for f in regex_findings(text) if f["entity_type"] == "PHONE_NUMBER"] == []


def test_merge_skips_overlaps_with_presidio():
    presidio = [{"entity_type": "EMAIL_ADDRESS", "start": 21, "end": 53, "score": 1.0}]
    merged = merge_findings(presidio, regex_findings(CANARY))
    emails = [f for f in merged if f["entity_type"] == "EMAIL_ADDRESS"]
    assert len(emails) == 1 and emails[0]["score"] == 1.0
