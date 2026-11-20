$ErrorActionPreference = "Stop"
if (Test-Path variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$repo = "C:\CParsing-Gen"
$bin = "C:\Program Files\PostgreSQL\18\bin"
$python = Join-Path $repo ".venv\Scripts\python.exe"
$port = 55432
$data = Join-Path $env:TEMP ("genomiq-release-pg-" + [guid]::NewGuid().ToString("N"))

if ($port -ne 55432) {
    throw "Refusing to use a port other than 55432."
}

$databaseUrlWasSet = Test-Path Env:DATABASE_URL
$savedDatabaseUrl = $env:DATABASE_URL
$knowledgeUrlWasSet = Test-Path Env:KNOWLEDGE_DATABASE_URL
$savedKnowledgeUrl = $env:KNOWLEDGE_DATABASE_URL
$testDatabaseUrlWasSet = Test-Path Env:TEST_DATABASE_URL
$savedTestDatabaseUrl = $env:TEST_DATABASE_URL
$snapshotUrlWasSet = Test-Path Env:KB_SNAPSHOT_TEST_DATABASE_URL
$savedSnapshotUrl = $env:KB_SNAPSHOT_TEST_DATABASE_URL
$pgHostWasSet = Test-Path Env:PGHOST
$savedPgHost = $env:PGHOST
$pgPortWasSet = Test-Path Env:PGPORT
$savedPgPort = $env:PGPORT

$script:failed = $false
$script:cleanupFailed = $false
$dataDirectoryCreated = $false
$clusterInitialized = $false
$clusterStarted = $false
$repoPushed = $false
$gatewayPushed = $false

function Restore-EnvironmentVariable {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][bool]$WasSet,
        [AllowNull()][string]$PreviousValue
    )
    if ($WasSet) {
        Set-Item -LiteralPath "Env:$Name" -Value $PreviousValue
    } else {
        Remove-Item -LiteralPath "Env:$Name" -ErrorAction SilentlyContinue
    }
}

function Assert-DisposableDatabase {
    # Windows deletes an environment variable set to an empty string, which
    # would let application code read the primary URL from .env. Keep a
    # non-empty sentinel that names port 9, not the primary server.
    $blocked = "postgresql://blocked@127.0.0.1:9/blocked"
    if ($env:DATABASE_URL -ne $blocked -or $env:KNOWLEDGE_DATABASE_URL -ne $blocked) {
        throw "Knowledge URL settings must stay on the blocked sentinel."
    }
    $uri = [Uri]$env:TEST_DATABASE_URL
    $databaseName = $uri.AbsolutePath.TrimStart("/")
    if ($uri.Host -ne "127.0.0.1" -or $uri.Port -ne 55432 -or $databaseName -ne "genomiq_test") {
        throw "TEST_DATABASE_URL must be postgresql://snapshot@127.0.0.1:55432/genomiq_test."
    }
    if ($env:PGHOST -ne "127.0.0.1" -or $env:PGPORT -ne "55432") {
        throw "PostgreSQL client defaults must stay on 127.0.0.1 port 55432."
    }
    if (Test-Path Env:KB_SNAPSHOT_TEST_DATABASE_URL) {
        throw "KB_SNAPSHOT_TEST_DATABASE_URL must stay unset during release validation."
    }
}

function Invoke-Tests {
    param([Parameter(Mandatory = $true)][string[]]$Modules)
    Assert-DisposableDatabase
    & $python -m unittest @Modules -v
    if ($LASTEXITCODE -ne 0) {
        $script:failed = $true
        Write-Host "Phase failed with exit code $LASTEXITCODE."
    }
}

