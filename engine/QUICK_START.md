# Quick start

## Requirements
- Windows 10/11 with Docker Desktop (WSL 2 backend), 12 GB RAM for Docker
- [Ollama](https://ollama.com) running on the host
- No API key needed for the default local model

## Run it
1. `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`
2. Copy `engine/.env.example` to `engine/.env` and set the two random keys
3. Double-click **Start AI Ops Brain.bat**, or from `engine/`: `docker compose -p ai-ops-brain up -d`
4. Load the demo data and create the model: `docker exec ai-ops-open-webui python /app/setup-demo.py`
5. Open http://localhost:3000 and sign in with the demo admin printed by step 4

## Try these
- "Why did the timesheet app and the scanners fail on October 6?" (should link TICK-2041 to 2045)
- "Backups for the file server failed. What do I check first?" (should cite Credential_Rotation.md)
- Paste TICK-2056 and ask for next steps, then check `engine/logs/pii-redactions.log`

## Use Claude instead of the local model
Set `AIOPS_BASE_MODEL=claude-sonnet` and `ANTHROPIC_API_KEY=` in `.env`, then rerun step 4.
A $10 / 30-day budget cap is set in `litellm-config.yaml`.

## Stop or remove
- **Stop AI Ops Brain.bat** stops the containers and keeps data
- **Uninstall AI Ops Brain.bat** removes containers and the `ai-ops-brain-owui-data` volume
