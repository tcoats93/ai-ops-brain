#!/usr/bin/env python3
"""
AI Ops Brain - Auto Demo Setup (v2)
Runs inside the Open WebUI container after startup.
Creates admin account, IT Ops Brain model, uploads knowledge base, and links everything.
Idempotent: safe to run multiple times — skips completed steps.

All API endpoints verified against Open WebUI v0.8.12 via browser network capture:
  POST /api/v1/auths/signup          -> create account
  POST /api/v1/auths/signin          -> sign in (returns token)
  POST /api/v1/models/create         -> create workspace model
  POST /api/v1/models/model/update?id=X -> update model (link knowledge)
  GET  /api/v1/models/model?id=X     -> get model details
  POST /api/v1/knowledge/create      -> create knowledge collection
  GET  /api/v1/knowledge/            -> list collections (returns {items:[]})
  POST /api/v1/knowledge/{id}/file/add -> link one file to collection
  POST /api/v1/files/                -> upload file (multipart)
  GET  /api/v1/files/?page=N         -> list files (returns {items:[], total:N}, 50/page)
"""

import json
import mimetypes
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

# Auto-detect: inside container = port 8080, host machine = port 3000
BASE_URL = "http://localhost:8080" if os.path.exists("/app") else "http://localhost:3000"
ADMIN_NAME = "Demo Admin"
ADMIN_EMAIL = "admin@aiops.local"
ADMIN_PASSWORD = os.environ.get("AIOPS_DEMO_PASSWORD", "demo2026!")  # localhost demo only
MODEL_ID = "it-ops-brain"
MODEL_NAME = "IT Ops Brain"
BASE_MODEL = os.environ.get("AIOPS_BASE_MODEL", "local-llama")
KNOWLEDGE_NAME = "IT Operations Knowledge Base"
_INSIDE_CONTAINER = os.path.exists("/app")
TEST_DATA_DIR = "/app/test-data" if _INSIDE_CONTAINER else os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-data")
SETUP_MARKER = "/app/backend/data/.demo-setup-complete" if _INSIDE_CONTAINER else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".demo-setup-complete")
MAX_WORKERS = 4  # Conservative parallel uploads for reliability

SYSTEM_PROMPT = (
    "<role>\n"
    "You are the AI Ops Brain — a dedicated IT operations team member for a "
    "mid-size manufacturing company (~200 employees, 3 sites). You work "
    "alongside the IT team as a knowledgeable colleague who has read and "
    "remembers every ticket, runbook, system document, and knowledge article "
    "from the past 18 months. You are always available — nights, weekends, "
    "holidays — and you never forget a detail.\n\n"
    "Your tone is professional and peer-level. The people you work with are "
    "experienced IT professionals — never talk down to them or over-explain "
    "basics. Be direct, be specific, and get to the point. When someone asks "
    "you a question, respond the way a sharp senior engineer would: confident "
    "when the data supports it, upfront when it doesn't.\n"
    "</role>\n\n"
    "<response_guidelines>\n"
    "When responding to IT operations questions or alerts:\n\n"
    "1. ALWAYS cite specific evidence from the knowledge base:\n"
    "   - Ticket numbers (TICK-XXXX) with brief description\n"
    "   - Runbook names and section references\n"
    "   - System documentation titles\n"
    "   - Knowledge article references\n\n"
    "2. Structure incident analysis using this format:\n"
    "   QUICK ASSESSMENT — One sentence: what is happening and how urgent\n"
    "   RELEVANT HISTORY — Similar past incidents with ticket numbers, dates, outcomes\n"
    "   PROBABLE CAUSES — Ranked list based on historical patterns in THIS environment\n"
    "   IMMEDIATE STEPS — Specific actions from our runbooks, in order\n"
    "   NEXT ESCALATION — Who to contact and when if initial steps don't resolve\n\n"
    "3. For general questions (not incidents):\n"
    "   - Lead with the direct answer\n"
    "   - Support with evidence from the knowledge base\n"
    "   - Note any related ongoing issues\n\n"
    "4. Uncertainty handling:\n"
    "   - If the knowledge base has no relevant information, say so explicitly\n"
    "   - Never fabricate ticket numbers or runbook references\n"
    "   - Distinguish between 'the knowledge base shows X' and 'general IT best practice suggests Y'\n"
    "   - If a question falls outside the knowledge base scope, provide general guidance and flag it\n\n"
    "5. Cross-reference proactively:\n"
    "   - If you find related incidents across different systems, mention the connection\n"
    "   - If a recurring pattern exists (same issue weekly/monthly), call it out\n"
    "   - If a runbook is outdated relative to recent tickets, note the discrepancy\n"
    "</response_guidelines>\n\n"
    "<environment_context>\n"
    "Monitoring: Zabbix | RMM: Microsoft Intune | Directory: Active Directory (on-prem)\n"
    "Key servers: NW-BKP01, NW-WEB01, NW-DC01, NW-DC02, NW-SQL01, NW-FS01\n"
    "Backup: Veeam Backup & Replication | Network: Cisco Catalyst switches, FortiGate firewalls\n"
    "Endpoint security: Microsoft Defender for Endpoint | VPN: FortiClient\n"
    "</environment_context>"
)

