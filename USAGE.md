# How to use ai-pipeline

## Quick steps

Start on a new branch: `git switch -c feature/<name>`. Then use **3 agents, in order**:

**1. pipe-planner**
- You: describe the task
- It: asks questions and writes a plan
- You: `approved`

**2. pipe-implementer**
- You: `implement the plan`
- It: writes the code and tests, then commits

**3. pipe-review**
- You: `review` (or `full review` to always run every reviewer)
- It: shows one list of problems found
- You: `fix R1, R3`, or `none`

**If you chose fixes:** go back to **2** and type `fix the review items`, then **3** again.

**When review says nothing to fix:** `git push`. Done.

**The reviewers are inside pipe-review.** You never pick them. When you type `review`, it calls them for you:

```
pipe-review
  ├─ spec          (always first: does it do what the plan says?)
  ├─ architecture
  ├─ practices
  ├─ readability
  ├─ tests
  └─ security & performance
```

On small changes only some run; `full review` runs them all. Each problem in the list says which reviewer found it.

Use a new chat at each step to save tokens. Everything the next agent needs is saved in `.ai-pipeline/<branch>/`.

**In Codex** (VS Code extension, app or CLI) it's the same 3 steps, but you pick them as skills: type `$pipe-planner`, `$pipe-implementer`, `$pipe-review` (or `/skills`). No handoff buttons; the agent tells you the next step. Same `.ai-pipeline/` folder, so you can switch between Copilot and Codex mid-task.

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

## Save tokens
- **New chat for each stage.** Plan, notes and reviews live in `.ai-pipeline/`, so the next agent doesn't need the chat history.
- **Light changes get a lighter review** (spec + tests + readability). Ask for "full review" when you want all five lenses.
- **Follow-ups are cheap.** Once a plan, notes or review exists, a question or small change ("rename AC2", "why R3?") is answered directly without re-running everything. Say `full` (planner/implementer) or `full review` to force a full run.
- **Re-review checks only new commits** and only the lenses that had findings. `full review` reviews the whole branch again.
- **Turn off MCP servers you aren't using** (MCP: List Servers). Each one adds its tool descriptions to every request.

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
