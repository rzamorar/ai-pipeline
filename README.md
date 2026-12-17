# ai-pipeline

Personal engineering roles installed outside work repos. The planner writes plans, the implementer alone edits project files and commits locally, and the lead coordinates six independent read-only reviewers. You approve each plan and fix list and push manually. See [USAGE.md](USAGE.md). Why it's built this way: [docs/DESIGN-HISTORY.md](docs/DESIGN-HISTORY.md).

## Install

Requires Git and Python 3.10+. Use a trusted checkout. From its root run one of these.

```powershell
./update.ps1 -NoPull
./update.ps1 -Verify
./update.ps1 -Check
```

Without PowerShell use `python3 -B install.py` and `python3 -B install.py --verify`. The Python installer does not pull. PowerShell pulls fast-forward only unless given -NoPull or -Verify. -Check also checks quality tools. Confirm environment-specific Python resolution on Windows.

Copilot receives agents and skills under ~/.copilot. Codex detection adds three skills and stack/principle skills under ~/.agents/skills and six read-only TOML reviewers under ~/.codex/agents. Add -Claude or --claude on every relevant install and verification for experimental Claude skills and restricted reviewers under ~/.claude. Installation checks bytes, not client behavior. Restart clients. Confirm each role appears, reviewers get fresh read-only contexts and delegation works before relying on review. If a host cannot isolate reviewers, mark review BLOCKED.

First install replaces matching destination names. Back up personal overrides first. Later updates reject local changes and remove only obsolete files owned by the install manifest for selected clients. Inspect unmanaged legacy files, especially old stack-dotnet/scripts/nuget.config feed overrides. The global Git excludes file receives .ai-pipeline/ if missing. Verify effective ignore in each work repo. Leave project-specific skills untouched. Resolve conflicts locally.

## Portable review

Planning discovers rules, conventions and native checks from the affected component. Keep decisions and evidence in the existing plan. Refresh them when governing inputs change. [Portable checks](skills/ub-mode/checks.md) map behavioral risks to a single owner. Add one row per new risk with its trigger, question, evidence and primary source. Reviewers get assigned rows only. Local binding rules and platform guarantees take priority. Resolve conflicts before implementation.

A private rename needs spec and readability plus characterization when applicable. A retried external write followed by publishing an event needs duplicate and partial-failure analysis even for a one-line fix. Unknown stacks use their own documented commands. Enable bundled Clean Architecture checks only when the exact policy matches.

## Optional Codebase Memory MCP

Use an existing client connection. The installer recognizes server IDs `codebase-memory` and `codebase-memory-mcp`. For a custom ID use `./update.ps1 -McpServer work_graph` or `python3 -B install.py --mcp-server work_graph`. Use the same option with verification and updates, or set AI_PIPELINE_MCP_SERVER in your environment. Server credentials and indexing stay with the host.

Copilot gets explicit tool names per role. Claude architecture gets named graph tools. Codex and top-level skills rely on host MCP permissions. Keep the server read-only for reviewer access. Other lenses receive scoped evidence from the lead.

The planner can resolve the project and explore structure. The implementer retrieves targeted snippets. The lead can map the exact Git range to affected symbols and supply verified scope to architecture. If the server cannot establish freshness, use native search. A graph result alone cannot close a check. Routine follow-ups skip discovery. No automatic indexing.

## Configuration

Role permissions for top-level instructions depend on the host. Prompt rules alone cannot enforce approvals. Use the client's tool restrictions. Choose available model IDs locally. Prefer stronger reasoning for planning, architecture, practices and security, a coding model for implementation, lighter models for mechanical checks and coordination. Verify actual selections in the client. No model is pinned.

## Verification

Run `python3 -B -m unittest discover -s tests -v` from this checkout. Fixture tests simulate external tools. For a real run use [the stack guide](skills/stack-dotnet/SKILL.md). Verify approved NuGet sources can resolve analyzer and architecture packages. Reports can contain source fragments and diagnostic data. Keep the local temp directory private and remove expired runs according to client policy.

Edit role sources here, update CHANGELOG.md and verify before distributing. No pipeline files belong in client commits.
