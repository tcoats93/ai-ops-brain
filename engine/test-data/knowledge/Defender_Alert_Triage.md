# Defender for Endpoint alert triage
1. Read the process tree: parent, command line, and file hash.
2. Check whether the hash matches an approved IT script.
3. Approved script: suppress the alert scoped to that hash only, never by path alone.
4. Unknown: isolate the device and escalate to security.
