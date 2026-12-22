$headers = @{
    "X-API-Key" = "ai-ops-webhook-key-2026"
}

$body = @{
    source = "Zabbix"
    severity = "critical"
    device = "NW-BKP01"
    sensor = "Disk Space D:\"
    message = "Disk usage at 92% on NW-BKP01 D:\ partition"
    timestamp = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ")
    status = "Down"
    previous_state = "Up"
    duration = "0d 0h 12m"
} | ConvertTo-Json

Write-Host "Firing test alert to n8n (with API key header)..." -ForegroundColor Yellow
$response = Invoke-RestMethod -Uri "http://localhost:5678/webhook/alert" -Method POST -Headers $headers -Body $body -ContentType "application/json"
Write-Host "Response:" -ForegroundColor Green
$response | ConvertTo-Json -Depth 5
