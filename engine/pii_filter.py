"""
PII Filter + Audit Logger — LiteLLM Custom Callback
AI Ops Brain MVP

Handles BOTH PII detection/masking AND audit logging as a single callback.
PII scanning runs in async_pre_call_hook (before the LLM call) by calling
the Presidio Analyzer and Anonymizer REST APIs directly. This bypasses
LiteLLM's built-in guardrail pipeline, which buffers streaming responses.

Audit logging runs in async_log_success_event / async_log_failure_event
AFTER every request.

Writes to:
  /app/logs/audit.log         — one line per request (user, model, tokens, cost, PII status)
  /app/logs/api-requests.log  — full request/response log (restricted permissions)
  /app/logs/pii-redactions.log — Presidio PII detections (what was masked, entity types)
"""

import json
import logging
import os
import stat
from datetime import datetime, timezone
from logging.handlers import TimedRotatingFileHandler

import aiohttp
from litellm.integrations.custom_logger import CustomLogger
from pii_regex import mask as _local_mask
from pii_regex import merge_findings, regex_findings

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

LOG_DIR = os.environ.get("PII_FILTER_LOG_DIR", "/app/logs")
os.makedirs(LOG_DIR, exist_ok=True)

PRESIDIO_ANALYZER_URL = os.environ.get(
    "PRESIDIO_ANALYZER_API_BASE", "http://presidio-analyzer:5002"
)
PRESIDIO_ANONYMIZER_URL = os.environ.get(
    "PRESIDIO_ANONYMIZER_API_BASE", "http://presidio-anonymizer:5001"
)

# Entity types to scan for — scoped to IT ops-relevant PII only.
# US_DRIVER_LICENSE removed (broken WA State regex, Presidio Issue #1063).
# MEDICAL_LICENSE, US_PASSPORT, US_BANK_NUMBER, US_ITIN, IBAN_CODE removed
# (irrelevant to IT ops, add false-positive surface area with no benefit).
PII_ENTITIES = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "US_SSN",
    "CREDIT_CARD",
    "IP_ADDRESS",
    "ORGANIZATION",
]

# Per-entity confidence score thresholds.
# spaCy en_core_web_lg has ~77% false-positive rate for PERSON/ORG.
SCORE_THRESHOLDS = {
    "PERSON": 0.85,
    "EMAIL_ADDRESS": 0.6,
    "PHONE_NUMBER": 0.7,
    "US_SSN": 0.5,
    "CREDIT_CARD": 0.5,
    "IP_ADDRESS": 0.6,
    "ORGANIZATION": 0.85,
}
DEFAULT_THRESHOLD = 0.5

# Fail closed: if Presidio cannot be reached, block the request instead of
# sending unscanned text to the model. Set PII_FAIL_OPEN=true only for debugging.
FAIL_OPEN = os.environ.get("PII_FAIL_OPEN", "false").lower() == "true"


class PresidioUnavailable(RuntimeError):
    """Raised when the analyzer cannot scan text."""


# ---------------------------------------------------------------------------
# Logger Setup
# ---------------------------------------------------------------------------

def _setup_logger(name, filename, rotation_when, rotation_interval, backup_count,
                  restricted=False):
    """Configure a named logger with timed rotation."""
    lgr = logging.getLogger(name)
    if lgr.handlers:
        return lgr
    lgr.setLevel(logging.INFO)
    lgr.propagate = False

    filepath = os.path.join(LOG_DIR, filename)
    handler = TimedRotatingFileHandler(
        filepath,
        when=rotation_when,
        interval=rotation_interval,
        backupCount=backup_count,
        utc=True,
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    lgr.addHandler(handler)

    if restricted:
        try:
            os.chmod(filepath, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass

    return lgr


pii_logger = _setup_logger(
    "pii_redactions", "pii-redactions.log",
    rotation_when="D", rotation_interval=1, backup_count=30,
)

audit_logger = _setup_logger(
    "audit", "audit.log",
    rotation_when="D", rotation_interval=1, backup_count=30,
)

api_logger = _setup_logger(
    "api_requests", "api-requests.log",
    rotation_when="D", rotation_interval=7, backup_count=4,
    restricted=True,
)

# Module-level HTTP session (reused across requests for connection pooling)
_http_session: aiohttp.ClientSession | None = None


async def _get_session() -> aiohttp.ClientSession:
    """Get or create the shared aiohttp session."""
    global _http_session
    if _http_session is None or _http_session.closed:
        _http_session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=10)
        )
    return _http_session


# ---------------------------------------------------------------------------
# Presidio API Helpers
# ---------------------------------------------------------------------------

