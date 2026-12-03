---
name: stack-dotnet
description: >
    How to build, test and quality-check C#/.NET code: detection, commands, quality gates
    and the dotnet-quality toolkit (CRAP, duplication, mutation, analyzers, clean
    architecture). Use whenever the stack is dotnet - the default stack - or the repo has
    .sln, .slnx or .csproj files.
---

# stack-dotnet

The .NET side of the ub-mode principles. ub-mode says *what* good looks like; this skill says *how to check it* in .NET.

## Detect

The stack is **dotnet** when the repo has a `.sln`, `.slnx`, `.csproj` or `global.json`. It is also the **default** when no other stack is detected.

## Commands

- Build: `dotnet build`
- Test: `dotnet test`
- Format check (only if the repo already uses it): `dotnet format --verify-no-changes`

## Quality report

The toolkit lives in this skill's `scripts/` folder. On a machine set up from the ai-pipeline repo that is:

- macOS / Linux: `~/.copilot/skills/stack-dotnet/scripts/ub-quality.ps1` (run with `pwsh`)
- Windows: `$HOME\.copilot\skills\stack-dotnet\scripts\ub-quality.ps1` (run with `pwsh` or `powershell`)

If it isn't there, look for `stack-dotnet/scripts/ub-quality.ps1` under `~/.claude/skills` or `~/.agents/skills`. If it can't be found, say so and continue without it.

```powershell
ub-quality.ps1 -Check                                          # what's missing on this machine
ub-quality.ps1 -Path <repo> -Filter "<file or class regex>"    # analyzers, tests, CRAP, duplication, architecture
ub-quality.ps1 -Path <repo> -Mutate "<glob>" -MutateProject <Project>.csproj   # + mutation testing
```

It builds with extra analyzers, runs tests with coverage, and reports analyzer warnings, CRAP, duplication and clean-architecture violations. Reports go to the system temp folder under `ub-quality/<repo>/<branch>`, with the commit they were made from in `commit.txt` and a short **`summary.md`** (top analyzer rules, CRAP list, duplication, architecture). **Agents read `summary.md` first** and open the detailed files only when needed. **Nothing tracked by git changes**: the build writes `bin/obj` as usual (git-ignored). Running it is always allowed, including for read-only agents. Use `-Filter` to limit the report to the files you changed.

A report is **current** when its `commit.txt` matches `git rev-parse --short HEAD`. **Reuse a current report; never re-run it.** A report is **stale** when the commit differs: re-run it rather than quoting stale numbers.

When to run it:
- **Planner**: only for scans and Full plans. Light plans skip it.
- **Implementer**: before handing over to review (the quality gate).
- **Review lead**: reuse the implementer's report if it is current; re-run only if the commit changed.

## Quality gates (before handing code to review)

1. Build succeeds and all tests pass.
2. No method you touched at **CRAP 10** or above.
3. No new analyzer warnings in changed files, and no security warnings.
4. Architecture check passes.
5. No new duplication.
6. Mutation testing: run on risky logic when the plan asks for it; work logic survivors before string or log-message survivors.

## Mapping to ub-mode tools

crapper, dryer and mutator don't support C#; this toolkit covers them.

- **Crapper** → coverlet + `crap.py` (crapper's formula). coverlet counts each `?.`, `??`, `&&`, `||` and pattern as a branch, so C# scores run higher; a fully covered method scores exactly its complexity. Cover anything below 100% first, then split methods that are complex by logic.
- **Dryer** → jscpd. Finds copied token runs only, not structural similarity; review same-shaped methods by eye. Matching property lists across layers are expected.
- **Mutator** → Stryker.NET in solution mode. Work logic survivors before `String mutation` survivors in log or message text. Before trusting a test, apply its mutant by hand and watch it fail; restore the file and touch its timestamp, or the incremental build reuses the mutated binary.
- **Readability and best practices** → Sonar, Roslynator and Meziantou analyzers (rules in `scripts/ub-quality.globalconfig`). Sonar S3776 (cognitive complexity) and S1541 (cyclomatic > 10) back the CRAP gate.
- **Clean architecture** → `scripts/archcheck.cs` (NetArchTest). `*.Domain` and `*.Application` must not depend on outer layers or infrastructure technology (HTTP, ASP.NET Core, EF Core, Azure, Polly). Add more forbidden namespaces with `--forbid Ns1,Ns2`.

## Prerequisites (per machine)

- .NET SDK 10 or later (for `dotnet run archcheck.cs`)
- Python 3 (for `crap.py`)
- jscpd: `npm install -g jscpd`
- dotnet-stryker, only for mutation: `dotnet tool install -g dotnet-stryker`
- PowerShell 7 (`pwsh`) on macOS / Linux
- `coverlet.collector` in each test project (most test templates include it)

Run `ub-quality.ps1 -Check` to see what's missing.
