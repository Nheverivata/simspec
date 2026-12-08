<#
.SYNOPSIS
  Install the SimSpec plug-in into an Abaqus plug-in search path.

.DESCRIPTION
  Default target is the user-level directory %USERPROFILE%\abaqus_plugins,
  which Abaqus searches automatically for every release.

.PARAMETER Target
  Alternative parent directory (the plug-in is placed in <Target>\simspec).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\tools\install.ps1
  powershell -ExecutionPolicy Bypass -File .\tools\install.ps1 -Target 'D:\SIMULIA\CAE\plugins\2024'
#>
[CmdletBinding()]
param(
    [string]$Target
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$src  = Join-Path $root 'src\abaqus_plugins\simspec'
if (-not (Test-Path $src)) {
    throw "source directory not found: $src"
}

if (-not $Target) {
    $Target = Join-Path $env:USERPROFILE 'abaqus_plugins'
}
$dest = Join-Path $Target 'simspec'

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

Write-Host "SimSpec installed to: $dest"
Write-Host "Start Abaqus/CAE and look for: Plug-ins -> SimSpec"