async def _analyze_text(text: str) -> list:
    """Call Presidio Analyzer REST API. Returns list of entity dicts."""
    session = await _get_session()
    payload = {
        "text": text,
        "language": "en",
        "entities": PII_ENTITIES,
        "score_threshold": DEFAULT_THRESHOLD,
    }
    try:
        async with session.post(
            f"{PRESIDIO_ANALYZER_URL}/analyze", json=payload
        ) as resp:
            if resp.status == 200:
                results = await resp.json()
                # Apply per-entity thresholds
                filtered = []
                for r in results:
                    entity_type = r.get("entity_type", "")
                    score = r.get("score", 0)
                    threshold = SCORE_THRESHOLDS.get(entity_type, DEFAULT_THRESHOLD)
                    if score >= threshold:
                        filtered.append(r)
                return filtered
            logging.getLogger("pii_filter").warning(
                "Presidio Analyzer returned %d: %s", resp.status, await resp.text()
            )
            raise PresidioUnavailable(f"analyzer HTTP {resp.status}")
    except PresidioUnavailable:
        raise
    except Exception as e:
        logging.getLogger("pii_filter").warning("Presidio Analyzer unreachable: %s", e)
        raise PresidioUnavailable(str(e)) from e


async def _anonymize_text(text: str, analyzer_results: list) -> str:
    """Call Presidio Anonymizer REST API. Returns masked text."""
    if not analyzer_results:
        return text

    session = await _get_session()
    # Build anonymizers config — use "replace" with entity type as replacement
    anonymizers = {
        "DEFAULT": {"type": "replace", "new_value": "<PII>"},
    }
    for entity_type in PII_ENTITIES:
        anonymizers[entity_type] = {
            "type": "replace",
            "new_value": f"<{entity_type}>",
        }

    payload = {
        "text": text,
        "analyzer_results": [
            {k: r[k] for k in ("entity_type", "start", "end", "score") if k in r} for r in analyzer_results
        ],
        "anonymizers": anonymizers,
    }
    try:
        async with session.post(
            f"{PRESIDIO_ANONYMIZER_URL}/anonymize", json=payload
        ) as resp:
            if resp.status == 200:
                result = await resp.json()
                return result.get("text", text)
            logging.getLogger("pii_filter").warning(
                "Presidio Anonymizer returned %d: %s", resp.status, await resp.text()
            )
    except Exception as e:
        logging.getLogger("pii_filter").warning("Presidio Anonymizer unreachable: %s", e)
    # Never return the original text: mask locally instead.
    return _local_mask(text, merge_findings([], analyzer_results))


async def _scan_and_mask(text: str) -> tuple:
    """Analyze text for PII and mask any findings. Returns (masked_text, findings)."""
    try:
        findings = await _analyze_text(text)
    except PresidioUnavailable:
        if not FAIL_OPEN:
            raise
        findings = []
    findings = merge_findings(findings, regex_findings(text))
    if not findings:
        return text, []
    masked_text = await _anonymize_text(text, findings)
    return masked_text, findings


# ---------------------------------------------------------------------------
# PII Filter + Audit Logging Callback
# ---------------------------------------------------------------------------

class PIIFilterCallback(CustomLogger):
    """Combined PII pre-call filter and post-call audit logger.

    - async_pre_call_hook: scans and masks PII in user messages via Presidio API
    - async_log_success_event / async_log_failure_event: audit logging
    """

    def __init__(self):
        super().__init__()
        # Store per-request PII findings for logging in post-call.
        # Keyed by litellm_call_id, cleaned up after logging.
        # Max 100 entries as a memory leak guard (stale entries from
        # failed requests that never hit the post-call logger).
        self._request_findings = {}
        self._MAX_FINDINGS = 100

    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        """Scan messages for PII and mask before sending to LLM.

        This runs BEFORE the LLM API call but does NOT enter the guardrail
        pipeline, so streaming is preserved.
        """
        messages = data.get("messages", [])
        if not messages:
            return data

        all_findings = []
        try:
            for msg in messages:
                content = msg.get("content", "")
                if isinstance(content, str) and content:
                    masked_content, findings = await _scan_and_mask(content)
                    if findings:
                        msg["content"] = masked_content
                        all_findings.extend(findings)
                elif isinstance(content, list):
                    # Multi-part messages: scan every text part
                    for part in content:
                        if isinstance(part, dict) and isinstance(part.get("text"), str) and part["text"]:
                            masked_part, findings = await _scan_and_mask(part["text"])
                            if findings:
                                part["text"] = masked_part
                                all_findings.extend(findings)
        except PresidioUnavailable as e:
            raise RuntimeError("PII filter unavailable; request blocked (fail closed)") from e

        # Store findings for the audit logger to pick up later.
        # Evict oldest entries if we exceed the max (leak guard).
        if len(self._request_findings) > self._MAX_FINDINGS:
            oldest_keys = list(self._request_findings.keys())[
                : len(self._request_findings) - self._MAX_FINDINGS
            ]
            for k in oldest_keys:
                self._request_findings.pop(k, None)

        if all_findings:
            call_id = data.get("litellm_call_id", id(data))
            self._request_findings[call_id] = all_findings

            # Log PII redactions immediately
            ts = datetime.now(timezone.utc).isoformat()
            metadata = data.get("metadata", {})
            request_id = metadata.get("request_id", str(call_id))
            user = (
                metadata.get("user_api_key_user_id")
                or metadata.get("user_id")
                or "anonymous"
            )
            for f in all_findings:
                pii_logger.info(json.dumps({
                    "timestamp": ts,
                    "request_id": str(request_id),
                    "user": str(user),
                    "pii_type": f.get("entity_type", "UNKNOWN"),
                    "score": round(float(f.get("score", 0)), 3),
                    "action": "masked",
                    "engine": f.get("source", "presidio"),
                }))

        return data

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        _log_event(kwargs, response_obj, start_time, end_time,
                   status="success", request_findings=self._request_findings)

    async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
        _log_event(kwargs, response_obj, start_time, end_time, status="failure",
                   error=str(kwargs.get("exception", "unknown")),
                   request_findings=self._request_findings)


