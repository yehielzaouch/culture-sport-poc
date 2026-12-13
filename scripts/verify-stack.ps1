# Run from Windows PowerShell with Docker Desktop and uv. Isolated mode also uses Git.
[CmdletBinding()]
param([switch]$LiveOpenAI, [switch]$Isolated)
$ErrorActionPreference = 'Stop'

function Invoke-StackCommand {
    param([string]$Program, [string[]]$Arguments)
    Write-Host "> $Program $Arguments"
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program $Arguments failed (exit $LASTEXITCODE)."
    }
}

$previousSmokeUrl = $env:SMOKE_URL
$previousProvider = $env:AI_PROVIDER
$previousParseSmoke = $env:SMART_SMOKE_PROVIDER
$apiPort = 8000
$uiPort = 5173
$isolatedEnv = @{}
$auditRoot = $null
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if ($Isolated -and $LiveOpenAI) { throw 'Isolated checks are strictly keyless.' }
    if (!(Test-Path backend/uv.lock -PathType Leaf) -or !(Test-Path frontend/package-lock.json -PathType Leaf)) {
        throw 'Both dependency lockfiles are required.'
    }
    # Live mode sends two synthetic questions. Default checks never contact OpenAI.
    $env:AI_PROVIDER = if ($LiveOpenAI) { 'auto' } else { 'keyword' }
    $env:SMART_SMOKE_PROVIDER = if ($LiveOpenAI) { 'openai' } else { 'keyword' }
    if ($Isolated) {
        # Include pending source work, never .env, dependency folders or build products.
        $project = 'audit-' + [guid]::NewGuid().ToString('N')
        $copy = Join-Path $env:TEMP $project
        $files = git ls-files --cached --others --exclude-standard -- backend frontend compose.yaml
        if ($LASTEXITCODE -ne 0 -or !$files) { throw 'Cannot enumerate project sources.' }
        foreach ($file in $files) {
            if ($file -match '(^|/)\.env' -or $file -match '(^|/)\.\./') { throw 'Unexpected input file.' }
            $target = Join-Path $copy $file
            [void][IO.Directory]::CreateDirectory((Split-Path -Parent $target))
            Copy-Item -LiteralPath $file -Destination $target
        }
        Set-Location -LiteralPath $copy
        foreach ($key in 'OPENAI_API_KEY','OPENAI_MODEL','AI_TIMEOUT_SECONDS','POSTGRES_PASSWORD','COMPOSE_FILE','COMPOSE_PROJECT_NAME','COMPOSE_ENV_FILES','TEST_DATABASE_URL','SMOKE_UI_URL') {
            $isolatedEnv[$key] = [Environment]::GetEnvironmentVariable($key)
            Remove-Item -LiteralPath "Env:$key" -ErrorAction SilentlyContinue
        }
        $env:AI_PROVIDER = $null
        $env:COMPOSE_PROJECT_NAME = $project
        $apiPort = 18000
        $uiPort = 15173
        $env:SMOKE_UI_URL = "http://127.0.0.1:$uiPort"
        $yaml = Get-Content -Raw -Encoding UTF8 compose.yaml
        $yaml = $yaml.Replace('127.0.0.1:8000:8000','127.0.0.1:18000:8000').Replace('127.0.0.1:5173:5173','127.0.0.1:15173:5173')
        [IO.File]::WriteAllText((Join-Path $copy 'compose.yaml'), $yaml)
        $config = docker compose config --format json | ConvertFrom-Json
        if ($LASTEXITCODE -ne 0 -or $config.name -ne $project -or
            $config.volumes.pgdata.name -ne "${project}_pgdata" -or
            $config.services.backend.environment.OPENAI_API_KEY -or
            $config.services.backend.environment.AI_PROVIDER -ne 'auto' -or
            $config.services.backend.ports[0].published -ne $apiPort -or
            $config.services.frontend.ports[0].published -ne $uiPort) { throw 'Isolation check failed.' }
        Write-Host "Isolated keyless project $project in $copy"
    }
    Invoke-StackCommand docker @('compose','config','--quiet')
    Invoke-StackCommand docker @('info','--format','{{.ServerVersion}}')
    if ($Isolated) { $auditRoot = $copy }

    Push-Location backend
    try {
        Invoke-StackCommand uv @('lock','--check')
        Invoke-StackCommand uv @('sync','--frozen')
    } finally { Pop-Location }

    # Run the UI checks against the same locked dependencies as the image build.
    Invoke-StackCommand docker @('compose','up','--build','-d','--wait','--wait-timeout','120')
    Invoke-StackCommand docker @('compose','ps')
    Invoke-StackCommand docker @('compose','exec','-T','frontend','npm','run','lint')
    Invoke-StackCommand docker @('compose','exec','-T','frontend','npm','run','format:check')
    Invoke-StackCommand docker @('compose','exec','-T','frontend','npm','run','test','--','--run')
    # The database is private to Compose. Run schema tests on its internal network.
    Invoke-StackCommand docker @('compose','exec','-T','-e','TEST_DATABASE_URL=postgresql+psycopg://support@db:5432/support','backend','pytest','-q','-p','no:cacheprovider','--ignore=tests/test_integration.py')
    Invoke-StackCommand docker @('compose','exec','-T','backend','python','-m','scripts.check_seed')
    if ($Isolated) {
        $url = "http://127.0.0.1:$apiPort/api/v1"
        $initial = Invoke-RestMethod "$url/support-requests" -TimeoutSec 10
        if ($initial.total -ne 300 -or (Invoke-RestMethod "$url/saved-queries" -TimeoutSec 10).Count -ne 0) { throw 'Expected a fresh database.' }
        $body = '{"name":"\u05e1\u05e4\u05d5\u05e8\u05d8","filters":{"support_domain":"sport"}}'
        $entry = Invoke-RestMethod "$url/saved-queries" -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 10
        Invoke-StackCommand docker @('compose','down')
        Invoke-StackCommand docker @('compose','up','-d','--wait','--wait-timeout','120')
        $entries = Invoke-RestMethod "$url/saved-queries" -TimeoutSec 10
        if (!$entry.id -or $entries.Count -ne 1 -or $entries[0].id -ne $entry.id -or
            $entries[0].filters.support_domain -ne 'sport' -or
            (Invoke-RestMethod "$url/support-requests" -TimeoutSec 10).total -ne 300) { throw 'Persistence check failed.' }
        Write-Host 'Verified 300 rows and a saved search after container recreation.'
    }
    foreach ($port in $apiPort,$uiPort) {
        $probe = Invoke-RestMethod -Uri "http://127.0.0.1:$port/api/v1/health" -TimeoutSec 10
        if ($probe.status -ne 'ok' -or $probe.database -ne 'connected') {
            throw "Unexpected database response on port $port."
        }
        $search = Invoke-RestMethod -Uri "http://127.0.0.1:$port/api/v1/support-requests?organization_type=nonprofit&support_domain=sport&status=approved&support_year=2025" -TimeoutSec 10
        $expected = 5,14,27,3,1,4,2,87 | ForEach-Object { 'SUP-2025-{0:D3}' -f $_ }
        if ($search.total -ne 8 -or $search.items.Count -ne 8 -or
            ($search.items.request_number -join ',') -cne ($expected -join ',')) {
            throw "Unexpected search response on port $port."
        }
        $initial = Invoke-RestMethod -Uri "http://127.0.0.1:$port/api/v1/support-requests" -TimeoutSec 10
        if ($initial.total -lt 300 -or $initial.items.Count -ne 20 -or
            $initial.page -ne 1 -or $initial.total_pages -ne [Math]::Ceiling($initial.total / 20)) {
            throw "Unexpected initial page on port $port."
        }
        $saved = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$port/api/v1/saved-queries" -TimeoutSec 10
        if ($saved.StatusCode -ne 200 -or $saved.Content -notmatch '^\s*\[') {
            throw "Expected a saved search list on port $port."
        }
    }
    $page = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$uiPort/" -TimeoutSec 10
    if ($page.Content -notmatch 'dir="rtl"') { throw 'Expected an RTL page.' }
    # Reject the previous connection diagnostic even though it also used RTL.
    $entry = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$uiPort/src/App.tsx" -TimeoutSec 10
    if ($entry.Content -notmatch 'features/support-requests/SearchFilters' -or
        $entry.Content -notmatch 'features/saved-queries/SavedQueriesPanel') {
        throw 'The Vite container is not serving the search screen.'
    }
    Push-Location backend
    try {
        $env:SMOKE_URL = "http://127.0.0.1:$apiPort"
        # A full smoke run does not need pytest's local cache.
        Invoke-StackCommand uv @('run','--frozen','pytest','-q','-p','no:cacheprovider','--ignore=tests/test_database.py')
    } finally { Pop-Location }
    Write-Host 'PASS: Compose, API, PostgreSQL, Vite proxy, RTL markup, frontend checks and pytest.'
} finally {
    if ($auditRoot -and $env:COMPOSE_PROJECT_NAME -eq $project) {
        docker compose -p $project -f (Join-Path $auditRoot 'compose.yaml') down
    }
    foreach ($key in $isolatedEnv.Keys) {
        if ($null -eq $isolatedEnv[$key]) { Remove-Item -LiteralPath "Env:$key" -ErrorAction SilentlyContinue }
        else { [Environment]::SetEnvironmentVariable($key, $isolatedEnv[$key]) }
    }
    $env:SMOKE_URL = $previousSmokeUrl
    $env:AI_PROVIDER = $previousProvider
    $env:SMART_SMOKE_PROVIDER = $previousParseSmoke
    Pop-Location
}
