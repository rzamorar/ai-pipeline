# PowerShell 5.1 / 7 entry point. All native check results are collected in quality.py.
param(
    [string]$Path = (Get-Location).Path,
    [string]$Target,
    [string]$Baseline,
    [switch]$BaselineOnly,
    [string[]]$TestProjects,
    [Alias('Filter')][string]$ReportFilter,
    [string]$Mutate,
    [string]$MutateProject,
    [switch]$CleanArchitecture,
    [switch]$Check,
    [switch]$Refresh
)
$ErrorActionPreference = 'Stop'
$python = Get-Command python3, python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (!$python) { Write-Output 'Python 3.10+ required'; exit 2 }
$arguments = @((Join-Path $PSScriptRoot 'quality.py'), '--path', $Path)
foreach ($item in @('Target','Baseline','ReportFilter','Mutate','MutateProject')) {
    $value = Get-Variable $item -ValueOnly
    if ($value) { $arguments += @("--$item", $value) }
}
if ($TestProjects) { $arguments += @('--tests', ($TestProjects -join ',')) }
if ($BaselineOnly) { $arguments += '--baseline-only' }
if ($CleanArchitecture) { $arguments += '--clean-architecture' }
if ($Check) { $arguments += '--check' }
if ($Refresh) { $arguments += '--refresh' }
& $python.Source @arguments
exit $LASTEXITCODE
