# One-time setup on Windows. Run in PowerShell (not as admin):
#   powershell -ExecutionPolicy Bypass -File deploy\windows\setup.ps1
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $root

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
  Write-Host "Python is missing. Install Python 3.12 from https://www.python.org/downloads/ (tick 'Add to PATH'), then run this again." -ForegroundColor Yellow
  exit 1
}
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
& .\.venv\Scripts\python.exe -m playwright install chromium

$envFile = Join-Path $env:USERPROFILE ".homework-bot.env"
if (-not (Test-Path $envFile)) {
  Write-Host "`nEnter the settings (they are stored only on this PC, in $envFile)" -ForegroundColor Cyan
  $u = Read-Host "MOE_USERNAME (Ministry of Education user)"
  $p = Read-Host "MOE_PASSWORD" -AsSecureString
  $pw = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($p))
  $i = Read-Host "GREEN_API_INSTANCE (idInstance)"
  $t = Read-Host "GREEN_API_TOKEN (apiTokenInstance)"
  $a = Read-Host "GREEN_API_URL (apiUrl)"
  $m = Read-Host "GREEN_API_MEDIA_URL (mediaUrl)"
  @(
    "MOE_USERNAME=$u", "MOE_PASSWORD=$pw", "GREEN_API_INSTANCE=$i", "GREEN_API_TOKEN=$t",
    "GREEN_API_URL=$a", "GREEN_API_MEDIA_URL=$m", "WA_GROUP_ID=120363430554037804@g.us"
  ) | Set-Content -Path $envFile -Encoding UTF8
}

# Scheduled task: Sun-Fri, from 12:00, every 10 minutes for 2h20m (until 14:20).
# The bot decides what is due (12:00 / 13:30 checks, 14:00 "no homework").
$run = Join-Path $root "deploy\windows\run.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
  -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$run`""
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday,Monday,Tuesday,Wednesday,Thursday,Friday -At 12:00
$rep = New-ScheduledTaskTrigger -Once -At 12:00 -RepetitionInterval (New-TimeSpan -Minutes 10) -RepetitionDuration (New-TimeSpan -Hours 2 -Minutes 20)
$trigger.Repetition = $rep.Repetition
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
Register-ScheduledTask -TaskName "WebtopHomeworkBot" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "`nDone. Test (sends nothing):  powershell -File deploy\windows\run.ps1 --discover" -ForegroundColor Green
Write-Host "Scheduled task 'WebtopHomeworkBot' created (runs only while this PC is on and you are logged in)." -ForegroundColor Green
