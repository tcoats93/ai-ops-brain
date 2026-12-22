<#
.SYNOPSIS
    AI Ops Brain — Pre-Flight Version Checker
    Run this BEFORE 'docker compose up' to verify image versions are current and safe.

.DESCRIPTION
    Reads pinned versions from docker-compose.yml, checks Docker Hub / GHCR for newer
    releases, cross-references a known-bad version list, and reports status.

    Does NOT auto-update anything — shows you what's available and lets you decide.

.NOTES
    Created: 2026-03-30 | Session 14
    Usage: .\preflight-check.ps1
    Requires: Docker Desktop running, internet access
#>

param(
    [switch]$SkipRegistryCheck,  # Skip online version checks (offline mode)
    [switch]$Verbose
)

$ErrorActionPreference = "Continue"

# ============================================================
# CONFIGURATION — Known-bad versions (supply chain attacks, CVEs)
# Update this list when new vulnerabilities are discovered.
# ============================================================
$KnownBad = @{
    "ghcr.io/berriai/litellm" = @(
        @{ Version = "v1.82.7"; Reason = "Supply chain attack (March 24, 2026) — malicious code injected via PyPI" }
        @{ Version = "v1.82.8"; Reason = "Supply chain attack (March 24, 2026) — malicious code injected via PyPI" }
        @{ Version = "main-latest"; Reason = "Rolling tag — may pull compromised versions. Always pin to a specific version." }
        @{ Version = "latest"; Reason = "Rolling tag — may pull compromised versions. Always pin to a specific version." }
    )
    "ghcr.io/open-webui/open-webui" = @(
        @{ Version = "main"; Reason = "Rolling tag — unpredictable builds. Pin to a specific release." }
        @{ Version = "latest"; Reason = "Rolling tag — unpredictable builds. Pin to a specific release." }
    )
    "n8nio/n8n" = @(
        @{ Version = "latest"; Reason = "Rolling tag. Pin to specific version." }
        # n8n versions below 1.121.0 are vulnerable to CVE-2026-21858 (CVSS 10.0 RCE)
        # All 2.x versions are patched.
    )
    "qdrant/qdrant" = @(
        @{ Version = "latest"; Reason = "Rolling tag. Pin to specific version." }
    )
}

# Minimum safe versions (anything below these has known issues)
$MinimumSafe = @{
    "ghcr.io/berriai/litellm"       = "v1.82.6"
    "ghcr.io/open-webui/open-webui"  = "v0.8.0"
    "n8nio/n8n"                      = "2.0.0"
    "qdrant/qdrant"                  = "v1.17.0"
}

# ============================================================
# FUNCTIONS
# ============================================================

function Write-Status {
    param([string]$Symbol, [string]$Color, [string]$Message)
    Write-Host "  $Symbol " -ForegroundColor $Color -NoNewline
    Write-Host $Message
}

function Parse-DockerCompose {
    param([string]$Path)

    $content = Get-Content $Path -Raw
    $images = @()

    # Match image: lines
    $regex = [regex]::Matches($content, 'image:\s*(.+)')
    foreach ($match in $regex) {
        $fullImage = $match.Groups[1].Value.Trim()

        # Split into registry/repo and tag
        if ($fullImage -match '^(.+):(.+)$') {
            $images += @{
                Full = $fullImage
                Repo = $Matches[1]
                Tag  = $Matches[2]
            }
        } else {
            $images += @{
                Full = $fullImage
                Repo = $fullImage
                Tag  = "latest"
            }
        }
    }
    return $images
}

function Check-IsRollingTag {
    param([string]$Tag)
    return $Tag -in @("latest", "main", "main-latest", "dev", "nightly", "edge")
}

function Check-KnownBad {
    param([string]$Repo, [string]$Tag)

    if ($KnownBad.ContainsKey($Repo)) {
        foreach ($bad in $KnownBad[$Repo]) {
            if ($bad.Version -eq $Tag) {
                return $bad.Reason
            }
        }
    }
    return $null
}

