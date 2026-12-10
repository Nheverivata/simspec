<#
.SYNOPSIS
  Install the SimSpec plug-in into an Abaqus plug-in search path.

.DESCRIPTION
  Default target is the user-level directory %USERPROFILE%\abaqus_plugins,
  which Abaqus searches automatically for every release.  An existing
  installation is renamed to %USERPROFILE%\simspec_backups\simspec.bak-<timestamp>
  before the copy (never inside the plug-in search path: Abaqus would load
  every *_plugin.py it finds there, including old backups).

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
    [switch]$NoBackup,
    [string]$DataRoot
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

$backupHome = Join-Path $env:USERPROFILE 'simspec_backups'
New-Item -ItemType Directory -Force -Path $backupHome | Out-Null

# Stage outside the plug-in search path first: a half-copied directory inside
# %USERPROFILE%\abaqus_plugins would be loaded by CAE as a broken plug-in, and
# a failed copy must never leave the previous installation missing.
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$staging = Join-Path $env:TEMP ('simspec-staging-' + $stamp)

try {
    New-Item -ItemType Directory -Force -Path $staging | Out-Null
    Get-ChildItem -Path $src -Recurse -File | Where-Object {
        $_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -ne '.pyc'
    } | ForEach-Object {
        $relative = $_.FullName.Substring($src.Length).TrimStart('\')
        $targetFile = Join-Path $staging $relative
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $targetFile) | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $targetFile -Force
    }
    if (-not (Test-Path (Join-Path $staging 'simspec_plugin.py'))) {
        throw "staged copy is incomplete: simspec_plugin.py missing"
    }
} catch {
    Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction SilentlyContinue
    throw
}

$backup = $null
if ((Test-Path $dest) -and (-not $NoBackup)) {
    $backup = Join-Path $backupHome ("simspec.bak-" + $stamp)
    $suffix = 1
    while (Test-Path $backup) {
        $suffix += 1
        $backup = Join-Path $backupHome ("simspec.bak-" + $stamp + "-" + $suffix)
    }
    Write-Host "Backing up previous installation to: $backup"
    Move-Item -LiteralPath $dest -Destination $backup
}

try {
    if (Test-Path $dest) {
        Remove-Item -LiteralPath $dest -Recurse -Force
    }
    Move-Item -LiteralPath $staging -Destination $dest
} catch {
    Write-Host "Install failed; restoring the previous installation."
    if (Test-Path $dest) { Remove-Item -LiteralPath $dest -Recurse -Force -ErrorAction SilentlyContinue }
    if ($backup) { Move-Item -LiteralPath $backup -Destination $dest }
    throw
}

if ($DataRoot) {
    $rootScript = Join-Path $PSScriptRoot 'set_data_root.ps1'
    if (Test-Path $rootScript) {
        Write-Host "Setting data root to: $DataRoot"
        & powershell -NoProfile -ExecutionPolicy Bypass -File $rootScript -Path $DataRoot
    } else {
        Write-Host "set_data_root.ps1 not found next to install.ps1; skipping -DataRoot."
    }
}

# Old releases of this script kept backups inside the search path, where CAE
# loaded them as extra plug-ins.  Move any leftovers out.
Get-ChildItem -Path $Target -Directory -Filter 'simspec.bak-*' -ErrorAction SilentlyContinue |
    ForEach-Object {
        $moved = Join-Path $backupHome $_.Name
        Write-Host "Moving stray backup out of the plug-in search path: $($_.Name)"
        Move-Item -LiteralPath $_.FullName -Destination $moved -Force
    }

Write-Host "SimSpec $version installed to: $dest"
Write-Host "Start Abaqus/CAE and look for: Plug-ins -> SimSpec"
Write-Host "Uninstall with: powershell -ExecutionPolicy Bypass -File .\tools\uninstall.ps1"
