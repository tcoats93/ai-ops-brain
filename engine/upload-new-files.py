#!/usr/bin/env python3
"""
Incremental file uploader for AI Ops Brain knowledge base.

Uploads ONLY new test-data files that are not already in the Open WebUI knowledge base.
Much faster than a full rebuild (~30 seconds vs 30 minutes).

Usage (run from engine/ directory):
  docker exec ai-ops-open-webui python /app/test-data/../upload-new-files.py

Or from host:
  docker exec ai-ops-open-webui python /app/upload-new-files.py
"""

import json
import mimetypes
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE_URL = "http://localhost:8080"
ADMIN_EMAIL = "admin@aiops.local"
ADMIN_PASS = os.environ.get("AIOPS_DEMO_PASSWORD", "demo2026!")  # localhost demo only
KNOWLEDGE_NAME = "IT Operations Knowledge Base"
TEST_DATA_DIR = "/app/test-data"


def api(path, payload=None, token=None, method=None):
    url = BASE_URL + path
    data = json.dumps(payload).encode("utf-8") if payload else None
    if not method:
        method = "POST" if data else "GET"
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        return {"error": True, "status": e.code, "detail": e.read().decode("utf-8", errors="replace")[:200]}
    except Exception as e:
        return {"error": True, "detail": str(e)}


def upload_one_file(filepath, token):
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
    except Exception as e:
        print(f"    [!!] Upload failed for {filename}: {e}")
        return None


def main():
    print()
    print("  ========================================")
    print("   AI Ops Brain - Incremental File Upload")
    print("  ========================================")
    print()

    # Step 1: Authenticate
    print("  Step 1: Authenticating...", flush=True)
    result = api("/api/v1/auths/signin", {"email": ADMIN_EMAIL, "password": ADMIN_PASS})
    token = result.get("token")
    if not token:
        # Try signup in case this is a fresh instance
        result = api("/api/v1/auths/signup", {"name": "Admin", "email": ADMIN_EMAIL, "password": ADMIN_PASS})
        token = result.get("token")
    if not token:
        print(f"    [!!] Authentication failed: {str(result)[:200]}")
        sys.exit(1)
    print("    [OK] Authenticated", flush=True)

    # Step 2: Get existing file list
    print("  Step 2: Checking existing files...", flush=True)
    existing_names = set()
    page = 1
    while True:
        r = api(f"/api/v1/files/?page={page}", token=token, method="GET")
        items = r.get("items", [])
        for f in items:
            existing_names.add(f.get("filename", f.get("meta", {}).get("name", "")))
        if len(items) < 50:
            break
        page += 1
    print(f"    [OK] {len(existing_names)} files already in knowledge base", flush=True)

    # Step 3: Find new files on disk
    print("  Step 3: Scanning test-data for new files...", flush=True)
    new_files = []
    for root, dirs, fnames in os.walk(TEST_DATA_DIR):
        dirs[:] = [d for d in dirs if d != "_answers"]
        for fn in sorted(fnames):
            if fn.endswith(".md") and fn != "Test_Data_Index.md":
                if fn not in existing_names:
                    new_files.append(os.path.join(root, fn))

    if not new_files:
        print("    [OK] No new files to upload. Knowledge base is up to date.")
        print()
        return

    print(f"    Found {len(new_files)} new files to upload:", flush=True)
    for fp in new_files:
        print(f"      - {os.path.basename(fp)}")
    print()

    # Step 4: Upload new files
    print("  Step 4: Uploading new files...", flush=True)
    uploaded_ids = []
    errors = 0
    for i, fp in enumerate(new_files, 1):
        fn = os.path.basename(fp)
        print(f"    [{i}/{len(new_files)}] {fn}", end="", flush=True)
        fid = upload_one_file(fp, token)
        if fid:
            uploaded_ids.append(fid)
            print(" -> OK", flush=True)
        else:
            errors += 1
            print(" -> FAILED", flush=True)

    print()
    print(f"    [OK] {len(uploaded_ids)}/{len(new_files)} uploaded (errors: {errors})", flush=True)

    if not uploaded_ids:
        print("    [!!] No files uploaded successfully. Nothing to link.")
        sys.exit(1)

    # Step 5: Find knowledge collection
    print("  Step 5: Finding knowledge collection...", flush=True)
    result = api("/api/v1/knowledge/", token=token, method="GET")
    knowledge_id = None
    for k in result.get("items", []):
        if k.get("name") == KNOWLEDGE_NAME:
            knowledge_id = k["id"]
            break

    if not knowledge_id:
        print(f"    [!!] Knowledge collection '{KNOWLEDGE_NAME}' not found!")
        print("    Run setup-demo.py first to create the collection.")
        sys.exit(1)
    print(f"    [OK] Found collection: {knowledge_id[:12]}", flush=True)

    # Step 6: Link new files to knowledge collection
    print("  Step 6: Linking new files to knowledge collection...", flush=True)
    linked = 0
    for fid in uploaded_ids:
        result = api(f"/api/v1/knowledge/{knowledge_id}/file/add", {"file_id": fid}, token=token)
        if not result.get("error"):
            linked += 1
        else:
            print(f"    [!!] Failed to link {fid[:12]}: {str(result)[:100]}")

    print(f"    [OK] {linked}/{len(uploaded_ids)} files linked", flush=True)

    # Done
    print()
    print("  ========================================")
    print(f"   Done! {linked} new files added to knowledge base")
    print("  ========================================")
    print()
    print(f"  Total files in knowledge base: {len(existing_names) + linked}")
    print()
    print("  IMPORTANT: After verifying the new data works,")
    print("  re-export the seed tar to include these files:")
    print()
    print("    docker run --rm -v ai-ops-owui-data:/data -v \"%CD%\":/out alpine \\")
    print("      sh -c \"tar cf /out/owui-seed.tar -C /data .\"")
    print()


if __name__ == "__main__":
    main()
