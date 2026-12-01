<#
  Publish a new version:   .\release.ps1 0.7.1 "Short note"
  Bumps APP_VERSION, adds a CHANGELOG line, commits, tags vX.Y.Z and pushes.
  GitHub Actions then builds ScreenTimeHUD.exe and publishes the release; running copies download it automatically.
#>
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [string]$Note = ""
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Version must look like 0.7.1" }
if (git status --porcelain) { throw "Commit or stash your changes first." }
if (git tag --list "v$Version") { throw "Tag v$Version already exists." }

python -m pytest -q tests
if ($LASTEXITCODE -ne 0) { throw "Tests failed - not releasing." }

$f = "screen_time_hud.py"
$t = [IO.File]::ReadAllText((Resolve-Path $f), [Text.Encoding]::UTF8)
$t = [regex]::Replace($t, '(?m)^APP_VERSION\s*=\s*"[^"]*"', "APP_VERSION = `"$Version`"")
[IO.File]::WriteAllText((Resolve-Path $f), $t, (New-Object Text.UTF8Encoding($false)))

$c = [IO.File]::ReadAllText((Resolve-Path "CHANGELOG.md"), [Text.Encoding]::UTF8)
$entry = "## $Version - $(Get-Date -Format yyyy-MM-dd)`n`n- $(if ($Note) { $Note } else { 'Improvements and fixes.' })`n`n"
$c = $c -replace '(?m)^## ', ($entry + '## '), 1
[IO.File]::WriteAllText((Resolve-Path "CHANGELOG.md"), $c, (New-Object Text.UTF8Encoding($false)))

git add -A
git commit -m "Release v$Version"
git tag "v$Version"
git push origin HEAD "v$Version"
"Pushed v$Version. Watch the build: https://github.com/Saihar1sh/Screen-Time-Tracker/actions"
