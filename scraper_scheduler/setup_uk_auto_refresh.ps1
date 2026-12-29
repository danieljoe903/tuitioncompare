param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$PythonExe = "",
    [string]$TaskName = "TuitionCompare-UK-Scheduled-Scope-Auto-Database-Refresh",
    [switch]$SkipInitialRefresh
)

$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path $ProjectRoot).Path
if (-not $PythonExe) {
    $PythonExe = Join-Path $ProjectRoot "venv312\Scripts\python.exe"
}
$PythonExe = (Resolve-Path $PythonExe).Path
$manage = Join-Path $ProjectRoot "manage.py"
$runner = Join-Path $ProjectRoot "scraper_scheduler\run_uk_refresh.py"
$config = Join-Path $ProjectRoot "scraper_scheduler\uk_refresh_config.json"
$installer = Join-Path $ProjectRoot "scraper_scheduler\install_uk_weekly_task.ps1"

foreach ($path in @($manage, $runner, $config, $installer, $PythonExe)) {
    if (-not (Test-Path $path -PathType Leaf)) {
        throw "Required file not found: $path"
    }
}

$expectedIds = @("UK001", "UK002", "UK003", "UK004", "UK005", "UK006", "UK007", "UK008", "UK009", "UK010", "UK011", "UK012", "UK013", "UK015", "UK016", "UK017", "UK018", "UK019", "UK020")
$settings = Get-Content -Raw -LiteralPath $config | ConvertFrom-Json
if (($settings.university_ids -join ",") -ne ($expectedIds -join ",")) {
    throw "Scheduler config must include UK001-UK013 and UK015-UK020, with UK014 paused. No task was installed."
}
if (($settings.paused_university_ids -join ",") -ne "UK014" -or -not $settings.pause_reasons.UK014) {
    throw "UK014 must remain explicitly paused with a reason. No task was installed."
}
if ($settings.database_writes -ne $true -or $settings.pending_records -ne "watch_only") {
    throw "Automatic database writes or pending-record protection are not configured. No task was installed."
}

if (-not $SkipInitialRefresh) {
    Write-Host "Running one scheduled-scope database refresh before installing the schedule..."
    Push-Location $ProjectRoot
    try {
        & $PythonExe $manage update_uk_database --university-ids ($expectedIds -join ",")
        if ($LASTEXITCODE -ne 0) {
            throw "Initial refresh failed with exit code $LASTEXITCODE. The weekly task was not installed."
        }
    }
    finally {
        Pop-Location
    }
}

$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    $actionText = ($existing.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)" }) -join "`n"
    if ($actionText.Contains($runner) -and $actionText.Contains($config)) {
        Write-Host "The weekly task '$TaskName' already points to this project runner and config. It was left in place."
        exit 0
    }
    throw "Task '$TaskName' already exists but points elsewhere. Inspect it in Task Scheduler before replacing it."
}

& $installer -ProjectRoot $ProjectRoot -PythonExe $PythonExe -TaskName $TaskName
Write-Host "UK auto-refresh is installed for Mondays at 02:00 local time, covering UK001-UK013 and UK015-UK020. UK014 is paused."
