# ai-pipeline

Personal engineering roles installed outside work repos. The planner writes plans. The implementer is the only one that edits project files, and commits locally. The review lead runs six read-only reviewers. You approve each plan and fix list, and you push. See [USAGE.md](USAGE.md). Why it's built this way: [docs/DESIGN-HISTORY.md](docs/DESIGN-HISTORY.md).

## Install

Needs Git and Python 3.10+. Run from this folder:

```powershell
./update.ps1           # pull, then install
./update.ps1 -NoPull   # install only
./update.ps1 -Verify   # compare installed files, change nothing
./update.ps1 -Check    # pull, install, then check the .NET tools
```

Without PowerShell: `python3 -B install.py` and `python3 -B install.py --verify`. Add `-Claude` (or `--claude`) every time if you use Claude Code.

| Client | Agents | Skills |
|---|---|---|
| Copilot | `~/.copilot/agents` | `~/.copilot/skills` |
| Codex, if installed | reviewers in `~/.codex/agents` | `~/.agents/skills` |
| Claude Code, experimental | reviewers in `~/.claude/agents` | `~/.claude/skills` |

- The first install overwrites files with the same names. Later installs stop if you edited an installed file. Edit here instead.
- The installer adds `.ai-pipeline/` to your global Git ignore file.
- Restart the client, then confirm that the three agents appear and that pipe-review can start its reviewers.

## Block pushes

A prompt cannot stop an agent from pushing. In VS Code user settings, make `git push` always ask:

```json
"chat.tools.terminal.autoApprove": { "git push": false }
```

## Risk checks

[checks.md](skills/ub-mode/checks.md) maps each risk to one reviewer. To add one, add a row with a trigger, owner, question and evidence.

## Optional Codebase Memory MCP

The installer recognizes the server IDs `codebase-memory` and `codebase-memory-mcp`. For another ID, pass `-McpServer <id>` (or `--mcp-server <id>`) on every install and verify, or set `AI_PIPELINE_MCP_SERVER`. Keep the server read-only. The agents' rules for it are in [codebase-memory.md](skills/ub-mode/codebase-memory.md).

## Models

No model is pinned. Use a strong model for planning, architecture, practices and security, a coding model for implementation, and a lighter one for the rest. Review with a different model from the one that wrote the code.

## Changing the framework

Edit here, add a `CHANGELOG.md` entry and run `python3 -B -m unittest discover -s tests -v`. The tests fake the .NET tools, so also run the [.NET toolkit](skills/stack-dotnet/SKILL.md) once on a real repo. Its reports contain source fragments. Delete `.ai-pipeline/quality` when a branch is done.