function Get-LatestGHCRTag {
    param([string]$Repo)

    # For GHCR, use the OCI distribution API
    # This checks the most recent tags
    try {
        $repoPath = $Repo -replace "^ghcr.io/", ""
        $url = "https://ghcr.io/v2/$repoPath/tags/list"

        # GHCR requires a token even for public repos
        $tokenResponse = Invoke-RestMethod -Uri "https://ghcr.io/token?scope=repository:${repoPath}:pull&service=ghcr.io" -Method GET -TimeoutSec 10 -ErrorAction Stop
        $token = $tokenResponse.token

        $headers = @{ "Authorization" = "Bearer $token" }
        $response = Invoke-RestMethod -Uri $url -Headers $headers -Method GET -TimeoutSec 10 -ErrorAction Stop

        # Filter to version tags (v*.*.* pattern), sort descending
        $versionTags = $response.tags | Where-Object { $_ -match '^v?\d+\.\d+' } | Sort-Object -Descending

        if ($versionTags.Count -gt 0) {
            return $versionTags[0]
        }
    } catch {
        if ($Verbose) { Write-Host "    (Could not check registry for $Repo - $($_.Exception.Message))" -ForegroundColor DarkGray }
    }
    return $null
}

function Get-LatestDockerHubTag {
    param([string]$Repo)

    try {
        $url = "https://hub.docker.com/v2/repositories/$Repo/tags?page_size=50&ordering=last_updated"
        $response = Invoke-RestMethod -Uri $url -Method GET -TimeoutSec 10 -ErrorAction Stop

        # Filter to version tags, exclude latest/main/etc
        $versionTags = $response.results | Where-Object { $_.name -match '^\d+\.\d+' -or $_.name -match '^v\d+\.\d+' } | Select-Object -First 1

        if ($versionTags) {
            return $versionTags.name
        }
    } catch {
        if ($Verbose) { Write-Host "    (Could not check Docker Hub for $Repo - $($_.Exception.Message))" -ForegroundColor DarkGray }
    }
    return $null
}

# ============================================================
# MAIN
# ============================================================

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI Ops Brain — Pre-Flight Check" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Host ""

# Find docker-compose.yml
$composePath = Join-Path $PSScriptRoot "docker-compose.yml"
if (-not (Test-Path $composePath)) {
    Write-Host "  ERROR: docker-compose.yml not found at $composePath" -ForegroundColor Red
    exit 1
}

# Parse images
$images = Parse-DockerCompose -Path $composePath
Write-Host "  Found $($images.Count) images in docker-compose.yml"
Write-Host ""

$issues = 0
$warnings = 0

foreach ($img in $images) {
    Write-Host "  [$($img.Repo)]" -ForegroundColor White
    Write-Host "    Pinned: $($img.Tag)"

    # Check 1: Rolling tag?
    if (Check-IsRollingTag -Tag $img.Tag) {
        Write-Status "!!" "Red" "ROLLING TAG DETECTED — Pin to a specific version!"
        $issues++
        continue
    }

    # Check 2: Known bad?
    $badReason = Check-KnownBad -Repo $img.Repo -Tag $img.Tag
    if ($badReason) {
        Write-Status "!!" "Red" "KNOWN BAD VERSION: $badReason"
        $issues++
        continue
    }

    # Check 3: Registry check for newer versions
    if (-not $SkipRegistryCheck) {
        $latestTag = $null
        if ($img.Repo -like "ghcr.io/*") {
            $latestTag = Get-LatestGHCRTag -Repo $img.Repo
        } else {
            $latestTag = Get-LatestDockerHubTag -Repo $img.Repo
        }

        if ($latestTag -and $latestTag -ne $img.Tag) {
            # Check if the latest is known-bad before recommending
            $latestBad = Check-KnownBad -Repo $img.Repo -Tag $latestTag
            if ($latestBad) {
                Write-Status "OK" "Green" "Current version is safe. Newer $latestTag is KNOWN BAD — do not upgrade."
            } else {
                Write-Status "--" "Yellow" "Newer version available: $latestTag (you have $($img.Tag))"
                Write-Host "       Review changelog before updating. Update docker-compose.yml manually if safe."
                $warnings++
            }
        } elseif ($latestTag) {
            Write-Status "OK" "Green" "Up to date ($($img.Tag))"
        } else {
            Write-Status "OK" "Green" "Pinned to $($img.Tag) (registry check unavailable — verify manually)"
        }
    } else {
        Write-Status "OK" "Green" "Pinned to $($img.Tag) (registry check skipped)"
    }

    Write-Host ""
}

