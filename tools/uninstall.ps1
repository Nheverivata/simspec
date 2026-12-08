<#
.SYNOPSIS
  Remove the SimSpec plug-in from an Abaqus plug-in directory.

.DESCRIPTION
  Deletes the <Target>\simspec directory (default %USERPROFILE%\abaqus_plugins).
  Only that directory is touched; Abaqus itself and other plug-ins are untouched.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\tools\uninstall.ps1
#>
[CmdletBinding()]
param(
    [string]$Target
)

$ErrorActionPreference = 'Stop'

if (-not $Target) {
    $Target = Join-Path $env:USERPROFILE 'abaqus_plugins'
}
$dest = Join-Path $Target 'simspec'

if (-not (Test-Path $dest)) {
    Write-Host "Nothing to remove: $dest does not exist."
    return
}

Write-Host "Removing: $dest"
Remove-Item -LiteralPath $dest -Recurse -Force
Write-Host "SimSpec removed. Restart Abaqus/CAE to unload it."
