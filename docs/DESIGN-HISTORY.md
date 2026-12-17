# ai-pipeline: design history

Everything decided while building this framework: what I wanted, the evidence, every decision with its reason, what was rejected, problems hit, and what is still open. Read this before changing the framework. Add to it when a decision changes. `CHANGELOG.md` says *what* changed; this file says *why*.

Last updated: 2026-12-17.

---

## 1. Goal

A personal, portable team of AI agents that works like a small senior engineering team:

- **Small, single-responsibility agents**: plan, write, review (architecture, practices, readability, tests, security), QA, production-ready.
- **I approve every step** and see what was done and why.
- **No overlap** between agents, so failures are easy to trace.
- **Works in any repo**, installed locally per user. **Never committed** to work repos.
- Portable across machines (work Windows PC, personal Mac) by cloning one private repo: `rzamorar/ai-pipeline`.
- Works in **GitHub Copilot (VS Code)** first, plus **Codex** (when Copilot quota runs out) and **Claude Code**.
- Gets better over time as I learn. Changes go in `CHANGELOG.md` and here.

### Hard constraints

- Only general material goes in this repo. Project- or company-specific skills, queries, connection strings or config stay out.
- The .NET quality toolkit is general and belongs here.
- Agent notes live in `.ai-pipeline/<branch>/` in each work repo, git-ignored globally (`core.excludesFile`), never committed.
- Agents never push. I push.
- Never disable TLS verification (for example npm `strict-ssl false`) to get around corporate TLS interception. Install the corporate root certificate or use release zips instead.

---

## 2. Evidence the design rests on

I asked for evidence, not opinion. These sources drove the shape:

| Source | Finding | What it changed |
|---|---|---|
| Cognition, "Don't build multi-agents" | Parallel writers lose shared context and conflict. Writes should stay single-threaded. | **One writer only** (the implementer). Everyone else is read-only. |
| Stanford CooperBench | Two cooperating coding agents scored about 25%, roughly 50% below a single agent. | No agent-to-agent collaboration on code. |
| Berkeley MAST taxonomy | 14 failure modes in multi-agent systems, mostly spec and coordination failures. | Explicit plan with ACs, explicit handoff files, explicit stop rules. |
| Google multi-agent scaling study | About +81% on parallelizable tasks, about −70% on sequential ones. | Parallelize only review lenses. Plan → implement stays sequential. |
| Anthropic multi-agent research system | About 15× the tokens of a single chat. | Token discipline: scale review by size, FAIL-only reports, summaries. |
| METR developer study | Developers felt faster with AI but were measurably slower. | A human approval gate at every stage. |
| Simon Willison | Review is the bottleneck; you must understand what you ship. | Review output is short, ranked and decision-oriented. |
| Jesse Vincent, Superpowers | Planner/implementer split; two-stage review (spec, then quality); tasks with failing/passing proof and stop point; ceremony scales, approval never does. | Adopted directly. |
| Anthropic feature-dev | 2–3 approaches with trade-offs; confidence-scored findings. | Planner design options; findings carry confidence. |
| Addy Osmani, agent-skills | Five review axes (correctness, readability, architecture, security, performance); about 100-line changes; Critical/Nit/Optional/FYI labels; bar is "improves overall code health". | Five quality lenses, batch limit, severity labels, review bar. |
| Uncle Bob, ub-mode (github.com/unclebob/ub-mode) | Make it work → make it right → practice; TDD; CRAP; Attack the Premise; Keep a Log. | Base principle skill for every agent. |

---

## 3. Architecture

### Roles

```
You
 ├─ pipe-planner      plan.md / scan.md          (never writes code)
 ├─ pipe-implementer  code, tests, local commits (the only writer)
 └─ pipe-review       review-summary.md          (coordinates, never reviews itself)
      ├─ pipe-review-spec          does it do what the plan says, no less, no more
      ├─ pipe-review-architecture
      ├─ pipe-review-practices
      ├─ pipe-review-readability
      ├─ pipe-review-tests
      └─ pipe-review-security      (security and performance)
```

Reviewers are hidden (`user-invocable: false`), read-only, and run in fresh contexts.

### Flow

1. **pipe-planner**: describe the task → it asks questions → writes `plan.md` → I say `approved`.
2. **pipe-implementer**: `implement` → TDD per task, local commit per task, stops at 4 tasks or about 100 lines → runs quality gates once.
3. **pipe-review**: `review` → spec first, then the lenses that apply → `review-summary.md` → I reply `fix R1, R3` or `none`.
4. Fixes go back to the implementer, then review again. Redesigns go back to the planner.
5. I push.