# Docker Desktop check
Write-Host "  [Docker Desktop]" -ForegroundColor White
try {
    $dockerVersion = docker version --format '{{.Server.Version}}' 2>$null
    if ($dockerVersion) {
        Write-Status "OK" "Green" "Docker Engine $dockerVersion running"
    } else {
        Write-Status "!!" "Red" "Docker Desktop not running — start it before proceeding"
        $issues++
    }
} catch {
    Write-Status "!!" "Red" "Docker not found — install Docker Desktop first"
    $issues++
}
Write-Host ""

# .env check
$envPath = Join-Path $PSScriptRoot ".env"
if (Test-Path $envPath) {
    $envContent = Get-Content $envPath -Raw

    Write-Host "  [Environment (.env)]" -ForegroundColor White

    if ($envContent -match "ANTHROPIC_API_KEY=sk-ant-\S+") {
        Write-Status "OK" "Green" "Anthropic API key configured"
    } else {
        Write-Status "!!" "Red" "ANTHROPIC_API_KEY not set — add your key to .env"
        $issues++
    }

    if ($envContent -match "LITELLM_MASTER_KEY=\S+" -and $envContent -notmatch "LITELLM_MASTER_KEY=sk-litellm-change") {
        Write-Status "OK" "Green" "LiteLLM master key configured"
    } else {
        Write-Status "--" "Yellow" "LITELLM_MASTER_KEY still has default value — change it"
        $warnings++
    }

    if ($envContent -match "N8N_ENCRYPTION_KEY=\S+" -and $envContent -notmatch "N8N_ENCRYPTION_KEY=change-this") {
        Write-Status "OK" "Green" "n8n encryption key configured"
    } else {
        Write-Status "--" "Yellow" "N8N_ENCRYPTION_KEY still has default value — change it"
        $warnings++
    }
} else {
    Write-Host "  [Environment (.env)]" -ForegroundColor White
    Write-Status "!!" "Red" "No .env file found — copy .env.example to .env and configure"
    $issues++
}
Write-Host ""

# Summary
Write-Host "  ----------------------------------------" -ForegroundColor DarkGray
if ($issues -eq 0 -and $warnings -eq 0) {
    Write-Host "  ALL CLEAR — Ready to launch!" -ForegroundColor Green
    Write-Host "  Run: docker compose up -d" -ForegroundColor Green
} elseif ($issues -eq 0) {
    Write-Host "  READY with $warnings warning(s)" -ForegroundColor Yellow
    Write-Host "  Warnings are non-blocking. Run: docker compose up -d" -ForegroundColor Yellow
} else {
    Write-Host "  BLOCKED — $issues issue(s) must be fixed before launching" -ForegroundColor Red
    if ($warnings -gt 0) { Write-Host "  Plus $warnings warning(s)" -ForegroundColor Yellow }
}
Write-Host ""
Write-Host "  Tip: Run with -SkipRegistryCheck for offline mode" -ForegroundColor DarkGray
Write-Host "  Tip: Run with -Verbose for detailed registry errors" -ForegroundColor DarkGray
Write-Host ""
