@echo off
title AI Ops Brain - Demo Tools
color 0A

:MENU
cls
echo.
echo  ==========================================
echo   AI Ops Brain - Demo Tools
echo  ==========================================
echo.
echo   [1] Pre-Flight Check (run before demo)
echo   [2] Show PII Redaction Log
echo   [3] Show API Request Log (PROOF - what Claude received)
echo   [4] Show Audit Log (last 10 entries)
echo   [5] Show Container Health
echo   [6] Fix Model (re-register IT Ops Brain if missing)
echo   [7] Exit
echo.
set /p choice="  Select option: "

if "%choice%"=="1" goto PREFLIGHT
if "%choice%"=="2" goto PII
if "%choice%"=="3" goto APILOG
if "%choice%"=="4" goto AUDIT
if "%choice%"=="5" goto HEALTH
if "%choice%"=="6" goto FIXMODEL
if "%choice%"=="7" exit
goto MENU

:PREFLIGHT
cls
echo.
echo  === PRE-FLIGHT CHECK ===
echo  (Checking live status right now...)
echo.
echo  Checking containers...
echo.

docker ps --format "table {{.Names}}\t{{.Status}}" --filter "name=ai-ops" 2>nul
if errorlevel 1 (
    echo.
    echo  [FAIL] Docker is not running or containers are down.
    echo         Run Start.bat first, then try again.
    echo.
    echo  TIP: Select [1] again to re-check after starting Docker.
    pause
    goto MENU
)

echo.
echo  Checking Open WebUI...
curl -s -o nul -w "  Open WebUI:  HTTP %%{http_code}\n" http://localhost:3000 2>nul
if errorlevel 1 echo   Open WebUI:  [FAIL] Not responding

echo  Checking LiteLLM...
curl -s -o nul -w "  LiteLLM:     HTTP %%{http_code}\n" http://localhost:4000/health/liveliness 2>nul
if errorlevel 1 echo   LiteLLM:     [FAIL] Not responding

echo  Checking Presidio Analyzer...
curl -s -o nul -w "  Presidio-A:  HTTP %%{http_code}\n" http://localhost:5002/health 2>nul
if errorlevel 1 echo   Presidio-A:  [FAIL] Not responding

echo  Checking Presidio Anonymizer...
curl -s -o nul -w "  Presidio-N:  HTTP %%{http_code}\n" http://localhost:5001/health 2>nul
if errorlevel 1 echo   Presidio-N:  [FAIL] Not responding

echo  Checking Qdrant...
curl -s -o nul -w "  Qdrant:      HTTP %%{http_code}\n" http://localhost:6333/healthz 2>nul
if errorlevel 1 echo   Qdrant:      [FAIL] Not responding

echo  Checking n8n...
curl -s -o nul -w "  n8n:         HTTP %%{http_code}\n" http://localhost:5678/healthz 2>nul
if errorlevel 1 echo   n8n:         [FAIL] Not responding

echo.
echo  Checking IT Ops Brain model...
REM Model endpoint requires auth - use specific model lookup (list endpoint returns HTML in v0.8.12)
docker exec ai-ops-open-webui python3 -c "import urllib.request,json;r=urllib.request.urlopen(urllib.request.Request('http://localhost:8080/api/v1/auths/signin',data=json.dumps({'email':'admin@aiops.local','password':'demo2026!'}).encode(),headers={'Content-Type':'application/json'}));t=json.loads(r.read())['token'];r2=urllib.request.urlopen(urllib.request.Request('http://localhost:8080/api/v1/models/model?id=it-ops-brain',headers={'Authorization':'Bearer '+t}));d=json.loads(r2.read());print('MODEL_FOUND' if d.get('id')=='it-ops-brain' else 'MODEL_MISSING')" 2>nul | findstr "MODEL_FOUND" >nul
if errorlevel 1 (
    echo  Model:       [FAIL] IT Ops Brain model not found
    echo.
    echo  ^^^ To fix: select [6] from the menu to re-register the model.
) else (
    echo  Model:       [OK] IT Ops Brain found
)

echo.
echo  ==========================================
echo   Pre-flight complete. Review above.
echo   If anything shows [FAIL], wait 30s and
echo   select [1] again - each check runs live.
echo  ==========================================
echo.
pause
goto MENU