### Shared knowledge (skills)

- `skills/ub-mode`: engineering principles; from Revision 2 also `checks.md` (portable risk checks).
- `skills/stack-dotnet`: .NET detection, commands, quality gates and the quality toolkit. Default stack. Other stacks get their own `stack-<name>` skill.

### Install locations

| Client | Agents | Skills |
|---|---|---|
| Copilot | `~/.copilot/agents/*.agent.md` | `~/.copilot/skills` |
| Codex | Planner/implementer/review as skills (`$pipe-planner`…); six reviewers as `~/.codex/agents/pipe-review-*.toml`, `sandbox_mode = "read-only"` | `~/.agents/skills` |
| Claude Code (experimental, `-Claude`) | Skills and restricted reviewers | `~/.claude/skills` |

Copilot notes: `handoffs` buttons work in VS Code Local mode only; subagents can't nest by default; `agents:` allowlists which subagents the lead may call. Codex has no agent dropdown and no handoff buttons; you pick skills with `$` or `/skills`.

---

## 4. Decisions, with reasons

| # | Decision | Why | Rejected alternative |
|---|---|---|---|
| D1 | Three visible agents plus six hidden reviewers. | Small responsibilities, easy to trace; fresh-context reviewers aren't biased by the writer. | One big agent (no separation); many cooperating writers (evidence above). |
| D2 | Only the implementer writes code. | Single-threaded writes. | Reviewers fixing their own findings. |
| D3 | Install outside work repos; notes in a globally ignored `.ai-pipeline/`. | Never commit my AI setup at work. | Per-repo `.github/agents` (would be committed). |
| D4 | One repo, simple layout: `agents/`, `skills/`, one update script. | My earlier version (`install.ps1`, `uninstall.ps1`, `doctor.ps1`, `lib/`, `roles/`, `tools.json`) was "too much, useless and very complicated". | That structure. Still exists on an old Windows machine at `C:\Data\dev\ai-pipeline`; not used. |
| D5 | Prefix `pipe-` on every agent. | Avoids name clashes with other agents and makes stale ones easy to find. | Plain names. |
| D6 | ub-mode adapted, not copied. | Original lets the agent redesign on the spot and commit freely. Changed: redesign is proposed, planned, approved; Attack the Premise reports to me; log in `.ai-pipeline/<branch>/log.md`; commits local only; Worktree Cleanup removed; .NET tooling moved to a stack skill. | Using the original as-is. |
| D7 | Planner decides "fits existing design" vs "redesign", with evidence. | The planner needs best-practice context to know when to redesign; ub-mode is the standard it plans against. | Letting the implementer discover it mid-task. |
| D8 | Plan has `Status: Draft/Approved`; implementer starts only on Approved. | A new chat works without copying output between agents. | Copy-paste handoffs. |
| D9 | Light / Full sizing. Approval is never skipped. Revision 2 dropped the sizes. The planner now has a short form for small changes. | Ceremony scales, approval doesn't (Superpowers). | Same process for every change. |
| D10 | Two-stage review: spec first; stop on Critical/Important. | Quality review of the wrong thing is wasted. | All lenses at once. |
| D11 | Review lenses scale with size (Light: tests + readability, + security when relevant; Full: all five). Revision 2 changed this to routing by changed behavior. | Tokens. | Always all five. |
| D12 | Findings: FAIL-only, severity + confidence + file:line, "All other items passed (N of M)". Drop low-confidence. Now: drop a finding with no concrete consequence, instead of a confidence score. | Short, decision-ready reports. | Full checklists with passes. |
| D13 | Batch limit: 4 tasks or about 100 lines. | Small enough to review honestly (Addy). | Whole plan in one run. |
| D14 | Quality report runs only where it earns its time: planner for scans/Full; implementer once before review; lead reuses a current report. Per repo/branch folder with `commit.txt`; stale reports are re-run, never quoted. Reports now carry `manifest.json` instead of `commit.txt`. | First real scan showed the planner running the full report every time. | Running everywhere. |
| D15 | Evidence is file:line; Light plans that only mitigate say "Mitigates, does not fix". | First scan cited class names only and hid that a quick win didn't solve the root problem. | — |
| D16 | Stack detection with dotnet as default; stack-neutral ub-mode. Revision 2 no longer assumes dotnet. | Framework should work in non-.NET repos later. | .NET hardwired into ub-mode. |
| D17 | Model guidance per role, not pinned: strong for planner, architecture, practices, security; coding model for the implementer; lighter for mechanical lenses; reviewers on a different model than the implementer. | Copilot lets me switch models; cost vs judgment. | One model for everything. |
| D18 | Codex support generated from the same agent files. | One source of truth; switch mid-task when Copilot quota runs out. | Maintaining a second copy. |
| D19 | Token optimization (2026-12-14): follow-up mode; skills load only when needed; reviewers don't load ub-mode; incremental review from the last reviewed commit; per-task tests limited to affected projects (full suite once in the quality gates); closing summary only after real work; log is one line per step and never read back. | Agents redid the whole procedure for small questions. | — |
| D20 | Revision 2 (2026-12-15/16, from an external AI review): see section 6. | Close loopholes in approval, evidence and readiness. | — |
| D21 | Split readiness into READY TO PUSH and After push checks. | Deployed-environment proof was required before the push that makes it possible. | One READY status. |
| D22 | Folder name, digest and approval checks moved to `notes.py`. | Agents computed them by hand from prose, three times. | Dropping the digest. |
| D23 | Review always runs. Plan and notes problems are warnings. Only editing needs an approved plan. | A real review refused twice over a local settings file and missing metadata. Reading code is safe without approval. | Strict checks before every step. |