try {
    $env:DATABASE_URL = "postgresql://blocked@127.0.0.1:9/blocked"
    $env:KNOWLEDGE_DATABASE_URL = "postgresql://blocked@127.0.0.1:9/blocked"
    $env:TEST_DATABASE_URL = "postgresql://snapshot@127.0.0.1:55432/genomiq_test"
    $env:PGHOST = "127.0.0.1"
    $env:PGPORT = "55432"
    Remove-Item Env:KB_SNAPSHOT_TEST_DATABASE_URL -ErrorAction SilentlyContinue
    Assert-DisposableDatabase

    if (Test-Path -LiteralPath $data) {
        throw "Refusing to replace an existing data directory: $data"
    }
    $portInUse = netstat -ano | Select-String -Pattern ":55432\s"
    if ($portInUse) {
        throw "Port 55432 is already in use. Refusing to start another cluster."
    }

    & "$bin\initdb.exe" -D $data -U snapshot --auth=trust --encoding=UTF8 --locale=C
    if (Test-Path -LiteralPath $data) {
        $dataDirectoryCreated = $true
    }
    if ($LASTEXITCODE -ne 0) {
        throw "initdb failed with exit code $LASTEXITCODE."
    }
    $clusterInitialized = $true

    if (-not $clusterInitialized) {
        throw "Refusing to start a cluster that was not initialized by this run."
    }
    & "$bin\pg_ctl.exe" -D $data -l (Join-Path $data "server.log") -o "-p 55432 -h 127.0.0.1" -w start
    if ($LASTEXITCODE -ne 0) {
        throw "pg_ctl start failed with exit code $LASTEXITCODE."
    }
    $clusterStarted = $true

    & "$bin\createdb.exe" -h 127.0.0.1 -p 55432 -U snapshot genomiq_test
    if ($LASTEXITCODE -ne 0) {
        throw "createdb failed with exit code $LASTEXITCODE."
    }

    Push-Location -LiteralPath $repo
    $repoPushed = $true

    Write-Host "Phase A: empty public schema, publication, isolation"
    Invoke-Tests @(
        "tests.test_publication_atomicity",
        "tests.test_snapshot_query",
        "tests.test_postgres_isolation"
    )
    Write-Host "Phase B: shared schema, ingest, review, backup"
    Invoke-Tests @(
        "tests.test_schema_fixture",
        "tests.test_kb_version",
        "tests.test_review_queue",
        "tests.test_clinvar_ingest",
        "tests.test_cpic_ingest",
        "tests.test_pg_backup"
    )
    Write-Host "Phase C: migrations and database configuration"
    Invoke-Tests @(
        "tests.test_kb_migrate",
        "tests.test_dbconfig"
    )
    Write-Host "Phase D: reports, orchestration, parsers"
    Invoke-Tests @(
        "tests.test_historical_report",
        "tests.test_orchestration",
        "tests.test_raw_parser",
        "tests.test_interpreter_smoke",
        "tests.test_hl7_parser"
    )

    try {
        Push-Location -LiteralPath (Join-Path $repo "gateway")
        $gatewayPushed = $true
        Assert-DisposableDatabase
        Write-Host "Phase E: gateway"
        & $python -m pytest tests -v
        if ($LASTEXITCODE -ne 0) {
            $script:failed = $true
            Write-Host "Gateway pytest failed with exit code $LASTEXITCODE."
        }
    }
    finally {
        if ($gatewayPushed) {
            Pop-Location
            $gatewayPushed = $false
        }
    }
}
catch {
    $script:failed = $true
    Write-Host "Runner error: $($_.Exception.Message)"
}
finally {
    if ($gatewayPushed) {
        try {
            Pop-Location
        }
        catch {
            $script:cleanupFailed = $true
            Write-Host "Could not restore the previous directory: $($_.Exception.Message)"
        }
        $gatewayPushed = $false
    }
    if ($repoPushed) {
        try {
            Pop-Location
        }
        catch {
            $script:cleanupFailed = $true
            Write-Host "Could not restore the previous directory: $($_.Exception.Message)"
        }
        $repoPushed = $false
    }

    if ($clusterStarted) {
        & "$bin\pg_ctl.exe" -D $data stop -m fast
        if ($LASTEXITCODE -eq 0) {
            $clusterStarted = $false
        }
        else {
            $script:cleanupFailed = $true
            Write-Host "PostgreSQL stop failed. Leaving the data directory in place: $data"
        }
    }

    if ($dataDirectoryCreated -and -not $clusterStarted) {
        try {
            Remove-Item -LiteralPath $data -Recurse -Force -ErrorAction Stop
        }
        catch {
            $script:cleanupFailed = $true
            Write-Host "Could not remove ${data}: $($_.Exception.Message)"
        }
    }

    Restore-EnvironmentVariable "DATABASE_URL" $databaseUrlWasSet $savedDatabaseUrl
    Restore-EnvironmentVariable "KNOWLEDGE_DATABASE_URL" $knowledgeUrlWasSet $savedKnowledgeUrl
    Restore-EnvironmentVariable "TEST_DATABASE_URL" $testDatabaseUrlWasSet $savedTestDatabaseUrl
    Restore-EnvironmentVariable "KB_SNAPSHOT_TEST_DATABASE_URL" $snapshotUrlWasSet $savedSnapshotUrl
    Restore-EnvironmentVariable "PGHOST" $pgHostWasSet $savedPgHost
    Restore-EnvironmentVariable "PGPORT" $pgPortWasSet $savedPgPort
}

if ($script:failed -or $script:cleanupFailed) {
    exit 1
}
