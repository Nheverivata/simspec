<#
.SYNOPSIS
  Move the SimSpec data root (settings, generated packages, job files) to
  another drive, e.g. off the system disk.

.DESCRIPTION
  Everything SimSpec generates lives under one data root:

    <root>\settings.json    user settings (language, output dir, last job)
    <root>\out\             generated spec/prompt/plan/report, .inp and job files

  The plug-in finds a relocated root in two ways (checked in this order):

    1. the SIMSPEC_HOME environment variable, or
    2. a one-line home.txt inside %USERPROFILE%\.simspec containing the path.

  This script writes the home.txt pointer, so the move takes effect the next
  time Abaqus/CAE starts - no logoff or Explorer restart needed.

.PARAMETER Path
  New data root. Default: E:\Abaqus\simspec

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\tools\set_data_root.ps1
  powershell -ExecutionPolicy Bypass -File .\tools\set_data_root.ps1 -Path 'D:\SimData\simspec'
#>
[CmdletBinding()]
param(
    [string]$Path = 'E:\Abaqus\simspec'
)

$ErrorActionPreference = 'Stop'

$Path = [System.IO.Path]::GetFullPath($Path)
$old = Join-Path $env:USERPROFILE '.simspec'

New-Item -ItemType Directory -Force -Path (Join-Path $Path 'out') | Out-Null

if (Test-Path $old) {
    Get-ChildItem -LiteralPath $old -Force | Where-Object { $_.Name -ne 'home.txt' } |
        ForEach-Object {
            $dest = Join-Path $Path $_.Name
            if ($_.PSIsContainer) {
                New-Item -ItemType Directory -Force -Path $dest | Out-Null
                Get-ChildItem -LiteralPath $_.FullName -Force | ForEach-Object {
                    Move-Item -LiteralPath $_.FullName -Destination (Join-Path $dest $_.Name) -Force
                }
                Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
            } else {
                Move-Item -LiteralPath $_.FullName -Destination $dest -Force
            }
        }
} else {
    New-Item -ItemType Directory -Force -Path $old | Out-Null
}

Set-Content -LiteralPath (Join-Path $old 'home.txt') -Value $Path -Encoding ASCII
New-Item -ItemType Directory -Force -Path (Join-Path $Path 'out') | Out-Null

Write-Host "SimSpec data root: $Path"
Write-Host "Pointer file     : $(Join-Path $old 'home.txt')"
Write-Host "Next CAE start   : output goes to $(Join-Path $Path 'out')"
