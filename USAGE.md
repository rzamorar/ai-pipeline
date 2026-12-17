# Using ai-pipeline

Start from a clean feature branch. Check `git check-ignore -v .ai-pipeline/probe` succeeds and `git ls-files -- .ai-pipeline` is empty. Keep notes in the branch folder named by the planner. Legacy folders without run identity and digests require a fresh approved plan. Never copy old approval text.

1. **pipe-planner** — Describe the outcome, target branch and constraints. Resolve blockers. Read plan.md then say `approved` for that revision. Any edit resets approval. The implementer captures a baseline only for selected differential checks.
2. **pipe-implementer** — Say `implement`. Check impl-notes.md for task states, commits, proof and remaining verification. Continue incomplete batches after review.
3. **pipe-review** — Say `review` for affected checks or `full review` for the entire branch and all lenses. Read review-summary.md. Reply `fix R1, R3` or `none`. Declining fixes does not clear blockers.
4. Return to the implementer for `fix`, then review again. Replan for redesign or changed scope. Start fresh chats only after saving the handoff. Questions need no rerun.
5. Push manually only after final tasks, reviews, gates, integration proof and release prerequisites pass for the same HEAD. Check rollback and reconciliation instructions. After deployment run the planned smoke checks and monitor business outcomes.

Copilot uses the agent picker. Codex uses $pipe-planner, $pipe-implementer and $pipe-review. On other clients confirm delegation and read-only permissions first. If evidence is missing, request the specific blocked check. A baseline, a clean diff or an empty findings list alone cannot establish readiness.
