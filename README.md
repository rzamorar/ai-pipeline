# ai-pipeline

**Using it day to day: see [USAGE.md](USAGE.md).**

My personal AI engineering team for GitHub Copilot. One agent writes the code; the others plan and review. I approve every step. Works in any repo, and nothing AI-related is ever committed to the projects I work on.

## Shared knowledge

- `skills/ub-mode`: the principles every agent follows (First Make it Work, then Make it Right, then Follow Practice). Improve the standard there once and the whole team changes.
- `skills/stack-<name>`: how to build, test and quality-check one stack. The planner detects the stack at the start and records it in the plan; **dotnet is the default**. Add a stack by adding one folder.
  - `skills/stack-dotnet`: commands, quality gates and the dotnet-quality toolkit (CRAP, duplication, mutation, analyzers, clean architecture) in `scripts/`. Nothing is written to your repos.

### .NET quality prerequisites (per machine)
.NET SDK 10+, Python 3, `npm install -g jscpd`, optional `dotnet tool install -g dotnet-stryker`, and PowerShell 7 (`pwsh`) on macOS. Check with:
```bash
pwsh ~/.copilot/skills/stack-dotnet/scripts/ub-quality.ps1 -Check
```

## The team

| Agent | Writes? | Job |
| --- | --- | --- |
| `pipe-planner` | Notes only | Sizes the work, asks questions, proposes 2-3 approaches, decides fit vs redesign, writes the plan with ACs and tasks that state their failing and passing proofs |
| `pipe-implementer` | **Code + tests** (the only writer) | TDD per task, small local commit per verified task, stops after 4 tasks or ~100 lines, runs the quality checks |
| `pipe-review` | Notes only | Review lead: stage 1 spec compliance, stage 2 five quality reviewers in parallel, one scorecard |
| `pipe-review-spec` | No (hidden) | Stage 1: does it do exactly what the plan says - no less, no more |
| `pipe-review-architecture` | No (hidden) | Layers, dependency direction, domain model, boundaries, shared state |
| `pipe-review-practices` | No (hidden) | Root-cause fixes, simplicity, error handling, conventions, analyzer warnings |
| `pipe-review-readability` | No (hidden) | Names, CRAP < 10, nesting, duplication, comments, dead code |
| `pipe-review-tests` | No (hidden) | Behavior not implementation, the "returns nothing" test, edge cases, coverage |
| `pipe-review-security` | No (hidden) | Input validation, injection, secrets, authorization, N+1, unbounded work, sync-over-async |

Hidden reviewers don't show in the agents dropdown; only the review lead calls them.

**Models** (set with a `model:` line in each agent's frontmatter, using the exact name from Copilot's model picker):
| Role | Model |
| --- | --- |
| Planner | Strongest available |
| Implementer | Strong coding model |
| Architecture, practices, security reviewers | Strong, different from the implementer's |
| Spec, readability, tests reviewers | Lighter, cheaper model |
| Review lead | Capable general model |

## How a task flows

1. **Planner** sizes the work (Light or Full) and writes the plan. -> **I approve.** (Always, even for Light.)
2. **Implementer** works task by task with TDD, commits locally, stops after 4 tasks or ~100 lines.
3. **Review lead** runs stage 1 (spec compliance). Only if it passes, stage 2 runs five quality reviewers in parallel. One scorecard, findings labeled Critical / Important / Nit / FYI with confidence. -> **I pick which IDs get fixed.**
4. Implementer fixes only those; the review lead re-checks only those.
5. Repeat until done. **I push.**

Anyone can raise a redesign; only the planner plans it, only I approve it, only the implementer writes it.

Agent notes go in `.ai-pipeline/<branch>/` inside each repo. Git ignores that folder globally, so it is never committed.

## Three layers of quality

1. **Automatic checks** (pass/fail): tests, coverage, analyzers, architecture tests. Set up per repo.
2. **Reviewers** (judgment): one per quality, each with a checklist inside its agent file.
3. **Me**: final call on every finding.