# ---------------------------------------------------------------------------
# Audit Logging
# ---------------------------------------------------------------------------

def _log_event(kwargs, response_obj, start_time, end_time,
               status="success", error=None, request_findings=None):
    """Shared audit + API request logging."""

    ts = datetime.now(timezone.utc).isoformat()
    model = kwargs.get("model", "unknown")
    litellm_params = kwargs.get("litellm_params", {})
    metadata = litellm_params.get("metadata", {})

    # Check for PII findings from pre-call hook
    call_id = kwargs.get("litellm_call_id", None)
    pii_findings = []
    pii_result = "clean"
    if request_findings and call_id and call_id in request_findings:
        pii_findings = request_findings.pop(call_id)
        pii_result = "redacted"

    request_id = (
        metadata.get("request_id")
        or kwargs.get("litellm_call_id")
        or "unknown"
    )
    user = (
        metadata.get("user_api_key_user_id")
        or metadata.get("user_id")
        or "anonymous"
    )

    input_tokens = 0
    output_tokens = 0
    total_tokens = 0
    if hasattr(response_obj, "usage") and response_obj.usage:
        input_tokens = getattr(response_obj.usage, "prompt_tokens", 0) or 0
        output_tokens = getattr(response_obj.usage, "completion_tokens", 0) or 0
        total_tokens = getattr(response_obj.usage, "total_tokens", 0) or 0

    cost = kwargs.get("response_cost", 0) or 0

    duration_ms = 0
    if start_time and end_time:
        try:
            duration_ms = int((end_time - start_time).total_seconds() * 1000)
        except (TypeError, AttributeError):
            duration_ms = 0  # timestamps missing or not datetimes; log the request anyway

    # ---- audit.log ----
    audit_entry = {
        "timestamp": ts,
        "request_id": str(request_id),
        "user": str(user),
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": round(float(cost), 6),
        "pii_filter_result": pii_result,
        "pii_engine": "presidio",
        "status": status,
    }
    if error:
        audit_entry["error"] = error
    if pii_findings:
        audit_entry["pii_entities_masked"] = len(pii_findings)
    audit_logger.info(json.dumps(audit_entry))

    # ---- api-requests.log ----
    messages = kwargs.get("messages") or kwargs.get("input", [])
    response_content = ""
    if status == "success" and hasattr(response_obj, "choices") and response_obj.choices:
        choice = response_obj.choices[0]
        if hasattr(choice, "message") and hasattr(choice.message, "content"):
            response_content = choice.message.content or ""

    api_entry = {
        "timestamp": ts,
        "request_id": str(request_id),
        "user": str(user),
        "model": model,
        "prompt_messages": messages,
        "response_content": response_content,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": round(float(cost), 6),
        "pii_filter_result": pii_result,
        "pii_engine": "presidio",
        "pii_redactions": [
            {
                "type": f.get("entity_type", "UNKNOWN"),
                "score": round(float(f.get("score", 0)), 3),
                "action": "masked",
            }
            for f in pii_findings
        ],
        "status": status,
        "duration_ms": duration_ms,
    }
    if error:
        api_entry["error"] = error
    api_logger.info(json.dumps(api_entry, default=str))


# ---------------------------------------------------------------------------
# Module-level instance for the callback
# Referenced by litellm_settings.callbacks in config as pii_filter.proxy_handler_instance
# ---------------------------------------------------------------------------

proxy_handler_instance = PIIFilterCallback()
