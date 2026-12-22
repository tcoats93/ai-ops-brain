# AI Ops Brain — Security Notes

## Current Security Posture (MVP / Prototype)

### What's Implemented
- **PII filter (Microsoft Presidio):** NLP-based pre-request scanning, called from a LiteLLM callback (`pii_filter.py`) so streaming still works. A regex backstop (`pii_regex.py`) catches emails, phone numbers and SSNs that Presidio's validators drop. The filter fails closed: if Presidio is down, the request is blocked, not sent unscanned. Detects and masks 7 IT ops–relevant entity types: names (PERSON), SSNs (US_SSN), email addresses, phone numbers, credit card numbers, IP addresses, and organizations. Entity selection is tuned for IT operations text — high false-positive recognizers (US_DRIVER_LICENSE, MEDICAL_LICENSE) are excluded. Confidence score thresholds are set per entity type with a global 0.5 floor to minimize false positives. Runs as two dedicated containers (presidio-analyzer + presidio-anonymizer) with spaCy en_core_web_lg NLP model. Every detection is logged with entity type, confidence score, and action taken.
- **Data classification:** 3-tier system (LOCAL_ONLY, SANITIZED_OK, PUBLIC) defines what data can leave the machine. MVP demonstrates the architecture; production enforces routing.
- **Audit logging:** every API request logged with metadata (timestamp, user, model, tokens, cost, PII engine, entity detections with confidence scores). Separate full-content log for compliance review.
- **Network isolation:** all services bound to localhost only (127.0.0.1). Not accessible from the network.
- **Webhook authentication:** n8n webhooks require API key header (see [Webhook Auth Setup](#webhook-authentication-setup) below).
- **Rate limiting:** max 5 concurrent requests, $10/month budget cap, 60-second timeout.
- **Container resource limits:** memory and CPU capped per container (6 containers total, ~6.5GB stack).
- **API key management:** stored in .env file (not in docker-compose or source code).

### What's Documented for Phase 1 (Not Yet Built)
- **Authentication:** Phase 1 adds Active Directory LDAP integration. Phase 2 adds Azure AD SSO with MFA. MVP uses Open WebUI admin account + localhost-only binding (physical access required).
- **HTTPS/TLS:** not required for localhost-only demo. Phase 1 adds TLS termination.
- **Secrets management:** Phase 1 moves to Docker secrets. Production uses HashiCorp Vault or Azure Key Vault.
- **PII detection upgrade:** COMPLETED (Phase 0). Microsoft Presidio NLP engine integrated, replacing the original regex filter.
- **Encryption at rest:** standard practice, well-understood. BitLocker on host, encrypted Docker volumes in production.
- **Input validation:** prompt injection protection added in Phase 1 via LiteLLM guardrails.

### API Data Flow
1. User types a question in Open WebUI (localhost:3000)
2. Open WebUI sends to LiteLLM (internal Docker network)
3. The `pii_filter.py` callback sends every message (system prompt and retrieved context included) to presidio-analyzer for NLP-based entity detection
4. Detected PII entities are masked by presidio-anonymizer (e.g., "John Smith" becomes `<PERSON>`, SSNs become `<US_SSN>`)
5. Masked prompt + RAG context goes to the model: local Ollama by default, or the Claude API over TLS if selected
6. Response comes back through LiteLLM
7. Audit callback logs the request, response, and all PII detections (entity types, confidence scores)
8. Response displayed in Open WebUI

With the default local model, nothing leaves the machine at all. With Claude selected, only masked text does.

### Found and fixed during the demo run
- Presidio caught the canary name but missed `dana.whitfield@northwind.example` (non-public TLD fails its validator) and `555-0142` (7-digit number). Fix: regex backstop merged into Presidio's findings. Proven by `testing/demo-check.py` and `tests/test_pii_regex.py`.
- The original filter failed open: if Presidio was unreachable it sent the text unscanned, and an anonymizer error returned the original text. Fix: fail closed, and mask locally if the anonymizer fails.
- Multi-part (list) message content was skipped. Fix: every text part is scanned.

### Known Limitations (MVP)
- NLP-based PII detection has confidence thresholds — edge cases with low confidence may pass through (tunable per entity type)
- Presidio validates SSN format (rejects known fake/sequential numbers like 123-45-6789 — this is correct behavior, not a bug)
- No role-based access control (single admin user)
- No HTTPS on localhost connections (mitigated by localhost-only binding)
- Test data only — no real company data in the system
- Docker Desktop is not production infrastructure

### Rollback Plan
`docker compose -p ai-ops-brain down -v` removes containers and volumes. The demo data lives in `engine/test-data` in this repo.

---

## Webhook Authentication Setup

n8n webhook authentication must be configured through the n8n UI (the n8n REST API is not enabled in the current docker-compose configuration).

### Option 1: Header Auth via n8n UI (Preferred)

**Step 1 — Create the Header Auth credential:**
1. Open n8n at http://localhost:5678
2. Go to **Settings** (gear icon, bottom-left) → **Credentials**
3. Click **Add Credential**
4. Search for and select **Header Auth**
5. Set:
   - **Name:** `Webhook API Key`
   - **Header Name:** `X-API-Key`
   - **Header Value:** `ai-ops-webhook-key-2026`
6. Click **Save**

**Step 2 — Apply auth to the Webhook node:**
1. Open the **Alert Processor** workflow
2. Double-click the **Webhook** node to open its settings
3. Under **Authentication**, change from **None** to **Header Auth**
4. In the **Credential for Header Auth** dropdown, select **Webhook API Key** (created in Step 1)
5. Click **Save** on the node, then **Save** the workflow

**Step 3 — Test:**
- Run `test-alert.ps1` (includes the `X-API-Key` header) — should return a success response
- Test without header: `Invoke-RestMethod -Uri "http://localhost:5678/webhook/alert" -Method POST -Body '{"test":true}' -ContentType "application/json"` — should return **401 Unauthorized**

### Option 2: Code Node Validation (Fallback)

If Header Auth isn't available or behaves unexpectedly, add a **Code** node immediately after the Webhook node:

1. In the Alert Processor workflow, add a **Code** node between the Webhook and the next node
2. Set language to **JavaScript** and paste:

```javascript
const apiKey = $input.first().json.headers['x-api-key'];
const expectedKey = 'ai-ops-webhook-key-2026';

if (apiKey !== expectedKey) {
  throw new Error('Unauthorized: invalid or missing API key');
}

// Pass through the original webhook data
return $input.all();
```

3. Connect: Webhook → Code (auth check) → rest of workflow
4. Save and activate

**Note:** Option 2 returns a 500 error (not 401) because n8n Code nodes can't set HTTP response codes directly. Option 1 is cleaner.

---

## Key Rotation

When rotating the webhook API key:
1. Update the `X-API-Key` header value in the n8n Header Auth credential (Settings → Credentials)
2. Update `$headers` in `test-alert.ps1`
3. Update any Zabbix notification templates that call this webhook
4. Test both authenticated and unauthenticated requests