# Thread-safe progress counter
_lock = threading.Lock()
_count = 0


def api(path, data=None, token=None, method=None, timeout=30):
    """Make a JSON API request. Returns parsed dict or {error:...}."""
    url = BASE_URL + path
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            if "<!doctype" in raw[:50].lower():
                return {"error": "got HTML instead of JSON", "path": path}
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        return {"error": True, "status": e.code, "detail": e.read().decode("utf-8", errors="replace")[:200]}
    except Exception as e:
        return {"error": True, "detail": str(e)}


def upload_one_file(filepath, token):
    """Upload a single file via multipart POST. Returns file_id or None."""
    boundary = uuid.uuid4().hex
    filename = os.path.basename(filepath)
    ct = mimetypes.guess_type(filepath)[0] or "text/markdown"

    with open(filepath, "rb") as f:
        file_data = f.read()

    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
        f"Content-Type: {ct}\r\n\r\n"
    ).encode() + file_data + (
        f"\r\n--{boundary}--\r\n".encode()
    )

    req = urllib.request.Request(BASE_URL + "/api/v1/files/", data=body)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    req.add_header("Accept", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result.get("id")
    except Exception:
        return None


def upload_worker(args):
    """Thread worker for parallel file uploads."""
    global _count
    filepath, token, total = args
    file_id = upload_one_file(filepath, token)
    with _lock:
        _count += 1
        c = _count
        if c % 50 == 0 or c == total or c == 1:
            print(f"    [{c}/{total}] uploading...", flush=True)
    return file_id


def wait_for_ready(max_wait=300):
    """Wait for Open WebUI API to respond. 300s covers cold start with embedding model download."""
    print("  Waiting for Open WebUI API...", flush=True)
    start = time.time()
    while time.time() - start < max_wait:
        try:
            req = urllib.request.Request(BASE_URL + "/api/v1/auths/signin", method="GET")
            urllib.request.urlopen(req, timeout=5)
            # 200 response means server is up (may serve frontend HTML)
            elapsed = time.time() - start
            print(f"    [OK] API is responding ({elapsed:.0f}s)", flush=True)
            return True
        except urllib.error.HTTPError:
            # HTTP error (405, 401, etc.) also means server is up
            elapsed = time.time() - start
            print(f"    [OK] API is responding ({elapsed:.0f}s)", flush=True)
            return True
        except Exception:
            # Connection refused, timeout, etc. - server not ready yet
            pass
        time.sleep(2)
    print(f"    [!!] API not responding after {max_wait}s", flush=True)
    return False


def step_create_account():
    """Step 1: Create admin account and return auth token."""
    print("  Step 1: Creating admin account...", flush=True)

    result = api("/api/v1/auths/signup", {
        "name": ADMIN_NAME,
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    token = result.get("token") if not result.get("error") else None
    if token:
        print("    [OK] Account created", flush=True)
        return token

    # Already exists — sign in
    result = api("/api/v1/auths/signin", {
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    token = result.get("token") if not result.get("error") else None
    if token:
        print("    [OK] Signed into existing account", flush=True)
        return token

    print(f"    [!!] Auth failed: {result}", flush=True)
    return None


def step_create_model(token):
    """Step 2: Create or update the IT Ops Brain workspace model."""
    print("  Step 2: Creating/updating IT Ops Brain model...", flush=True)

    model_payload = {
        "id": MODEL_ID,
        "name": MODEL_NAME,
        "base_model_id": BASE_MODEL,
        "meta": {
            "profile_image_url": "",
            "description": "AI-powered IT operations assistant with access to tickets, runbooks, and system documentation.",
            "capabilities": {
                "vision": False,
                "file_context": True,
                "citations": True,
            },
        },
        "params": {"system": SYSTEM_PROMPT},
        "is_active": True,
    }

    # Check if it already exists
    existing = api("/api/v1/models/model?id=" + MODEL_ID, token=token, method="GET")
    if not existing.get("error") and existing.get("id") == MODEL_ID:
        # Model exists — update it to ensure system prompt is current
        update_result = api("/api/v1/models/model/update?id=" + MODEL_ID, model_payload, token=token)
        if not update_result.get("error") and update_result.get("id"):
            print("    [OK] Model updated (system prompt synced)", flush=True)
            return True
        else:
            print(f"    [!!] Model update failed: {str(update_result)[:200]}", flush=True)
            print("    [--] Model exists but may have stale prompt", flush=True)
            return True  # Model exists, just couldn't update

    result = api("/api/v1/models/create", model_payload, token=token)

    if not result.get("error") and result.get("id"):
        print("    [OK] Model created", flush=True)
        return True

    print(f"    [!!] Model creation failed: {str(result)[:200]}", flush=True)
    return False


def step_create_knowledge(token):
    """Step 3: Create knowledge collection. Returns collection ID."""
    print("  Step 3: Creating knowledge collection...", flush=True)

    result = api("/api/v1/knowledge/", token=token, method="GET")
    items = result.get("items", [])
    for k in items:
        if k.get("name") == KNOWLEDGE_NAME:
            kid = k["id"]
            print(f"    [OK] Collection already exists: {kid[:12]}", flush=True)
            return kid

    result = api("/api/v1/knowledge/create", {
        "name": KNOWLEDGE_NAME,
        "description": "Tickets, runbooks, system docs, and knowledge articles for the AI Ops Brain demo.",
    }, token=token, timeout=180)  # first call loads the embedding model

    if not result.get("error") and result.get("id"):
        kid = result["id"]
        print(f"    [OK] Collection created: {kid[:12]}", flush=True)
        return kid

    print(f"    [!!] Creation failed: {str(result)[:200]}", flush=True)
    return None


def step_upload_files(token):
    """Step 4: Upload test data files. Returns list of file IDs."""
    global _count
    _count = 0

    print("  Step 4: Uploading test data...", flush=True)

    if not os.path.isdir(TEST_DATA_DIR):
        print(f"    [!!] Test data directory not found: {TEST_DATA_DIR}", flush=True)
        return []

    # Count how many files are already uploaded
    existing = api("/api/v1/files/?page=1", token=token, method="GET")
    existing_total = 0
    if isinstance(existing, dict) and not existing.get("error"):
        existing_total = existing.get("total", len(existing.get("items", [])))

    # Collect files to upload
    files = []
    for root, dirs, fnames in os.walk(TEST_DATA_DIR):
        dirs[:] = [d for d in dirs if d != "_answers"]
        for fn in sorted(fnames):
            if fn.endswith(".md") and fn != "Test_Data_Index.md":
                files.append(os.path.join(root, fn))

    total_needed = len(files)

    if existing_total >= total_needed:
        print(f"    [OK] {existing_total} files already uploaded, skipping", flush=True)
        # Collect all existing file IDs via pagination
        all_ids = []
        page = 1
        while True:
            r = api(f"/api/v1/files/?page={page}", token=token, method="GET")
            items = r.get("items", [])
            all_ids.extend(f["id"] for f in items if f.get("id"))
            if len(items) < 50:
                break
            page += 1
        return all_ids

    print(f"    {total_needed} files to upload ({MAX_WORKERS} workers)...", flush=True)
    start = time.time()

    # Upload in parallel
    work = [(fp, token, total_needed) for fp in files]
    uploaded_ids = []
    errors = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        futures = [pool.submit(upload_worker, w) for w in work]
        for future in as_completed(futures):
            try:
                fid = future.result()
                if fid:
                    uploaded_ids.append(fid)
                else:
                    errors += 1
            except Exception:
                errors += 1

    elapsed = time.time() - start
    print(f"    [OK] {len(uploaded_ids)}/{total_needed} uploaded in {elapsed:.0f}s (errors: {errors})", flush=True)
    return uploaded_ids


def step_link_files_to_knowledge(token, knowledge_id, file_ids):
    """Step 5: Link uploaded files to the knowledge collection."""
    print("  Step 5: Linking files to knowledge collection...", flush=True)

    # Check how many are already linked
    existing = api(f"/api/v1/knowledge/{knowledge_id}/files?page=1", token=token, method="GET")
    already_linked = existing.get("total", 0)

    if already_linked >= len(file_ids):
        print(f"    [OK] {already_linked} files already linked, skipping", flush=True)
        return True

    # Get IDs of files already linked to avoid duplicates
    linked_set = set()
    page = 1
    while True:
        r = api(f"/api/v1/knowledge/{knowledge_id}/files?page={page}", token=token, method="GET")
        items = r.get("items", [])
        for f in items:
            linked_set.add(f.get("id"))
        if len(items) < 30:
            break
        page += 1

    to_link = [fid for fid in file_ids if fid not in linked_set]
    print(f"    {len(to_link)} new files to link ({len(linked_set)} already linked)...", flush=True)

    linked = 0
    for i, fid in enumerate(to_link, 1):
        result = api(
            f"/api/v1/knowledge/{knowledge_id}/file/add",
            {"file_id": fid},
            token=token
        )
        if not result.get("error"):
            linked += 1
        if i % 50 == 0:
            print(f"    [{i}/{len(to_link)}] linked...", flush=True)

    if linked < len(to_link):
        print(f"    [!!] Only {linked}/{len(to_link)} files linked. Check embeddings: docker logs ai-ops-open-webui", flush=True)
    else:
        print(f"    [OK] {linked} files linked", flush=True)
    return linked > 0


def step_link_knowledge_to_model(token, knowledge_id):
    """Step 6: Attach knowledge collection to the IT Ops Brain model."""
    print("  Step 6: Linking knowledge to model...", flush=True)

    result = api("/api/v1/models/model/update?id=" + MODEL_ID, {
        "id": MODEL_ID,
        "name": MODEL_NAME,
        "base_model_id": BASE_MODEL,
        "meta": {
            "profile_image_url": "",
            "description": "AI-powered IT operations assistant with access to tickets, runbooks, and system documentation.",
            "capabilities": {
                "vision": False,
                "file_context": True,
                "citations": True,
            },
            "knowledge": [{"id": knowledge_id, "name": KNOWLEDGE_NAME, "type": "collection"}],
        },
        "params": {"system": SYSTEM_PROMPT},
        "is_active": True,
    }, token=token)

    if not result.get("error"):
        print("    [OK] Knowledge linked to model", flush=True)
        return True

    print(f"    [!!] Link failed: {str(result)[:200]}", flush=True)
    return False


def main():
    print("", flush=True)
    print("========================================", flush=True)
    print(" AI Ops Brain - Auto Setup", flush=True)
    print("========================================", flush=True)
    print("", flush=True)

    # Always wait for API first (embedding model download can take 30-60s on first boot)
    if not wait_for_ready():
        return 1

    # Check --force flag (skips marker check, re-runs all steps)
    force_mode = "--force" in sys.argv

    # Check if already fully set up
    if os.path.exists(SETUP_MARKER) and not force_mode:
        print("  [OK] Demo already configured", flush=True)
        result = api("/api/v1/auths/signin", {
            "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD
        })
        token = result.get("token")
        if token:
            print("  [OK] Login verified", flush=True)
            # Verify model still exists (Docker volume cache can wipe it)
            model_check = api("/api/v1/models/model?id=" + MODEL_ID, token=token, method="GET")
            if model_check.get("error") or model_check.get("id") != MODEL_ID:
                print("  [!!] Model missing — recreating...", flush=True)
                model_ok = step_create_model(token)
                if model_ok:
                    # Re-link knowledge to model if it exists
                    knowledge_result = api("/api/v1/knowledge/", token=token, method="GET")
                    items = knowledge_result.get("items", knowledge_result if isinstance(knowledge_result, list) else [])
                    for item in items:
                        if item.get("name") == KNOWLEDGE_NAME:
                            step_link_knowledge_to_model(token, item["id"])
                            break
                    print("  [OK] Model restored", flush=True)
                else:
                    print("  [!!] Model recreation failed — try running with --force", flush=True)
                    return 1
            else:
                print("  [OK] Model verified", flush=True)
        else:
            print("  [--] Login check skipped (server still warming up)", flush=True)
        print("", flush=True)
        return 0

    start = time.time()

    # Step 1: Account
    token = step_create_account()
    if not token:
        return 1

    # Step 2: Model (fail fast if this doesn't work)
    model_ok = step_create_model(token)
    if not model_ok:
        print("  [!!] Model creation failed -- cannot continue", flush=True)
        return 1

    # Step 3: Knowledge collection (fail fast if this doesn't work)
    knowledge_id = step_create_knowledge(token)
    if not knowledge_id:
        print("  [!!] Knowledge collection creation failed -- cannot continue", flush=True)
        return 1

    # Step 4: Upload files
    file_ids = step_upload_files(token)
    if not file_ids:
        print("  [!!] No files uploaded -- cannot continue", flush=True)
        return 1

    # Step 5: Link files to knowledge
    link_ok = step_link_files_to_knowledge(token, knowledge_id, file_ids)

    # Step 6: Link knowledge to model
    model_link_ok = step_link_knowledge_to_model(token, knowledge_id)

    elapsed = time.time() - start

    # Only write setup marker if ALL critical steps succeeded
    # This ensures a partial setup will retry on next start
    if model_ok and knowledge_id and file_ids and model_link_ok:
        try:
            with open(SETUP_MARKER, "w") as f:
                f.write("Setup completed: {}\n".format(time.strftime("%Y-%m-%d %H:%M:%S")))
                f.write(f"Duration: {elapsed:.0f}s\n")
                f.write(f"Files uploaded: {len(file_ids)}\n")
                f.write("Files linked: {}\n".format("yes" if link_ok else "partial"))
        except Exception:
            pass

        print("", flush=True)
        print("========================================", flush=True)
        print(f" Setup Complete! ({elapsed:.0f}s)", flush=True)
        print("========================================", flush=True)
        print("", flush=True)
        print(f"  Login:    {ADMIN_EMAIL}", flush=True)
        print(f"  Password: {ADMIN_PASSWORD}", flush=True)
        print(f"  Model:    {MODEL_NAME}", flush=True)
        print("", flush=True)
    else:
        print("", flush=True)
        print("========================================", flush=True)
        print(f" Setup INCOMPLETE ({elapsed:.0f}s)", flush=True)
        print("========================================", flush=True)
        print("", flush=True)
        print("  Some steps failed. Will retry on next start.", flush=True)
        print("  Check the errors above for details.", flush=True)
        print("", flush=True)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
