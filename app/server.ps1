# Midway Run Helper - local live server
# Receives Dota 2 Game State Integration updates and serves the helper page.
# Listens on this computer only (localhost:3011). Close this window to stop it.

$port  = 3011
$root  = Split-Path -Parent $MyInvocation.MyCommand.Path
# Key that Dota sends with its updates. Setup writes a fresh one to token.txt; the old default stays for existing installs.
$token = '469c21dedf432226dba0f2e2331e42e0'
$tokenFile = Join-Path $root 'token.txt'
if (Test-Path $tokenFile) { $token = (Get-Content $tokenFile -Raw).Trim() }
$page  = Join-Path $root 'index.html'

# --- Auto-update: fetch the newest helper page from GitHub (daily data refresh). ---
# Falls back to the copy on this computer if GitHub can't be reached. To switch this off,
# create an empty file called no-auto-update.txt next to this script.
$updateUrl = 'https://raw.githubusercontent.com/Winyshadow/midway-run-helper/main/app/index.html'
if (-not (Test-Path (Join-Path $root 'no-auto-update.txt'))) {
    $tmp = Join-Path $root 'index.download.tmp'
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        Write-Host " Checking for updates..." -NoNewline
        Invoke-WebRequest -Uri $updateUrl -OutFile $tmp -UseBasicParsing -TimeoutSec 10
        $new = [System.IO.File]::ReadAllText($tmp, [System.Text.Encoding]::UTF8)
        $ok = $new.Length -gt 100000 -and $new.Contains('const DATA=') -and $new.TrimEnd().EndsWith('</html>')
        $old = if (Test-Path $page) { [System.IO.File]::ReadAllText($page, [System.Text.Encoding]::UTF8) } else { '' }
        if (-not $ok) {
            Write-Host " download looked wrong, keeping this computer's copy." -ForegroundColor DarkYellow
        } elseif ($new -ceq $old) {
            Write-Host " already up to date."
        } else {
            if (Test-Path $page) { Copy-Item $page (Join-Path $root 'index.previous.html') -Force }
            Move-Item $tmp $page -Force
            $m = [regex]::Match($new, "const DATA=\{date:'([^']+)'")
            Write-Host " updated (data from $($m.Groups[1].Value))." -ForegroundColor Green
        }
    } catch {
        Write-Host " couldn't reach GitHub, using this computer's copy." -ForegroundColor DarkYellow
    } finally {
        if (Test-Path $tmp) { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
    }
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$port/")
try {
    $listener.Start()
} catch {
    Write-Host ""
    Write-Host "Could not start on port $port. Is the helper already open in another window?" -ForegroundColor Red
    Write-Host $_.Exception.Message
    exit 1
}

Write-Host ""
Write-Host " Midway Run Helper is running." -ForegroundColor Yellow
Write-Host " Open:  http://localhost:$port/   (also works in the Steam overlay browser, Shift+Tab)"
Write-Host " Keep this window open while you play. Close it to stop."
Write-Host ""
Start-Process "http://localhost:$port/"

$state = '{}'
$utf8 = New-Object System.Text.UTF8Encoding($false)

while ($listener.IsListening) {
    try { $ctx = $listener.GetContext() } catch { break }
    $req = $ctx.Request
    $res = $ctx.Response
    try {
        $path = $req.Url.AbsolutePath
        if ($req.HttpMethod -eq 'POST' -and $path -eq '/gsi') {
            $reader = New-Object System.IO.StreamReader($req.InputStream, $utf8)
            $body = $reader.ReadToEnd()
            $reader.Close()
            if ($body.Contains($token)) { $state = $body }
            $bytes = $utf8.GetBytes('ok')
            $res.ContentType = 'text/plain'
        }
        elseif ($path -eq '/state') {
            $bytes = $utf8.GetBytes($state)
            $res.ContentType = 'application/json; charset=utf-8'
            $res.AddHeader('Cache-Control', 'no-store')
        }
        elseif ($path -eq '/' -or $path -eq '/index.html') {
            $bytes = [System.IO.File]::ReadAllBytes($page)
            $res.ContentType = 'text/html; charset=utf-8'
            $res.AddHeader('Cache-Control', 'no-store')
        }
        else {
            $res.StatusCode = 404
            $bytes = $utf8.GetBytes('not found')
        }
        $res.ContentLength64 = $bytes.Length
        $res.OutputStream.Write($bytes, 0, $bytes.Length)
    } catch {
        Write-Host $_.Exception.Message
    } finally {
        $res.Close()
    }
}