## Set up on a new machine

Do these once per machine, in order. Then follow [USAGE.md](USAGE.md).

**Shortcut:** after cloning (step 1), `update.ps1` does steps 2-4 for you:
- macOS: `pwsh ~/dev/ai-pipeline/update.ps1 -Check`
- Windows: `powershell -ExecutionPolicy Bypass -File C:\Data\dev\ai-pipeline\update.ps1 -Check`

### macOS (Terminal)

1. **Clone**
   ```bash
   git clone git@github.com:rzamorar/ai-pipeline.git ~/dev/ai-pipeline
   ```
2. **Install agents and skills**
   ```bash
   mkdir -p ~/.copilot/agents ~/.copilot/skills
   cp ~/dev/ai-pipeline/agents/*.agent.md ~/.copilot/agents/
   cp -R ~/dev/ai-pipeline/skills/* ~/.copilot/skills/
   ```
3. **Ignore `.ai-pipeline/` in every repo**
   ```bash
   [ -z "$(git config --global core.excludesFile)" ] && git config --global core.excludesFile ~/.gitignore_global
   f="$(git config --global core.excludesFile | sed "s|^~|$HOME|")"; grep -qxF ".ai-pipeline/" "$f" 2>/dev/null || echo ".ai-pipeline/" >> "$f"
   ```
4. **Check the .NET quality tools** (install what it lists; needs `brew install powershell` first if `pwsh` is missing)
   ```bash
   pwsh ~/.copilot/skills/stack-dotnet/scripts/ub-quality.ps1 -Check
   ```

### Windows (PowerShell)

1. **Clone**
   ```powershell
   git clone https://github.com/rzamorar/ai-pipeline.git C:\Data\dev\ai-pipeline
   ```
2. **Install agents and skills**
   ```powershell
   New-Item -ItemType Directory -Force $HOME\.copilot\agents, $HOME\.copilot\skills | Out-Null
   Copy-Item C:\Data\dev\ai-pipeline\agents\*.agent.md $HOME\.copilot\agents\
   Copy-Item C:\Data\dev\ai-pipeline\skills\* $HOME\.copilot\skills\ -Recurse -Force
   ```
3. **Ignore `.ai-pipeline/` in every repo**
   ```powershell
   if (-not (git config --global core.excludesFile)) { git config --global core.excludesFile "$HOME\.gitignore_global" }
   $f = (git config --global core.excludesFile) -replace '^~', $HOME
   if (-not ((Test-Path $f) -and (Select-String -Path $f -Pattern '^\.ai-pipeline/$' -Quiet))) { Add-Content $f ".ai-pipeline/" }
   ```
4. **Check the .NET quality tools** (install what it lists)
   ```powershell
   powershell -ExecutionPolicy Bypass -File $HOME\.copilot\skills\stack-dotnet\scripts\ub-quality.ps1 -Check
   ```

### Both
5. **Remove clashes:** if a project has its own `ub-mode` skill (for example in `.github/skills/`), remove or rename that copy so only this one is used.
6. **Restart VS Code** (quit fully). The agents dropdown shows `pipe-planner`, `pipe-implementer` and `pipe-review`; the six reviewers stay hidden on purpose.
7. **Verify the ignore** inside any repo: `git check-ignore -v .ai-pipeline/test.md` should print your global ignore file.

## Update

Edit agents or skills here, note the change in `CHANGELOG.md`, commit, push. On every other machine just run:

- macOS: `pwsh ~/dev/ai-pipeline/update.ps1`
- Windows: `powershell -ExecutionPolicy Bypass -File C:\Data\dev\ai-pipeline\update.ps1`

It pulls, installs only what changed (for Copilot, and for Codex when `~/.codex` exists), keeps the global ignore in place, and lists any old `pipe-*` agents you may want to delete. Add `-Check` to also check the .NET quality tools, or `-NoPull` to install without pulling. Restart VS Code if anything was updated.
