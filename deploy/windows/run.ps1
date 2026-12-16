# Entry point for Task Scheduler. Extra args are passed to the bot (e.g. --discover, --dry-run, --force).
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $root
Get-Content (Join-Path $env:USERPROFILE ".homework-bot.env") | ForEach-Object {
  if ($_ -match '^\s*([^#=\s]+)\s*=\s*(.*)$') { [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], "Process") }
}
$env:PYTHONUTF8 = "1"
$env:TZ = "Asia/Jerusalem"
$env:STATE_FILE = Join-Path $env:USERPROFILE "homework-state.json"
$env:DEBUG_DIR = Join-Path $env:USERPROFILE "homework-debug"
$log = Join-Path $env:USERPROFILE "homework-bot.log"
"=== $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Add-Content $log -Encoding UTF8
& .\.venv\Scripts\python.exe -m bot.main @args 2>&1 | Tee-Object -FilePath $log -Append
