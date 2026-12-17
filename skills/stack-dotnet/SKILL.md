---
name: stack-dotnet
description: Load for .NET commands or tool selection involving .sln, .slnx, .csproj or global.json. Reviewers use assigned evidence only.
---

# .NET

Run the repo's own build, test and format commands first. Use this toolkit when the plan asks for a before/after comparison. Never change package feeds or install tools. Never run tests that call a live system unless the plan names the non-production endpoint.

## Commands

Needs Python 3.10+, the repo's SDK, jscpd, and coverlet.collector in each test project. `-Mutate` also needs Stryker. Without PowerShell, run `quality.py` (see `--help`).

```powershell
./ub-quality.ps1 -Check
./ub-quality.ps1 -Path . -Target App.sln -BaselineOnly
./ub-quality.ps1 -Path . -Target App.sln -Baseline <baseline-folder> -TestProjects App.Tests
```

1. Capture the baseline on the plan's initial HEAD, before any edit. It records warnings and clones, not tests.
2. Run the full command once, after the last task. Pass test assembly names separated by commas. Leave out test projects that call live systems. The summary lists them as not run.
3. Read `summary.md` first. Open another report only for an item that failed.

Add `-CleanArchitecture` to both runs only if the repo follows the bundled Domain/Application rules. Add `-Mutate <glob> -MutateProject <project>` only if the plan asks for it.

## Results

Exit 0 is pass, 1 is fail, 2 is incomplete. Incomplete means blocked, not passed.

The gates are: build and named tests pass, no new analyzer or security warnings, no new clones of 50+ tokens in changed code, CRAP below 10 on touched methods, and no surviving mutants when mutation was planned.

- If a touched method was already over the CRAP limit, report it to me. Do not refactor outside the task to pass.
- `REVIEW` lines need a reviewer's answer: files without coverage data, skipped tests and test projects not run.
- A pass does not prove the business outcome.
