<#
.SYNOPSIS
  Install the SimSpec plug-in into an Abaqus plug-in search path.

.DESCRIPTION
  Default target is the user-level directory %USERPROFILE%\abaqus_plugins,
  which Abaqus searches automatically for every release.  An existing
  installation is renamed to simspec.bak-<timestamp> before the copy, so a
  failed upgrade can always be rolled back.

  Works both from the git checkout (src\abaqus_plugins\simspec) and from an
  unpacked release archive (abaqus_plugins\simspec).

.PARAMETER Target
  Alternative parent directory (the plug-in is placed in <Target>\simspec).

.PARAMETER NoBackup
  Overwrite the previous installation without keeping a backup copy.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\tools\install.ps1
  powershell -ExecutionPolicy Bypass -File .\tools\install.ps1 -Target 'D:\SIMULIA\CAE\plugins\2024'
#>
[CmdletBinding()]
param(
    [string]$Target,
    [switch]$NoBackup
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot

# Accept both layouts: repository checkout and release archive.
$candidates = @(
    (Join-Path $root 'src\abaqus_plugins\simspec'),
    (Join-Path $root 'abaqus_plugins\simspec')
)
$src = $candidates | Where-Object { Test-Path (Join-Path $_ 'simspec_plugin.py') } | Select-Object -First 1
if (-not $src) {
    throw "simspec_plugin.py not found; looked in:`n  $($candidates -join "`n  ")"
}

$version = 'unknown'
$meta = Join-Path $src 'simspec_meta.py'
if (Test-Path $meta) {
    $line = Select-String -Path $meta -Pattern '^VERSION\s*=\s*"([^"]+)"' |
        Select-Object -First 1
    if ($line) { $version = $line.Matches[0].Groups[1].Value }
}

if (-not $Target) {
    $Target = Join-Path $env:USERPROFILE 'abaqus_plugins'
}
$dest = Join-Path $Target 'simspec'

if ((Test-Path $dest) -and (-not $NoBackup)) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $backup = Join-Path $Target ("simspec.bak-" + $stamp)
    Write-Host "Backing up previous installation to: $backup"
    Move-Item -LiteralPath $dest -Destination $backup
}

New-Item -ItemType Directory -Force -Path $dest | Out-Null

# Copy sources, skipping caches left behind by self-tests.
Get-ChildItem -Path $src -Recurse -File | Where-Object {
    $_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -ne '.pyc'
} | ForEach-Object {
    $relative = $_.FullName.Substring($src.Length).TrimStart('\')
    $targetFile = Join-Path $dest $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $targetFile) | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination $targetFile -Force
}

Write-Host "SimSpec $version installed to: $dest"
Write-Host "Start Abaqus/CAE and look for: Plug-ins -> SimSpec"
Write-Host "Uninstall with: powershell -ExecutionPolicy Bypass -File .\tools\uninstall.ps1"
