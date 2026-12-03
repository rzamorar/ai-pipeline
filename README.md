# ai-pipeline

My personal AI engineering team for GitHub Copilot. One agent writes the code; the others plan and review. I approve every step. Works in any repo, and nothing AI-related is ever committed to the projects I work on.

## The team

| Agent | Writes? | Job | Status |
| --- | --- | --- | --- |
| `pipe-planner` | Notes only | Spec + design: goal, acceptance criteria, edge cases, approach | coming |
| `pipe-implementer` | **Code + tests** (the only writer) | Smallest change that meets the approved plan | coming |
| `pipe-review` | Notes only | Review lead: runs the 4 reviewers in parallel and merges one scorecard | coming |
| `pipe-review-architecture` | No | Layers, dependency direction, fit with existing design | coming |
| `pipe-review-practices` | No | Team conventions, patterns, error handling | coming |
| `pipe-review-readability` | No | Names, function size, duplication, clarity | coming |
| `pipe-review-tests` | No | Every criterion and edge case tested, tests are meaningful | coming |

## How a task flows

1. **Planner** writes the plan. -> **I approve.**
2. **Implementer** writes code and tests until all automatic checks pass.
3. **Review lead** runs the 4 reviewers (fresh context, read-only) and returns one PASS/FAIL scorecard. -> **I pick what gets fixed.**
4. Implementer fixes only what I approved; a fresh review re-checks those items.
5. **I commit.**

Agent notes go in `.ai-pipeline/<branch>/` inside each repo. Git ignores that folder globally, so it is never committed.

## Three layers of quality

1. **Automatic checks** (pass/fail): tests, coverage, analyzers, architecture tests. Set up per repo.
2. **Reviewers** (judgment): one per quality, each with a checklist inside its agent file.
3. **Me**: final call on every finding.

## Set up on a new machine

**macOS**
```bash
git clone https://github.com/rzamorar/ai-pipeline.git ~/dev/ai-pipeline
mkdir -p ~/.copilot/agents && cp ~/dev/ai-pipeline/agents/*.agent.md ~/.copilot/agents/
[ -z "$(git config --global core.excludesFile)" ] && git config --global core.excludesFile ~/.gitignore_global
echo ".ai-pipeline/" >> "$(git config --global core.excludesFile | sed "s|^~|$HOME|")"
```

**Windows (PowerShell)**
```powershell
git clone https://github.com/rzamorar/ai-pipeline.git C:\Data\dev\ai-pipeline
New-Item -ItemType Directory -Force $HOME\.copilot\agents | Out-Null
Copy-Item C:\Data\dev\ai-pipeline\agents\*.agent.md $HOME\.copilot\agents\
if (-not (git config --global core.excludesFile)) { git config --global core.excludesFile "$HOME\.gitignore_global" }
Add-Content (git config --global core.excludesFile) ".ai-pipeline/"
```

Then restart VS Code. The `pipe-*` agents appear in the Copilot Chat agents dropdown.

## Update

Edit agents here, note the change in `CHANGELOG.md`, commit, push. On other machines: `git pull`, then run the copy line again.