:PII
cls
echo.
echo  === PII REDACTION LOG (Presidio NLP Engine) ===
echo  (Pulling live from container right now...)
echo  (Most recent entries - proves PII is caught before leaving network)
echo  (Engine: Microsoft Presidio with spaCy NLP — detects names, SSNs, emails, IPs, credit cards, and more)
echo.
docker exec ai-ops-litellm tail -20 /app/logs/pii-redactions.log 2>nul
if errorlevel 1 (
    echo.
    echo  [INFO] No PII redactions logged yet, or container not running.
    echo         Send a test query with fake PII to generate entries.
)
echo.
pause
goto MENU

:APILOG
cls
echo.
echo  === API REQUEST LOG - PROOF OF PII REMOVAL ===
echo  (Pulling live from container right now...)
echo  (Shows the ACTUAL message Claude received - PII replaced with ^<ENTITY_TYPE^>)
echo.
docker exec ai-ops-litellm sh -c "grep -E '<US_SSN>|<PERSON>|<EMAIL_ADDRESS>|<IP_ADDRESS>' /app/logs/api-requests.log | tail -1" 2>nul
if errorlevel 1 (
    echo.
    echo  [INFO] No PII-redacted API requests found yet, or container not running.
    echo         Run the PII test query first, then check again.
)
echo.
echo  Above shows the last API request where Presidio masked PII.
echo  Look for ^<PERSON^>, ^<US_SSN^>, ^<EMAIL_ADDRESS^>, ^<IP_ADDRESS^> in the prompt_messages.
echo  This proves the original PII was replaced BEFORE it reached Claude.
echo  (Powered by Microsoft Presidio NLP engine — not simple regex)
echo.
pause
goto MENU

:AUDIT
cls
echo.
echo  === AUDIT LOG (Last 10 Requests) ===
echo  (Pulling live from container right now...)
echo  (Shows every API request: user, model, tokens, cost, PII status)
echo.
docker exec ai-ops-litellm tail -10 /app/logs/audit.log 2>nul
if errorlevel 1 (
    echo.
    echo  [INFO] No audit entries yet, or container not running.
)
echo.
pause
goto MENU

:HEALTH
cls
echo.
echo  === CONTAINER HEALTH ===
echo  (Checking live status right now...)
echo.
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" --filter "name=ai-ops" 2>nul
if errorlevel 1 (
    echo.
    echo  [FAIL] Docker is not running.
)
echo.
pause
goto MENU

:FIXMODEL
cls
echo.
echo  === FIX MODEL - Re-register IT Ops Brain ===
echo.
echo  Signing in to Open WebUI...
echo.

REM Get auth token
for /f "tokens=*" %%a in ('curl -s -X POST http://localhost:3000/api/v1/auths/signin -H "Content-Type: application/json" -d "{\"email\":\"admin@aiops.local\",\"password\":\"demo2026!\"}" 2^>nul') do set "AUTH_RESPONSE=%%a"

echo %AUTH_RESPONSE% | findstr /i "token" >nul
if errorlevel 1 (
    echo  [FAIL] Could not sign in. Is Open WebUI running?
    echo         Run pre-flight check [1] first.
    echo.
    pause
    goto MENU
)

REM Extract token - parse from JSON
for /f "tokens=2 delims=:}" %%t in ('echo %AUTH_RESPONSE% ^| findstr /i "token"') do set "RAW_TOKEN=%%t"
set "TOKEN=%RAW_TOKEN:"=%"
set "TOKEN=%TOKEN: =%"

echo  [OK] Signed in
echo.
echo  Checking if model exists...

curl -s -H "Authorization: Bearer %TOKEN%" http://localhost:3000/api/v1/models/model?id=it-ops-brain 2>nul | findstr /i "it-ops-brain" >nul
if not errorlevel 1 (
    echo  [OK] Model already exists. Running setup-demo.py to verify full config...
) else (
    echo  [--] Model missing. Running setup-demo.py to recreate...
)

echo.
echo  Running setup inside container (this may take a moment)...
echo.
docker exec ai-ops-open-webui python3 /app/setup-demo.py --force 2>nul
if errorlevel 1 (
    echo.
    echo  [INFO] --force flag not supported. Running standard setup...
    docker exec ai-ops-open-webui python3 /app/setup-demo.py 2>nul
)

echo.
echo  Verifying model...
curl -s -H "Authorization: Bearer %TOKEN%" http://localhost:3000/api/v1/models/model?id=it-ops-brain 2>nul | findstr /i "it-ops-brain" >nul
if errorlevel 1 (
    echo  [FAIL] Model still not found after fix attempt.
    echo         May need to run setup-demo.py manually or check container logs.
) else (
    echo  [OK] IT Ops Brain model is registered and ready.
)
echo.
pause
goto MENU
