# Build the three demo decks through Abaqus/CAE (noGUI) and check the result.
# Usage:  powershell.exe -NoProfile -ExecutionPolicy Bypass -File tests\run_cae_build.ps1 [-Abaqus <abq2024.bat>]
# (Windows PowerShell 5.1 is fine; pwsh is not required.)
param(
    [string]$Abaqus = "D:\SIMULIA\Commands\abq2024.bat"
)
# Abaqus writes the license banner to stderr; with "Stop" PowerShell 5.1 would
# abort on that native stderr even though the tool succeeded.
$ErrorActionPreference = "Continue"
$here = $PSScriptRoot
$root = Split-Path $here -Parent
$plugin = Join-Path $root "src\abaqus_plugins\simspec"
$build = Join-Path $here "build"

if (-not (Test-Path $Abaqus)) { throw "abq2024.bat not found: $Abaqus" }
New-Item -ItemType Directory -Force -Path $build | Out-Null
& $Abaqus python (Join-Path $here "dump_specs.py") | Out-Null

$failures = 0
foreach ($name in @("tensile", "compression", "bending")) {
    $spec = Join-Path $build "${name}_spec.json"
    $out = Join-Path $build "${name}_result.json"
    $log = Join-Path $build "${name}.log"
    if (Test-Path $out) { Remove-Item $out -Force }
    $env:SIMSPEC_PLUGIN_DIR = $plugin
    $env:SIMSPEC_BUILD_SPEC = $spec
    $env:SIMSPEC_BUILD_OUT = $out
    & $Abaqus cae "noGUI=$(Join-Path $here 'build_inp_noGUI.py')" *> $log
    if (-not (Test-Path $out)) {
        Write-Host "FAIL $name : CAE produced no result (see $log)"
        $failures++
        continue
    }
    $result = Get-Content $out -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $result.ok) {
        Write-Host "FAIL $name : $($result.error)"
        $failures++
        continue
    }
    $text = Get-Content $result.inp -Raw
    $missing = @()
    foreach ($marker in @("*Material, name=PLA", "*Elastic", "*Static",
                          "*Boundary", "*Element, type=C3D8R", "*End Step")) {
        if ($text.IndexOf($marker) -lt 0) { $missing += $marker }
    }
    if ($missing.Count -gt 0) {
        Write-Host "FAIL $name : inp misses $($missing -join ', ')"
        $failures++
    } else {
        Write-Host ("ok   {0,-12} ops={1} warnings={2} inp={3}" -f `
            $name, $result.ops, ($result.warnings -join ","), (Split-Path $result.inp -Leaf))
    }
}

# The same route the GUI takes: spec -> kernel command -> model + inp.
$spec = Join-Path $build "tensile_spec.json"
$out = Join-Path $build "kernel_result.json"
$log = Join-Path $build "kernel.log"
if (Test-Path $out) { Remove-Item $out -Force }
$env:SIMSPEC_PLUGIN_DIR = $plugin
$env:SIMSPEC_SPEC = $spec
$env:SIMSPEC_RESULT = $out
& $Abaqus cae "noGUI=$(Join-Path $here 'build_via_kernel_noGUI.py')" *> $log
$text = Get-Content $log -Raw
if ($text -match "Unicode object to locale|Abaqus Error") {
    Write-Host "FAIL kernel : CAE console reported an error (see $log)"
    $failures++
} elseif (-not (Test-Path $out)) {
    Write-Host "FAIL kernel : CAE produced no result (see $log)"
    $failures++
} else {
    $result = Get-Content $out -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $result.ok -or -not $result.build) {
        Write-Host "FAIL kernel : $($result.error)"
        $failures++
    } elseif (-not (Test-Path $result.inp)) {
        Write-Host "FAIL kernel : inp was not written ($($result.inp))"
        $failures++
    } else {
        Write-Host ("ok   {0,-12} build={1} inp={2}" -f `
            "kernel", $result.build, (Split-Path $result.inp -Leaf))
    }
}

if ($failures -gt 0) {
    Write-Host "$failures scenario(s) failed"
    exit 1
}
Write-Host "all CAE build checks passed"
exit 0
