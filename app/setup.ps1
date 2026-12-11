# Midway Run Helper - one-time setup for live mode
# Finds your Dota 2 install through Steam and adds the Game State Integration file,
# so Dota can tell the helper your hero, gold and items. Safe to run again.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$tokenFile = Join-Path $root 'token.txt'
$cfgName = 'gamestate_integration_midway_helper.cfg'

Write-Host ""
Write-Host " Midway Run Helper setup" -ForegroundColor Yellow
Write-Host ""

# 1. A private key so only your Dota can send data to your helper
if (Test-Path $tokenFile) {
    $token = (Get-Content $tokenFile -Raw).Trim()
} else {
    $token = [guid]::NewGuid().ToString('N')
    Set-Content -Path $tokenFile -Value $token -NoNewline -Encoding ASCII
}

# 2. Find every Steam library folder and look for Dota 2 in each
$dotaDirs = @()
$steam = $null
try { $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath } catch {}
if (-not $steam) { try { $steam = (Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam' -ErrorAction Stop).InstallPath } catch {} }
$libs = @()
if ($steam) {
    $libs += $steam
    $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
    if (Test-Path $vdf) {
        foreach ($m in [regex]::Matches((Get-Content $vdf -Raw), '"path"\s+"([^"]+)"')) {
            $libs += ($m.Groups[1].Value -replace '\\\\', '\')
        }
    }
}
foreach ($lib in ($libs | Select-Object -Unique)) {
    $d = Join-Path $lib 'steamapps\common\dota 2 beta\game\dota'
    if (Test-Path $d) { $dotaDirs += $d }
}

if ($dotaDirs.Count -eq 0) {
    Write-Host " Could not find Dota 2 automatically." -ForegroundColor Red
    Write-Host " In Steam: right-click Dota 2 > Manage > Browse local files, copy that folder's path, and paste it here."
    $manual = Read-Host " Dota 2 folder"
    $d = Join-Path $manual.Trim('"') 'game\dota'
    if (-not (Test-Path $d)) { Write-Host " That folder doesn't contain game\dota. Setup stopped." -ForegroundColor Red; exit 1 }
    $dotaDirs += $d
}

# 3. Write the integration file
$cfg = @"
"Midway Run Helper"
{
    "uri"           "http://localhost:3011/gsi"
    "timeout"       "5.0"
    "buffer"        "0.1"
    "throttle"      "0.5"
    "heartbeat"     "10.0"
    "data"
    {
        "provider"  "1"
        "map"       "1"
        "player"    "1"
        "hero"      "1"
        "items"     "1"
    }
    "auth"
    {
        "token"     "$token"
    }
}
"@
foreach ($d in $dotaDirs) {
    $dir = Join-Path $d 'cfg\gamestate_integration'
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Set-Content -Path (Join-Path $dir $cfgName) -Value $cfg -Encoding ASCII
    Write-Host " Added live-mode file to: $dir" -ForegroundColor Green
}

Write-Host ""
Write-Host " One more step in Steam (only once):" -ForegroundColor Yellow
Write-Host "   Right-click Dota 2 > Properties > General > Launch Options, and add:  -gamestateintegration"
Write-Host "   (Skip this if you already use another Dota live-data app; it's the same option.)"
Write-Host ""
Write-Host " Then restart Dota and double-click 'Start Midway Helper.bat'."
Write-Host ""
