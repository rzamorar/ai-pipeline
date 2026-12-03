<#
.SYNOPSIS
  Local code quality report for any .NET repository. Changes nothing tracked by git: the build
  writes bin/obj as usual, and reports go to <temp>/ub-quality/<repo>/<branch>.
  Works on Windows PowerShell 5.1 and PowerShell 7 (Windows, macOS, Linux).

.EXAMPLE
  ub-quality.ps1 -Check                            # list missing prerequisites and exit
  ub-quality.ps1                                   # current folder, all checks except mutation
  ub-quality.ps1 -Path ~/dev/MyRepo -Filter "INT007|SupplierInvoice"
  ub-quality.ps1 -Mutate "**/Features/Orders/**/*.cs" -MutateProject My.Application.csproj
#>
param(
    [string]$Path = (Get-Location).Path,
    [string]$Filter = '.',
    [string[]]$Mutate,
    [string]$MutateProject,
    [switch]$SkipTests,
    [switch]$Check
)

$ErrorActionPreference = 'Stop'
$tools = $PSScriptRoot
$targets = Join-Path $tools 'UbQuality.targets'

function Find-Python {
    foreach ($name in 'python3', 'python') {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    return $null
}

function Test-Prerequisites {
    $missing = @()
    $dotnet = Get-Command dotnet -ErrorAction SilentlyContinue
    if (-not $dotnet) { $missing += '.NET SDK 10+ (dotnet) - https://dotnet.microsoft.com/download' }
    else {
        $major = 0
        $sdks = & dotnet --list-sdks 2>$null
        foreach ($line in $sdks) { if ("$line" -match '^(\d+)\.') { $major = [Math]::Max($major, [int]$matches[1]) } }
        if ($major -lt 10) { $missing += ".NET SDK 10+ (found $major) - needed for 'dotnet run archcheck.cs'" }
    }
    if (-not (Find-Python)) { $missing += 'Python 3 (python3 or python) - for crap.py' }
    if (-not (Get-Command jscpd -ErrorAction SilentlyContinue)) { $missing += 'jscpd - npm install -g jscpd' }
    if (-not (Get-Command dotnet-stryker -ErrorAction SilentlyContinue)) { $missing += 'dotnet-stryker (only for -Mutate) - dotnet tool install -g dotnet-stryker' }
    return $missing
}

if ($Check) {
    $missing = Test-Prerequisites
    if ($missing.Count -eq 0) { Write-Output 'All prerequisites found.' }
    else { Write-Output 'Missing:'; $missing | ForEach-Object { Write-Output "  - $_" } }
    Write-Output 'Also needed in each test project: the coverlet.collector package (most test templates include it).'
    exit ([int]($missing.Count -gt 0))
}

$Path = (Resolve-Path $Path).Path
$solution = Get-ChildItem $Path -File | Where-Object { $_.Extension -in '.sln', '.slnx' } | Select-Object -First 1
$target = if ($solution) { $solution.FullName } else { $Path }
# One report folder per repository and branch, so runs on other branches or repos are never overwritten.
function Get-GitValue([string[]]$GitArgs) {
    # Windows PowerShell 5.1 can turn native stderr into a terminating error under 'Stop'.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { return "$(& git -C $Path @GitArgs 2>$null)".Trim() } catch { return '' }
    finally { $ErrorActionPreference = $previous }
}
$branch = Get-GitValue @('rev-parse', '--abbrev-ref', 'HEAD')
if (-not $branch) { $branch = 'no-git' }
$branch = $branch -replace '[\\/:*?"<>|]', '-'
$out = Join-Path (Join-Path (Join-Path ([System.IO.Path]::GetTempPath()) 'ub-quality') (Split-Path $Path -Leaf)) $branch
Remove-Item $out -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $out | Out-Null
$commit = Get-GitValue @('rev-parse', '--short', 'HEAD')
Set-Content (Join-Path $out 'commit.txt') $commit
Write-Output "Report folder: $out (commit $commit)"
$summary = [ordered]@{}
$digest = New-Object System.Collections.Generic.List[string]   # compact summary.md for agents

function Section($title) { Write-Output ""; Write-Output "=== $title ===" }

Section "Analyzers (Sonar, Roslynator, Meziantou, .NET recommended)"
# The analyzers are wired in by this script (CustomAfterMicrosoftCommonTargets), so nothing
# has to be installed above the repository. --no-incremental: analyzers only report on files
# that are actually compiled.
$build = & dotnet build $target -p:UbQuality=true "-p:CustomAfterMicrosoftCommonTargets=$targets" -nologo --no-incremental 2>&1
$build | Set-Content (Join-Path $out 'build.log')
$warnings = $build | ForEach-Object {
    if ("$_" -match '^(?<file>.+?)\((?<line>\d+),\d+\): (?:warning|error) (?<id>[A-Z]+\d+): (?<msg>.*?)(?: \[.*\])?$') {
        [pscustomobject]@{ File = $matches.file; Line = [int]$matches.line; Id = $matches.id; Message = $matches.msg }
    }
} | Where-Object { $_.File -match $Filter } | Sort-Object File, Line, Id -Unique
$warnings | Export-Csv (Join-Path $out 'warnings.csv') -NoTypeInformation
$warnings | Group-Object Id | Sort-Object Count -Descending | Select-Object -First 15 Count, Name,
    @{ n = 'Example'; e = { $_.Group[0].Message.Substring(0, [Math]::Min(90, $_.Group[0].Message.Length)) } } | Format-Table -AutoSize
$security = @($warnings | Where-Object { $_.Id -match '^(MA0009|CA2100|CA3\d{3}|CA5\d{3}|S2068|S4790|S5332|S2077)$' })
$summary['Analyzer warnings'] = @($warnings).Count
$digest.Add('## Analyzer warnings (top rules)')
$warnings | Group-Object Id | Sort-Object Count -Descending | Select-Object -First 10 |
    ForEach-Object { $digest.Add(('- {0} x{1}: {2}' -f $_.Name, $_.Count, $_.Group[0].Message)) }
if (@($warnings).Count -eq 0) { $digest.Add('- none') }
$summary['Security warnings'] = $security.Count
if (-not ($build | Select-String 'Build succeeded')) {
    Write-Host "Build failed; see $(Join-Path $out 'build.log')" -ForegroundColor Red
    exit 1
}

if (-not $SkipTests) {
    Section "Coverage and CRAP (gate: CRAP < 10)"
    $cov = Join-Path $out 'cov'
    & dotnet test $target --no-build --collect "XPlat Code Coverage" --results-directory $cov 2>&1 |
        Select-String 'Passed!|Failed!' | ForEach-Object { $_.Line.Trim() }
    $python = Find-Python
    if ($python) {
        $crap = & $python (Join-Path $tools 'crap.py') $cov --filter $Filter --threshold 10 --top 15
        $crapExit = $LASTEXITCODE
        $crap
        $summary['CRAP >= 10'] = if ($crapExit -eq 0) { 'none' } else { 'see list' }
        $digest.Add('## CRAP (top methods; gate < 10)')
        $crap | Where-Object { "$_".Trim() } | ForEach-Object { $digest.Add("    $_") }
    }
    else {
        Write-Output 'Python 3 not found; skipped CRAP. Run with -Check for details.'
        $summary['CRAP >= 10'] = 'skipped (no Python)'
    }
}

Section "Duplication (jscpd)"
if (Get-Command jscpd -ErrorAction SilentlyContinue) {
    $jscpdIgnore = '**/bin/**,**/obj/**,**/*Test*/**,**/tests/**,**/Migrations/**'
    $dup = & jscpd $Path --format csharp --min-tokens 50 --ignore $jscpdIgnore --reporters console --silent 2>&1 |
        Select-Object -Last 2
    $dup
    $digest.Add('## Duplication')
    $dup | ForEach-Object { $digest.Add("    $_") }
    & jscpd $Path --format csharp --min-tokens 50 --ignore $jscpdIgnore --reporters json --output (Join-Path $out 'dup') --silent 2>&1 | Out-Null
}
else {
    Write-Output 'jscpd not found; skipped duplication. Run with -Check for details.'
    $summary['Duplication'] = 'skipped (no jscpd)'
}

Section "Clean architecture (Domain/Application dependencies)"
Push-Location $tools
try { $arch = & dotnet run archcheck.cs -- $Path 2>&1 | Where-Object { "$_" -notmatch 'warning IL' }; $archExit = $LASTEXITCODE }
finally { Pop-Location }
$arch
$summary['Architecture'] = if ($archExit -eq 0) { 'pass' } else { 'violations' }
$digest.Add('## Architecture')
$arch | Select-Object -First 20 | ForEach-Object { $digest.Add("    $_") }

if ($Mutate) {
    Section "Mutation testing (Stryker.NET)"
    if (-not $solution -or -not $MutateProject) { throw '-Mutate needs a solution file in -Path and -MutateProject <name>.csproj' }
    $mutateArgs = $Mutate | ForEach-Object { '-m'; $_ }
    Push-Location $Path
    try {
        & dotnet-stryker --solution $solution.Name --project $MutateProject @mutateArgs -r json -r html -r Progress -O (Join-Path $out 'stryker') 2>&1 |
            Select-String 'Killed:|Survived:|final mutation' | ForEach-Object { $_.Line.Trim() }
    }
    finally { Pop-Location }
}

Section "Summary"
$summary.GetEnumerator() | ForEach-Object { "{0,-20} {1}" -f $_.Key, $_.Value }
$head = @("# Quality summary", "Commit: $commit  Filter: $Filter", '')
$head += $summary.GetEnumerator() | ForEach-Object { '- {0}: {1}' -f $_.Key, $_.Value }
$head += ''
Set-Content (Join-Path $out 'summary.md') (@($head) + $digest)
Write-Output "Reports: $out  (agents: read summary.md first)"
