<#
.SYNOPSIS
  Pull the latest ai-pipeline and install its agents and skills for Copilot, and for Codex
  when Codex is on this machine (VS Code extension, app or CLI).
  Safe to run any time; works for first-time setup too.
  Windows PowerShell 5.1 and PowerShell 7 (Windows, macOS, Linux).

.EXAMPLE
  ./update.ps1            # git pull, install, ensure the global ignore
  ./update.ps1 -NoPull    # install what's in this folder without pulling
  ./update.ps1 -Check     # also check the .NET quality tools
#>
param(
    [switch]$NoPull,
    [switch]$Check
)

# 'Continue' so git's progress messages on stderr don't stop the script in Windows PowerShell 5.1.
$ErrorActionPreference = 'Continue'
$repo = $PSScriptRoot
$agentsDir = Join-Path (Join-Path $HOME '.copilot') 'agents'
$skillsDir = Join-Path (Join-Path $HOME '.copilot') 'skills'

function Write-IfChanged([string]$Path, [string]$Text) {
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force $dir | Out-Null }
    if ((Test-Path -LiteralPath $Path) -and ([System.IO.File]::ReadAllText($Path) -eq $Text)) { return $false }
    [System.IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding($false)))
    return $true
}

function Read-Agent([string]$Path) {
    $text = [System.IO.File]::ReadAllText($Path) -replace "`r`n", "`n"
    $end = $text.IndexOf("`n---`n", 4)
    $front = $text.Substring(4, $end - 4)
    $body = $text.Substring($end + 5).Trim()
    $name = ''; $desc = ''
    foreach ($line in ($front -split "`n")) {
        if ($line -match '^name:\s*(.+)$') { $name = $matches[1].Trim() }
        elseif ($line -match '^description:\s*(.+)$') { $desc = $matches[1].Trim() }
    }
    return [pscustomobject]@{ Name = $name; Description = $desc; Body = $body }
}

function Get-FileHashOrEmpty([string]$Path) {
    if (Test-Path -LiteralPath $Path) { return (Get-FileHash -LiteralPath $Path).Hash }
    return ''
}

# 1. Pull
if (-not $NoPull) {
    Write-Output '== Pull =='
    & git -C $repo pull --ff-only 2>&1 | ForEach-Object { "  $_" }
    if ($LASTEXITCODE -ne 0) {
        Write-Output '  git pull failed (local changes or diverged branch). Fix it, or rerun with -NoPull.'
        exit 1
    }
}
$commit = ("$(& git -C $repo rev-parse --short HEAD 2>$null)").Trim()

# 2. Agents
Write-Output '== Agents =='
New-Item -ItemType Directory -Force $agentsDir, $skillsDir | Out-Null
$changed = 0; $same = 0
$repoAgents = Get-ChildItem (Join-Path $repo 'agents') -Filter 'pipe-*.agent.md'
foreach ($file in $repoAgents) {
    $dest = Join-Path $agentsDir $file.Name
    if ((Get-FileHashOrEmpty $dest) -eq (Get-FileHash -LiteralPath $file.FullName).Hash) { $same++; continue }
    Copy-Item -LiteralPath $file.FullName -Destination $dest -Force
    Write-Output "  updated $($file.Name)"
    $changed++
}
Write-Output "  $changed updated, $same unchanged"
$repoNames = @($repoAgents | ForEach-Object { $_.Name })
Get-ChildItem $agentsDir -Filter 'pipe-*.agent.md' | Where-Object { $repoNames -notcontains $_.Name } |
    ForEach-Object { Write-Output "  not in the repo any more (delete it if you don't need it): $($_.FullName)" }

# 3. Skills
Write-Output '== Skills =='
foreach ($skill in Get-ChildItem (Join-Path $repo 'skills') -Directory) {
    $dest = Join-Path $skillsDir $skill.Name
    New-Item -ItemType Directory -Force $dest | Out-Null
    $before = @(Get-ChildItem $dest -Recurse -File | Get-FileHash | ForEach-Object { $_.Hash }) -join ','
    Copy-Item -Path (Join-Path $skill.FullName '*') -Destination $dest -Recurse -Force
    $after = @(Get-ChildItem $dest -Recurse -File | Get-FileHash | ForEach-Object { $_.Hash }) -join ','
    $state = if ($before -eq $after) { 'unchanged' } else { 'updated' }
    Write-Output "  $($skill.Name): $state"
}

