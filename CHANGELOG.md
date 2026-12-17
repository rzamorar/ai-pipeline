# Changelog

What changed and why, so the setup gets better as I learn.

## Unreleased

- Prompts rewritten in plain sentences. Codebase-memory rules moved to one file that loads only when the tools exist.
- `notes.py` replaces the folder-name and digest recipes that three agents repeated.
- Review status is now BLOCKED, MORE WORK or READY TO PUSH. Checks that need a deployed environment go under After push. Added `accept R2: reason`.
- New checks: ORDER, LOG, CONFIG, RELEASE, PERF.
- Quality runner: works with jscpd on Windows, repos that treat warnings as errors, skipped tests, unmeasured files and integration test projects. Fails on new security warnings only. Lists new warnings instead of old ones. Recreate baselines.
- Renamed files count only their edited lines. The installer names clients it did not check.
- Uncommitted files unrelated to the branch no longer block a review.
- A review always runs. Missing or old plan metadata is a warning. Old notes folders and plans without a digest still work.

## 2026-12-17

- Added `docs/DESIGN-HISTORY.md` (goal, evidence, decisions and reasons, rejected options, problems, open ideas, field tests) and `docs/REVIEW-PROMPT.md` (external review prompt). README links to it.

## 2026-12-16 — Revision 2

- Add optional Codebase Memory lookup for planning, implementation, impact analysis and architecture. Scope access by role and fall back to source search on uncertain index state.

- Discover local rules and native commands during planning. Assign portable checks by risk and refresh only affected evidence.
- Route lenses by changed behavior. Keep standards in ub-mode/checks.md and platform commands in stack skills.
- Make the .NET layer checker explicit with -CleanArchitecture on both baseline and final runs. Recreate older baselines.

## 2026-12-15 — Revision 2, first part

- Bind approval and review to run, plan revision, digest and commit. Separate questions from edits, track batches and recheck unfinished stages.
- Scope evidence by lens, add integration failure and recovery checks, distinguish blocked evidence from success.
- Replace console scraping with Python gate results, baseline comparisons, merged coverage, concrete assembly paths and completed manifests. Requires Python 3.10+. Existing reports and note folders cannot authorize new work.
- Validate prompt headers, add installation verification, optional experimental Claude output and local regression tests. Keep prior entries below as history.

## 2026-12-14
- Token optimization (agents were re-running everything for small requests):
  - Follow-up mode for planner, implementer and review lead: a question or small change once their file exists is handled directly, no re-scan; `full` / `full review` forces a full run.
  - Skills load only when needed: ub-mode when starting new work, the stack skill when running its commands.
  - Reviewers no longer load ub-mode; their checklists are complete.
  - Incremental review: `review-summary.md` records **Last reviewed**; the next round diffs only new commits, skips spec unless the plan changed, and re-runs only lenses with approved findings.
  - Implementer runs only the affected test project per task; the full suite runs once in the quality gates.
  - Closing What I did / Why / Open questions only after real work. Log is one line per step and never read back (ub-mode no longer says "report the log").

## 2026-12-10
- Codex support in `update.ps1`: when Codex is on the machine, planner, implementer and review lead install as Codex skills (`$pipe-planner`...), the six reviewers as read-only Codex custom agents in `~/.codex/agents`, and ub-mode / stack-dotnet in `~/.agents/skills`. All generated from `agents/`, so there is still one source of truth. Lets me switch from Copilot to Codex mid-task (e.g. when Copilot's quota runs out).

## 2026-12-03
- USAGE Quick steps rewritten as 3 agents with the exact words to type; explains the reviewers live inside pipe-review.
- Plan has a Status line: the planner sets Approved when I say `approved`; the implementer starts only on an Approved plan (works in a new chat, no copying).
- USAGE: added Quick steps at the top.
- Token savings: review depth scales with size (Light = spec + tests + readability, security when relevant; Full = all five); reviewers report only FAIL items; `ub-quality.ps1` writes a compact `summary.md` that agents read first; model guidance per role (strong for planner and judgment lenses, lighter for mechanical reviewers); USAGE tips (new chat per stage, disable unused MCP).
- Added `update.ps1`: pulls, installs only changed agents and skills, ensures the global ignore, lists stale pipe- agents; `-Check` for quality tools, `-NoPull` to skip the pull.
- Quality report runs only where it earns its time: planner for scans and Full plans only, implementer once before review, review lead reuses the implementer's report when it matches the commit. A current report is always reused, never re-run.
- From the first real scan:
  - Quality report folder is now per repo and branch, and records the commit it was made from; stale reports must be re-run, not quoted.
  - Planner and review lead are explicitly allowed to run the quality report (it only builds bin/obj, git-ignored); fixes a contradiction that stopped the planner from measuring.
  - Planner evidence must be file:line; Light plans that only mitigate say "Mitigates, does not fix"; added a Scans section that writes scan.md.
- README setup is now numbered steps per OS, adds the quality-tool check and an ignore check, and never adds the ignore line twice.
- Added `USAGE.md`: one-page guide to using the framework.
- Added stack skills. `skills/stack-dotnet` holds the .NET commands, quality gates and the dotnet-quality toolkit (moved from ub-mode's .NET Tooling section). Toolkit changes: runs on macOS (temp folder, python3, path separators), wires the analyzers into the build itself so nothing is needed above the repos, new `-Check` mode for prerequisites, skips CRAP/duplication with a message when Python or jscpd is missing.
- ub-mode is now stack-neutral; the planner detects the stack (default dotnet) and records it in the plan; implementer and review lead use that stack's gates.
- Blended in Superpowers, Anthropic feature-dev and Addy Osmani's agent-skills:
  - Review in two stages: spec compliance first, quality only if it passes (Superpowers).
  - Added a security and performance reviewer: five quality lenses (Addy's five axes).
  - Planner proposes 2-3 approaches with trade-offs for non-trivial work (feature-dev, Superpowers).
  - Every task states files, failing proof, passing proof and stop point (Superpowers).
  - Findings carry severity (Critical / Important / Nit / FYI) and confidence; low confidence dropped; ordered by leverage (Addy, feature-dev).
  - Process scales Light / Full, approval never skipped (Superpowers, feature-dev).
  - Implementer batches stop at 4 tasks or ~100 lines (Addy).
  - Planner bug path: reproduce, root cause, then plan (ub-mode, Superpowers, Addy).
  - Reviewers can run on a different model than the implementer (Addy).
- Added the review team: `pipe-review` (lead) and six hidden reviewers.
- Added `skills/ub-mode` as shared knowledge for every agent. Changes from the original: redesigns are proposed and approved, not done on the spot; Attack the Premise ends by reporting to the human; the log goes in `.ai-pipeline/<branch>/log.md`; commits stay local and the human pushes; Worktree Cleanup removed (manual task); toolkit path no longer hardcoded.
- Added `agents/pipe-implementer.agent.md`: the only writer. TDD per task, small local commit per verified task (why / proof in the message), max 4 tasks per run, runs the quality checks before review, fix mode for approved review items, stops and writes premise.md instead of redesigning or trying a third fix.
- Added `agents/pipe-planner.agent.md`: follows ub-mode, runs the quality report before planning, decides "fits existing design" vs "redesign" with evidence, adds a Data shape section, and handles re-planning when the implementer or a reviewer raises a redesign.
- Started the repo: README with the team design, empty `agents/` folder.