---

## 5. .NET quality toolkit (`skills/stack-dotnet/scripts`)

Based on my own dotnet-quality toolkit, generalized:

- **Analyzers**: SonarAnalyzer, Roslynator, Meziantou, wired into the build through `UbQuality.targets` and `ub-quality.globalconfig` (self-contained; nothing needed above the repo).
- **CRAP**: `crap.py`, CRAP = complexity² × (1 − coverage)³ + complexity, from coverlet coverage. Target < 10 on touched methods.
- **Duplication**: jscpd.
- **Mutation**: Stryker.NET, only when the plan asks for it.
- **Architecture**: `archcheck.cs` (NetArchTest, `dotnet run` file-based, needs .NET SDK 10). Domain/Application must not depend on outer layers or infrastructure.
- **Output**: `.ai-pipeline/quality/<key>` in the work repo, or the system temp folder if `.ai-pipeline/` is not ignored. `manifest.json` ties each report to its commit. Agents read `summary.md` first.
- Revision 1: everything ran from `ub-quality.ps1` (PowerShell 5.1 and 7, ASCII only, `-Check` mode).
- Revision 2: the logic moved to `quality.py` (Python 3.10+): gate results in a manifest instead of console scraping, baseline comparisons, merged coverage. `ub-quality.ps1` is a thin wrapper. Clean Architecture check is opt-in with `-CleanArchitecture`. `nuget.config` feed override removed.

Prerequisites: .NET SDK 10, Python 3.10+, jscpd, dotnet-stryker, `coverlet.collector` in each test project.

---

## 6. Revision 2 (2026-12-15/16)

I asked another AI agent to review the framework for missing steps, loopholes, token waste and verbose wording (prompt in `docs/REVIEW-PROMPT.md`). Its changes were committed as `1669c9c`, plus `d54d013` (optional Codebase Memory MCP), both on `main`:

- **Approval bound to identity**: run ID, plan revision, SHA256 plan digest and commit. Any plan edit resets approval. Fix lists are bound to a review ID and HEAD and consumed once.
- **Notes folder** is `<branch>-<12 hex of SHA256(branch)>`, checked as ignored and untracked before any write.
- **Planning discovers local rules and native commands** from the affected component instead of assuming .NET.
- **Portable checks** (`skills/ub-mode/checks.md`): risk rows such as ONCE (duplicate effects), RESUME (partial failure), RETRY, OPS (detection and recovery: correlation, audit, alert, rollback), API compatibility, REFACTOR characterization, TRUST, LOAD. Each row has one owner lens and a primary source. The planner attaches rows to ACs; reviewers get only their assigned rows.
- **Review routed by changed behavior** instead of Light/Full. Review status is BLOCKED, INTERIM or READY. Missing evidence blocks; an empty findings list alone can't prove readiness.
- **Python installer** `install.py` with a manifest, `--verify`, and optional Claude output. `update.ps1` wraps it.
- **Optional Codebase Memory MCP** (`d54d013`): each role gets only the graph tools it needs (planner: index_status, list_projects, get_architecture, search_graph; implementer: search_code, get_code_snippet, trace_path; lead: detect_changes; architecture: query_graph, trace_path). Index must match root, branch and HEAD; hits are verified in source; native search is the fallback; never reindex. Custom server ID via `-McpServer` / `AI_PIPELINE_MCP_SERVER`.
- **Tests**: `tests/test_pipeline.py` (`python3 -B -m unittest discover -s tests -v`).
- Prompts were rewritten in a very compressed style. Agent and skill text went from about 6,300 words to about 2,400.

