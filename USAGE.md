# Using ai-pipeline

Start on a clean feature branch.

| Step | Agent | You say | You read |
|---|---|---|---|
| 1 | pipe-planner | The outcome, target branch and constraints. Then `approved`. | `plan.md`, assumptions first |
| 2 | pipe-implementer | `implement` | Its closing status |
| 3 | pipe-review | `review`, or `full review` for the whole branch | `review-summary.md` |
| 4 | pipe-review | `fix R1, R3`, `accept R2: reason` or `none` | |
| 5 | pipe-implementer | `fix`, then go back to step 3 | |
| 6 | You | Push when the status is READY TO PUSH | |
| 7 | You | Run the After push checks from the plan before release | |

- Any edit to the plan needs a new `approved`. Finished work the edit does not touch stays valid.
- Found something yourself, or got a pull request comment? Tell pipe-review. It gets an ID like any other finding.
- If a redesign is needed, go back to pipe-planner.
- Start a new chat for each step. The notes folder carries the state.
- Copilot uses the agent picker. Codex uses `$pipe-planner`, `$pipe-implementer` and `$pipe-review`.
