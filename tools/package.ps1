<#
.SYNOPSIS
  Build a release archive of the SimSpec plug-in.

.DESCRIPTION
  Creates dist\simspec-<version>.zip with a self-contained layout:

    simspec-<version>\
      abaqus_plugins\simspec\...   the plug-in itself
      install.ps1 / uninstall.ps1  one-click install for end users
      README.md / CHANGELOG.md
      docs\                        manual and compatibility matrix
      examples\                    ready-to-use specs

  The staging directory is removed afterwards; only the zip remains.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\tools\package.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$src  = Join-Path $root 'src\abaqus_plugins\simspec'
if (-not (Test-Path (Join-Path $src 'simspec_plugin.py'))) {
    throw "source directory not found: $src"
}

$version = '0.0.0'
$line = Select-String -Path (Join-Path $src 'simspec_meta.py') `
    -Pattern '^VERSION\s*=\s*"([^"]+)"' | Select-Object -First 1
if ($line) { $version = $line.Matches[0].Groups[1].Value }

$dist = Join-Path $root 'dist'
$stageRoot = Join-Path $root '.build\package'
$stage = Join-Path $stageRoot ("simspec-" + $version)
$zip = Join-Path $dist ("simspec-" + $version + ".zip")

if (Test-Path $stageRoot) { Remove-Item -LiteralPath $stageRoot -Recurse -Force }
New-Item -ItemType Directory -Force -Path $stage | Out-Null
New-Item -ItemType Directory -Force -Path $dist | Out-Null

# 1) plug-in sources
$pluginDest = Join-Path $stage 'abaqus_plugins\simspec'
New-Item -ItemType Directory -Force -Path $pluginDest | Out-Null
Get-ChildItem -Path $src -Recurse -File | Where-Object {
    $_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -ne '.pyc'
} | ForEach-Object {
    $relative = $_.FullName.Substring($src.Length).TrimStart('\')
    $target = Join-Path $pluginDest $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath $_.FullName -Destination $target -Force
}

# 2) end-user scripts
Copy-Item -LiteralPath (Join-Path $root 'tools\install.ps1')      -Destination $stage -Force
Copy-Item -LiteralPath (Join-Path $root 'tools\uninstall.ps1')    -Destination $stage -Force
Copy-Item -LiteralPath (Join-Path $root 'tools\set_data_root.ps1') -Destination $stage -Force
$stageTools = Join-Path $stage 'tools'
New-Item -ItemType Directory -Force -Path $stageTools | Out-Null
Copy-Item -LiteralPath (Join-Path $root 'tools\build_spec_gui.py') -Destination $stageTools -Force

# 3) documents and examples
foreach ($name in @('README.md', 'README.zh-CN.md', 'CHANGELOG.md', 'LICENSE', 'NOTICE')) {
    $path = Join-Path $root $name
    if (Test-Path $path) { Copy-Item -LiteralPath $path -Destination $stage -Force }
}
$docsDest = Join-Path $stage 'docs'
New-Item -ItemType Directory -Force -Path $docsDest | Out-Null
# Chinese-named documents (manual, marketplace copy) start with a non-ASCII
# character; COMPAT.md is ASCII and is listed explicitly.  Avoid embedding
# Chinese literals here: Windows PowerShell 5.1 reads BOM-less .ps1 as ANSI.
$docFiles = @(Get-ChildItem (Join-Path $root 'docs') -Filter '*.md' |
    Where-Object { $_.Name -notmatch '^[A-Za-z]' })
$compat = Join-Path $root 'docs\COMPAT.md'
if (Test-Path $compat) { $docFiles += Get-Item $compat }
$docFiles | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $docsDest -Force
}
$examplesDest = Join-Path $stage 'examples'
New-Item -ItemType Directory -Force -Path $examplesDest | Out-Null
Copy-Item -Path (Join-Path $root 'examples\*.json') -Destination $examplesDest -Force
Copy-Item -Path (Join-Path $root 'examples\geometry') -Destination $examplesDest -Recurse -Force

# 4) zip
if (Test-Path $zip) { Remove-Item -LiteralPath $zip -Force }
Compress-Archive -Path (Join-Path $stageRoot 'simspec-*') -DestinationPath $zip
Remove-Item -LiteralPath $stageRoot -Recurse -Force

Write-Host "Built: $zip"
Write-Host ("Entries: {0}" -f ((Get-ChildItem -Path (Split-Path $zip) -Filter 'simspec-*.zip').Name))
