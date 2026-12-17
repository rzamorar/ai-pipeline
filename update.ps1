# Install only after validating the repository. -Verify never pulls or writes.
param(
    [switch]$NoPull,
    [switch]$Verify,
    [switch]$Check,
    [switch]$Claude,
    [string]$McpServer
)
$ErrorActionPreference = 'Stop'
if (!$NoPull -and !$Verify) {
    & git -C $PSScriptRoot pull --ff-only
    if ($LASTEXITCODE -ne 0) { throw 'Pull failed. Resolve it or use -NoPull.' }
}
$python = Get-Command python3, python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (!$python) { throw 'Python 3.10+ required' }
$arguments = @('-B', (Join-Path $PSScriptRoot 'install.py'))
if ($Verify) { $arguments += '--verify' }
if ($Claude) { $arguments += '--claude' }
if ($McpServer) { $arguments += @('--mcp-server', $McpServer) }
& $python.Source @arguments
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($Check) {
    & $python.Source -B (Join-Path $PSScriptRoot 'skills/stack-dotnet/scripts/quality.py') --check
    exit $LASTEXITCODE
}
