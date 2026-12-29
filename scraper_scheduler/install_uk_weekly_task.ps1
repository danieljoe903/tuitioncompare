param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$PythonExe = "",
    [string]$TaskName = "TuitionCompare-UK-Scheduled-Scope-Auto-Database-Refresh"
)

$ErrorActionPreference = "Stop"
$runner = Join-Path $ProjectRoot "scraper_scheduler\run_uk_refresh.py"
$config = Join-Path $ProjectRoot "scraper_scheduler\uk_refresh_config.json"
if (-not $PythonExe) {
    $PythonExe = Join-Path $ProjectRoot "venv312\Scripts\python.exe"
}
if (-not (Test-Path $runner)) { throw "Scheduler runner not found: $runner" }
if (-not (Test-Path $config)) { throw "Scheduler config not found: $config" }
if (-not (Test-Path $PythonExe)) { throw "Python executable not found: $PythonExe" }
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw "Task '$TaskName' already exists. Review it before changing or replacing it."
}

$arguments = '"' + $runner + '" --config "' + $config + '"'
$action = New-ScheduledTaskAction -Execute $PythonExe -Argument $arguments -WorkingDirectory $ProjectRoot
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 2:00AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3)
$task = New-ScheduledTask -Action $action -Trigger $trigger -Settings $settings `
    -Description "Refreshes UK001-UK013 and UK015-UK020 from supported official sources. UK014 Bournemouth is paused; unsupported or pending records remain unchanged."
Register-ScheduledTask -TaskName $TaskName -InputObject $task | Out-Null
Write-Output "Registered '$TaskName' for Mondays at 02:00 local time. UK001-UK013 and UK015-UK020 are scheduled; UK014 Bournemouth is paused. Unsupported or pending records remain unchanged."
