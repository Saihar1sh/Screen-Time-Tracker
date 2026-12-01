<#
  Build dist\ScreenTimeHUD.exe (single file, no console) + dist\ScreenTimeHUD.exe.sha256

  .\build.ps1                         # version taken from APP_VERSION in screen_time_hud.py
  .\build.ps1 -Version 0.7.1          # override (the release workflow passes the git tag)
  .\build.ps1 -Repo owner/repo        # override the update repository baked into the exe
#>
param(
    [string]$Version = "",
    [string]$Repo = ""
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$src = Get-Content screen_time_hud.py -Raw -Encoding UTF8
if (-not $Version) {
    $Version = [regex]::Match($src, '(?m)^APP_VERSION\s*=\s*"([^"]+)"').Groups[1].Value
}
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Bad version '$Version' (expected X.Y.Z)" }

# Build from a patched copy so the working file is never modified.
$work = Join-Path $PSScriptRoot "build"
New-Item -ItemType Directory -Force $work | Out-Null
$patched = Join-Path $work "screen_time_hud.py"
$text = [regex]::Replace($src, '(?m)^APP_VERSION\s*=\s*"[^"]*"', "APP_VERSION = `"$Version`"")
if ($Repo) {
    $text = [regex]::Replace($text, '(?m)^UPDATE_REPO\s*=\s*"[^"]*"', "UPDATE_REPO = `"$Repo`"")
}
[IO.File]::WriteAllText($patched, $text, (New-Object Text.UTF8Encoding($false)))

$ErrorActionPreference = "Continue"      # PyInstaller logs to stderr; PS 5.1 would treat that as a failure
python tools\make_icon.py
if ($LASTEXITCODE -ne 0) { throw "icon generation failed" }
python tools\make_version_file.py $Version (Join-Path $work "version_info.txt")

python -m PyInstaller --noconfirm --clean --onefile --noconsole `
    --name ScreenTimeHUD `
    --icon (Join-Path $PSScriptRoot "assets\icon.ico") `
    --version-file (Join-Path $work "version_info.txt") `
    --distpath dist --workpath (Join-Path $work "pyi") --specpath $work `
    --hidden-import pystray._win32 `
    --hidden-import win32timezone `
    $patched
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$ErrorActionPreference = "Stop"
$exe = Join-Path $PSScriptRoot "dist\ScreenTimeHUD.exe"
$hash = (Get-FileHash $exe -Algorithm SHA256).Hash.ToLower()
Set-Content -Path "$exe.sha256" -Value "$hash  ScreenTimeHUD.exe" -Encoding ascii
"{0}  v{1}  {2:N1} MB  sha256 {3}" -f $exe, $Version, ((Get-Item $exe).Length / 1MB), $hash