### Concerns to check in real use

- The compressed wording is harder for me to read and edit than Revision 1. Check that the agents still follow it.
- Approval and evidence ceremony (digests, run IDs, manifests) may cost tokens and friction on small changes. Measure it on a Light task.
- Revision 2 is on `main` but not yet confirmed on a real work task, or in Codex.
- Codebase Memory was "not amazing" in my earlier trial (section 8); now it's optional inside the roles. Check whether it actually saves tokens versus native search.

---

## 7. Problems hit and how they were solved

| Problem | Cause | Fix |
|---|---|---|
| npm "self signed certificate in chain" on the work PC | Corporate TLS interception | Identify the corporate root cert; use the release zip. Never disable `strict-ssl`. |
| codebase-memory-mcp "module not found" | Broken npm shim left in `AppData\Roaming\npm` by the failed npm install | `npm uninstall -g`, use the exe path. Dropped the tool later. |
| Couldn't push from the AI session | Token/permissions | I push from the Mac over SSH (ed25519 key). |
| Planner refused to run the quality report | Rule "never build" conflicted; shared report folder overwritten | Explicit permission (only builds git-ignored `bin/obj`), per-branch report folders, `commit.txt`. |
| Planner ran the full quality report every time | No rule on when to measure | D14. |
| Pipeline sequence was confusing | Too many options in USAGE | Quick steps: 3 agents, exact words to type; plan Status line. |
| Copilot quota reached mid-task | — | Codex support (D18). |
| Huge token use on small requests | Fixed procedure with no follow-up path | D19. |
| Uploaded toolkit zip contained a Service Bus connection string file | — | Not opened, not committed. Rotate it if it was live. |

---

## 8. Tools evaluated

- **codebase-memory-mcp** (v0.12.1, installed on the work PC with a `graph-first` agent and a `code-navigation` instruction): works, but not impressive in practice as a standalone agent. Since `d54d013` it's an optional, role-scoped lookup inside the framework (section 6).
- **Graphify**: compared with codebase-memory-mcp; not adopted.
- Also looked at: Omniroute, claude-mem, headroom, task observer, Emil Kowalski design skills, taste skill, Figma and Playwright MCP, Perplexity, Firecrawl, Andrej Karpathy coding rules. None adopted into the framework. Tip kept: turn off MCP servers you aren't using, since each adds tool descriptions to every request.

---

## 9. Open ideas (discussed, not built)

| Idea | Status / reasoning |
|---|---|
| **Logging and observability in review** | In Revision 1 no lens checked that code logs enough to troubleshoot (only security checked that nothing sensitive is logged). Proposed for practices: failure paths logged with IDs and exception; correlation ID across Service Bus → handler → external call; business events logged; correct levels; structured templates (`ILogger`, CA2254, `LoggerMessage`, scopes). Revision 2's OPS row covers part of it (correlation, audit, alert). Check whether that's enough. |
| **Final walkthrough / "change tour"** | Wanted: walk me through each changed file and function, why it exists, "what breaks without it?", accept/decline. Analysis: a separate interactive agent overlaps spec/tests/readability reviewers, and an LLM's "what breaks" is opinion where mutation testing gives evidence; per-function prompts cause rubber-stamping and cost tokens. Better: the review lead writes a one-pass change tour (per file: what, why/AC, commit; flags only for no AC, no test, surviving mutant). I decline by ID; questions are follow-ups. **Not decided.** |
| **pipe-lead orchestrator** | Options discussed; I chose to keep running the three agents one by one. |
| **Audit mode** for reviewers on existing code (not a diff) | Offered, not requested. |
| **Archive old plans** | Not needed while I work one task per branch. |

---

## 10. Field test log

- **First real scan** (an inbound integration flow at work): strong findings — non-atomic duplicate prevention, split replay duplicating child records, completion lost after the downstream system accepts, unverified large-file limits, missing line ordinals. Produced two Light plans. This test drove D14, D15 and the Scans section.
- Suggested next: run a Light plan end to end (plan → implement → review → push), then a Full plan for the idempotency redesign.

---

## 11. How to keep improving

1. Use it on a real task. Note friction in a scratch file.
2. One change at a time: edit files here → `CHANGELOG.md` entry → a row in section 4 if it's a decision → `python3 -B -m unittest discover -s tests -v` → commit, push.
3. On each machine: `git pull`, then `./update.ps1 -NoPull` (or `python3 -B install.py`), restart VS Code.
4. Every few weeks, re-run the external review prompt in `docs/REVIEW-PROMPT.md`.
