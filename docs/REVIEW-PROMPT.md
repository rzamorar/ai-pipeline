# External review prompt

Paste into another AI agent with access to this repo (or a zip of `agents/`, `skills/`, README, USAGE). Used for Revision 2.

```
You are a senior staff engineer and prompt-engineering reviewer. Review my personal multi-agent engineering framework, "ai-pipeline", and tell me what's missing, what's broken and what's bloated. Be blunt and concrete. No praise, no generic advice.

## What it is
A portable set of agent/skill markdown files I install per machine (GitHub Copilot in VS Code primarily, also Codex and Claude Code). Used on enterprise .NET integration work (Service Bus, external ERP calls). Never committed to work repos; working notes go to `.ai-pipeline/<branch>/` (globally git-ignored).

Flow: pipe-planner (writes plan.md, I approve) → pipe-implementer (only writer; TDD per task, local commits, quality gates once) → pipe-review (lead: spec check first, then lens reviewers in parallel: architecture, practices, readability, tests, security/performance; merges review-summary.md; I pick fixes) → back to implementer for fixes → I push.

## Files to read (all of them)
- agents/*.agent.md
- skills/ub-mode/SKILL.md, skills/ub-mode/checks.md, skills/stack-dotnet/SKILL.md (+ scripts/)
- README.md, USAGE.md, install.py, update.ps1, CHANGELOG.md, docs/DESIGN-HISTORY.md

## Design rules you must respect
- One writer only; reviewers are read-only with fresh context; no overlapping responsibilities.
- I approve every plan and every fix list. Agents never push.
- Token cost matters: follow-ups must be cheap, skills load only when needed, reviewers report FAIL-only.
- Instructions must stay readable by me: plain sentences, not compressed shorthand.
- Don't propose more agents or orchestration unless you show a concrete failure the current design can't handle.

## Review in this order
1. Coverage per engineering step (requirements, design, planning, implementation/TDD, review per lens, QA/integration testing, production readiness, release/rollback): what a senior team would check that this framework doesn't. Think logging/observability, error handling and retries, idempotency, config/secrets, performance, backward compatibility, migrations, contract tests, deployment, rollback, monitoring, docs.
2. Loopholes: ways an agent could satisfy the letter of the instructions while doing the wrong thing; contradictions; undefined terms; missing stop conditions; gaps no agent owns; ways to skip approval; weak proof; gameable tests; stale files reused wrongly.
3. Token waste: instructions that cause re-reading, re-running, long outputs or duplicated content. Estimate impact.
4. Verbiage: vague, redundant or non-actionable sentences, each with a shorter concrete replacement.

## Output format
- A table per section: # | file:line | problem | why it matters | concrete fix (exact replacement text where possible) | severity (Critical/Important/Nit).
- Then a ranked "Top 10 changes".
- Then word count per file: current vs after your edits.
- Cite file:line for every finding. Skip anything you can't point to. If something is fine, don't mention it.
```
