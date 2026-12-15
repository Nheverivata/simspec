# Mirror the Chinese README to the user's desktop for quick reference.
# The desktop name is built from char codes to keep this script pure ASCII
# (Windows PowerShell 5.1 reads BOM-less scripts as ANSI).
param(
    [string]$Dest
)

$root = Split-Path -Parent $PSScriptRoot
$src = Join-Path $root 'README.zh-CN.md'
if (-not (Test-Path -LiteralPath $src)) {
    Write-Error "Missing source: $src"
    exit 1
}
if (-not $Dest) {
    $name = 'SimSpec-README-' + [char]0x4E2D + [char]0x6587 + [char]0x7248 + '.md'
    $Dest = Join-Path ([Environment]::GetFolderPath('Desktop')) $name
}
Copy-Item -LiteralPath $src -Destination $Dest -Force
Write-Host "Synced Chinese README -> $Dest"