# 4. Codex (VS Code extension, app or CLI): same team, generated from the files above
$useCodex = (Test-Path -LiteralPath (Join-Path $HOME '.codex')) -or [bool](Get-Command codex -ErrorAction SilentlyContinue)
if ($useCodex) {
    Write-Output '== Codex =='
    $codexSkills = Join-Path (Join-Path $HOME '.agents') 'skills'
    $codexAgents = Join-Path (Join-Path $HOME '.codex') 'agents'
    New-Item -ItemType Directory -Force $codexSkills, $codexAgents | Out-Null

    # Shared skills (ub-mode, stack-*)
    foreach ($skill in Get-ChildItem (Join-Path $repo 'skills') -Directory) {
        $dest = Join-Path $codexSkills $skill.Name
        New-Item -ItemType Directory -Force $dest | Out-Null
        Copy-Item -Path (Join-Path $skill.FullName '*') -Destination $dest -Recurse -Force
    }
    Write-Output "  shared skills copied to $codexSkills"

    # Planner, implementer and review lead become skills you pick with $ ; reviewers become custom agents.
    $note = 'Codex note: Codex has no handoff buttons - when these instructions mention one, tell me the next step instead. Ignore Copilot-only details such as tool lists.'
    $codexChanged = 0
    foreach ($file in $repoAgents) {
        $a = Read-Agent $file.FullName
        $desc = $a.Description -replace '"', "'"
        if ($a.Name -like 'pipe-review-*') {
            if ($a.Body.Contains("'''")) { Write-Output "  skipped $($a.Name): its text contains three single quotes"; continue }
            $toml = "# Generated by ai-pipeline update.ps1 from agents/$($file.Name). Edit that file, not this one.`n" +
                    "name = `"$($a.Name)`"`ndescription = `"$desc`"`nsandbox_mode = `"read-only`"`n" +
                    "developer_instructions = '''`n$($a.Body)`n'''`n"
            if (Write-IfChanged (Join-Path $codexAgents "$($a.Name).toml") $toml) { Write-Output "  agent $($a.Name): updated"; $codexChanged++ }
        }
        else {
            $skillMd = "---`nname: $($a.Name)`ndescription: `"$desc`"`n---`n" +
                       "<!-- Generated by ai-pipeline update.ps1 from agents/$($file.Name). Edit that file, not this one. -->`n`n" +
                       "$note`n`n$($a.Body)`n"
            if (Write-IfChanged (Join-Path (Join-Path $codexSkills $a.Name) 'SKILL.md') $skillMd) { Write-Output "  skill $($a.Name): updated"; $codexChanged++ }
        }
    }
    Write-Output "  $codexChanged Codex files updated. In Codex type `$pipe-planner (or /skills) to start."
}

# 5. Global git ignore for the agents' notes folder
Write-Output '== Git ignore =='
$ignore = ("$(& git config --global core.excludesFile 2>$null)").Trim()
if (-not $ignore) {
    $ignore = Join-Path $HOME '.gitignore_global'
    & git config --global core.excludesFile $ignore
}
if ($ignore.StartsWith('~')) { $ignore = $HOME + $ignore.Substring(1) }
if ((Test-Path -LiteralPath $ignore) -and (Select-String -LiteralPath $ignore -Pattern '^\.ai-pipeline/$' -Quiet)) {
    Write-Output "  .ai-pipeline/ already ignored ($ignore)"
} else {
    Add-Content -LiteralPath $ignore '.ai-pipeline/'
    Write-Output "  added .ai-pipeline/ to $ignore"
}

# 6. Optional tool check
if ($Check) {
    Write-Output '== .NET quality tools =='
    & (Join-Path (Join-Path (Join-Path $skillsDir 'stack-dotnet') 'scripts') 'ub-quality.ps1') -Check
}

Write-Output ''
Write-Output "Done (ai-pipeline $commit). Restart VS Code if anything was updated."
