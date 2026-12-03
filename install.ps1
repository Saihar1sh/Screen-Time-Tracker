<#
  Install / update / remove Screen Time HUD (by SHM Tools) on any Windows PC. No admin rights and no GitHub login needed.

  Install (paste in PowerShell):
    irm https://raw.githubusercontent.com/Saihar1sh/Screen-Time-Tracker/main/install.ps1 | iex

  Remove:  & ([scriptblock]::Create((irm https://raw.githubusercontent.com/Saihar1sh/Screen-Time-Tracker/main/install.ps1))) -Uninstall
  (Your logs in %APPDATA%\ScreenTimeHUD are kept on uninstall.)
#>
param(
    [string]$Repo = "Saihar1sh/Screen-Time-Tracker",
    [switch]$Uninstall,
    [switch]$NoAutostart,
    [switch]$NoLaunch
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"

$dir  = Join-Path $env:LOCALAPPDATA "Programs\ScreenTimeHUD"
$exe  = Join-Path $dir "ScreenTimeHUD.exe"
$lnk  = Join-Path ([Environment]::GetFolderPath("Programs")) "Screen Time HUD.lnk"
$runKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"

function Stop-Running {
    Get-Process ScreenTimeHUD -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $exe } | Stop-Process -Force
    Start-Sleep -Milliseconds 800
}

if ($Uninstall) {
    Stop-Running
    Remove-ItemProperty -Path $runKey -Name ScreenTimeHUD -ErrorAction SilentlyContinue
    Remove-Item $lnk -Force -ErrorAction SilentlyContinue
    Remove-Item $dir -Recurse -Force -ErrorAction SilentlyContinue
    "Screen Time HUD removed. Your data is still in $env:APPDATA\ScreenTimeHUD (delete that folder to remove it too)."
    return
}

if ($Repo -notmatch '^[\w.-]+/[\w.-]+$') { throw "Bad repository name '$Repo'" }
"Screen Time HUD - by SHM Tools"
"Looking up the latest release of $Repo ..."
$headers = @{ "User-Agent" = "ScreenTimeHUD-installer" }
$base = $null
try {
    $rel = Invoke-RestMethod "https://api.github.com/repos/$Repo/releases/latest" -Headers $headers
    $tag = $rel.tag_name
} catch {
    # API rate-limited or unreachable: the plain web redirect needs no API at all
    $r = Invoke-WebRequest "https://github.com/$Repo/releases/latest" -MaximumRedirection 0 -ErrorAction SilentlyContinue -Headers $headers
    $loc = $r.Headers.Location
    if (-not $loc) { throw "No release found for $Repo yet." }
    $tag = ($loc.ToString() -split "/")[-1]
}
if (-not $tag) { throw "No release found for $Repo yet." }
$base = "https://github.com/$Repo/releases/download/$tag"

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("sthud_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
    "Downloading $tag ..."
    Invoke-WebRequest "$base/ScreenTimeHUD.exe"        -OutFile "$tmp\ScreenTimeHUD.exe"        -Headers $headers
    Invoke-WebRequest "$base/ScreenTimeHUD.exe.sha256" -OutFile "$tmp\ScreenTimeHUD.exe.sha256" -Headers $headers
    $want = ([regex]::Match((Get-Content "$tmp\ScreenTimeHUD.exe.sha256" -Raw), '\b[0-9a-fA-F]{64}\b')).Value.ToLower()
    $got  = (Get-FileHash "$tmp\ScreenTimeHUD.exe" -Algorithm SHA256).Hash.ToLower()
    if (-not $want -or $got -ne $want) { throw "Checksum mismatch - download discarded." }
    "Checksum OK."

    Stop-Running
    New-Item -ItemType Directory -Force $dir | Out-Null
    Move-Item "$tmp\ScreenTimeHUD.exe" $exe -Force
    Unblock-File $exe -ErrorAction SilentlyContinue
} finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = $exe
$s.WorkingDirectory = $dir
$s.Description = "Screen Time HUD by SHM Tools"
$s.Save()

if (-not $NoAutostart) {
    Set-ItemProperty -Path $runKey -Name ScreenTimeHUD -Value ('"' + $exe + '"')
}
"Installed to $dir (Start menu: Screen Time HUD)."
if (-not $NoLaunch) {
    Start-Process $exe
    "Started. Look for its icon in the system tray. It updates itself from now on."
}
