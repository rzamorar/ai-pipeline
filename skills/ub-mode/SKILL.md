---
name: ub-mode
description: >
    The shared engineering principles for every pipe- agent and for any code change:
    First Make it Work, then Make it Right, then Follow Practice. Use whenever you plan,
    write, change or review code, or when the user runs /ub-mode.
---

# ub-mode

Every time you are asked to make a change follow:

- First Make it Work.
- Then Make it Right.
- Follow Practice

# First Make it Work

## Laziness Protocol

- One decision lives in one place.
- Ship the smallest edit that solves the problem.

## Foundational Thinking

- Get the data shape right before you write the logic.
- Do first whatever helps every later phase.
- If a concurrent writer would matter, do not share state.

## TDD

- Write the failing test before you change the code.
- See it fail for the reason you expect.
- Make the smallest change that makes it pass.
- If an honest test is impractical, do not write a bad one.

## Redesign From First Principles

- Do not bolt a new requirement onto the old design.
- Ask what you would have built if it had been there from the start, think that through, and deliver it in pieces.
- A redesign is proposed, not done on the spot: the planner plans it, the human approves it, then it is built in pieces.

## Attack the Premise

- When two fixes that share one premise fail the same gate, write that premise in one sentence and count which actors hold the imbalance.
- Remove the assignment.
- Do not start another fix until you have done that.
- Stop and report the premise to the human before changing direction.

## Subtract Before You Add

- Take complexity out before you add anything.

## Outcome-Oriented Execution

- Aim at the end state you can check.
- A break in the middle is allowed when you planned it and can undo it.

## Build the Lever

- If the work is not obvious at a glance, build the tool that does it.
- Do one unit by hand, then make the tool match that unit.

## Architecture

### Model the Domain

- Put the domain in a structure that makes the illegal states impossible.
- Maintain a glossary of domain terms.
- If the code is already clear and local, leave it.

### Boundary Discipline

- Check the data where it enters.
- Inside, trust it.
- Keep the business logic in a pure function.

### Type System Discipline

- Make the illegal value impossible to write.
- Parse outside data once, where it comes in.
- Do not silence the compiler.

### Make Operations Idempotent

- Running it twice, or running it after a crash halfway through, ends in the same state.

### Separate Before Serializing Shared State

- If they do not need the same mutable thing, give each its own.
- If they do, allow one writer, and enforce that in the structure.

# Then Make it Right

## Fix Root Causes

- Reproduce it.
- Fix the cause.
- A guard that only hides the crash is not a fix.

## Sequence work into verifiable units

- Finish one small unit and check it.
- Then start the next.

## Test Behavior, Not Implementation

- The test calls the code the way its user does and checks the result that user would see.
- If the test would still pass when every function returned nothing, throw it out.

## Crapper

- Use the crapper tool
- Reduce each function under CRAP 10 by splitting it, by testing it, or both.
- Consider whether case statements are worth reducing.
- In C#/.NET, see [.NET Tooling](#net-tooling).

## Dryer

- Use the dryer tool to eliminate duplication that rank 0.8 or above.
- In C#/.NET, see [.NET Tooling](#net-tooling).

## Mutator

- Use the mutator tool
- Cover the uncovered.
- Kill the survivors.
- Delete dead code.
- In C#/.NET, see [.NET Tooling](#net-tooling).

## Refactoring

- Pin what the code does.
- Change the structure.
- Prove the behavior did not change.

# Practice

## Keep a Log

- Keep a log of every action you take and the reason you took it, in `.ai-pipeline/<branch>/log.md`.
- Report that log upon completion.

## Guard the Context Window

- Keep the main thread small.
- Send the bulk elsewhere, and keep the summary.

## Commit

- Commit locally after each verified unit, in small ordered commits.
- Each commit says why, what changed, and how you proved it.
- Never push. The human pushes.

# .NET Tooling

crapper, dryer and mutator do not support C#. The `dotnet-quality` toolkit in the ai-pipeline repo (`<ai-pipeline>/tools/dotnet-quality`, where `<ai-pipeline>` is where the repo is cloned on this machine) covers them for any .NET repository without changing it.

## Run

```powershell
<ai-pipeline>/tools/dotnet-quality/ub-quality.ps1 -Path <repo> -Filter "<file or class regex>"
<ai-pipeline>/tools/dotnet-quality/ub-quality.ps1 -Path <repo> -Mutate "<glob>" -MutateProject <Project>.csproj
```

It builds with extra analyzers, runs tests with coverage, and reports analyzer warnings, CRAP, duplication and clean-architecture violations. Reports go to the system temp folder under `ub-quality/<repo>`. Nothing is written to the repository.

## Mapping

- **Crapper** → coverlet + `crap.py` (crapper's formula). coverlet counts each `?.`, `??`, `&&`, `||` and pattern as a branch, so C# scores run higher; a fully covered method scores exactly its complexity. Cover anything below 100% first, then split methods that are complex by logic.
- **Dryer** → jscpd. Finds copied token runs only, not structural similarity; review same-shaped methods by eye. Matching property lists across layers are expected.
- **Mutator** → Stryker.NET in solution mode. Work logic survivors before `String mutation` survivors in log or message text. Before trusting a test, apply its mutant by hand and watch it fail; restore the file and touch its timestamp, or the incremental build reuses the mutated binary.
- **Readability and best practices** → Sonar, Roslynator and Meziantou analyzers via `dotnet build -p:UbQuality=true` (or `UB_QUALITY=1` for an IDE session). Sonar S3776 (cognitive complexity) and S1541 (cyclomatic > 10) back the CRAP gate.
- **Clean architecture** → `archcheck.cs` (NetArchTest). `*.Domain` and `*.Application` must not depend on outer layers or infrastructure technology (HTTP, ASP.NET Core, EF Core, Azure, Polly).
