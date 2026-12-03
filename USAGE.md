# How to use ai-pipeline

## Once per machine
Follow **Set up on a new machine** in the README (clone, copy agents and skills, global ignore for `.ai-pipeline/`). Restart VS Code.

## Every task

1. **Branch.** In the repo: `git switch -c feature/<name>`.
2. **Plan.** Copilot Chat → agents dropdown → **pipe-planner**. Describe the task in a sentence or two.
   Answer its questions. Read `.ai-pipeline/<branch>/plan.md`. Approve, or say what to change.
3. **Build.** Click **Plan approved - implement it** (or pick **pipe-implementer**).
   It works task by task with tests, commits locally, and stops after 4 tasks or ~100 lines.
4. **Review.** Click **Send to review** (or pick **pipe-review**).
   You get one scorecard. Reply with the IDs to fix, e.g. `fix R1, R3`.
5. **Fix.** Click **Fix the approved items**. Then review again. Repeat steps 3-5 until the plan is done.
6. **Ship.** `git status` should show only your code. Push when you're happy. You always push.

## When something comes up
- **Small change?** The planner writes a short "Light" plan. You still approve it.
- **Bug?** Tell the planner it's a bug. It reproduces it and finds the cause before planning a fix.
- **Redesign or "Attack the Premise"?** The implementer or a reviewer stops and explains. Use the handoff back to **pipe-planner**, approve the new plan, continue.

## Where things are
- Plan, log, notes, review: `.ai-pipeline/<branch>/` in the repo (never committed).
- Principles: `skills/ub-mode`. Stack commands and quality checks: `skills/stack-dotnet` (default stack).
- .NET quality report by hand: `pwsh ~/.copilot/skills/stack-dotnet/scripts/ub-quality.ps1 -Path . -Filter "<regex>"`

## Change the framework
Edit files in this repo → note it in `CHANGELOG.md` → commit, push → on each machine run `update.ps1` (Mac: `pwsh ~/dev/ai-pipeline/update.ps1`, Windows: `powershell -ExecutionPolicy Bypass -File C:\Data\dev\ai-pipeline\update.ps1`) and restart VS Code.

## If it doesn't work
- **Agents missing from the dropdown:** check they're in `~/.copilot/agents/`, then restart VS Code.
- **No handoff buttons:** pick the next agent from the dropdown.
- **Reviewers don't run:** on `pipe-review`, open **Configure Tools** and enable the subagent tool.
- **Quality report fails:** run it with `-Check` to see what's missing.
