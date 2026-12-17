---
name: stack-dotnet
description: Load for .NET commands or tool selection involving .sln, .slnx, .csproj or global.json. Reviewers use assigned evidence only.
---

# .NET

Resolve the approved solution/project, test projects and SDK. Reject ambiguous targets. Use repository build/test conventions and format checks where configured. Never change feeds, install tools or assume build targets and tests are harmless. Run only approved isolated commands. External tests require controlled data and an approved non-production endpoint.

## Select the gate

Use required repo checks first. Use this toolkit for approved differential .NET checks when applicable. Record required gates before editing. Never silently drop a required check. Select -CleanArchitecture on both runs only when the repo explicitly adopts the bundled Domain/Application naming and dependency restrictions. For other boundaries use repository tests or scoped dependency review. The report identifies omitted architecture automation. The optional helper resolves packages from its own directory, so verify its effective NuGet sources are approved.

## Gates

Use scripts/ub-quality.ps1 beside this skill or invoke its Python backend directly. Requires Python 3.10+, repo SDK (10+ for the optional architecture checker), coverlet.collector in test projects and jscpd. Stryker only for requested mutation. Use pwsh or Windows PowerShell. No automatic installs.

```powershell
./ub-quality.ps1 -Check
./ub-quality.ps1 -Path . -Target App.sln -BaselineOnly -TestProjects App.Tests
./ub-quality.ps1 -Path . -Target App.sln -Baseline <baseline-report-directory> -TestProjects App.Tests
```

Capture baseline on clean approved initial HEAD before edits, when using differential checks. Baseline collects build diagnostics and clones only. Use comma-separated test project assembly names. For multiple or nested solutions pass an explicit target. Run full gates once per final clean HEAD. Add -Mutate <glob> -MutateProject <project> only for planned isolated mutation. Use -ReportFilter for presentation only. No skipped-test gate runs.

Reuse only completed matching reports returned by the runner. Retain the baseline path in plan or notes. Missing baseline, missing tools or unverifiable results block readiness. Read summary.md first, then individual evidence as needed. Exit 0 means required automated checks passed, 1 failure, 2 incomplete. Baseline success alone never certifies a change.

Require build and discovered tests passing, no new analyzer warnings, no selected security warnings, no new jscpd clones of 50+ tokens touching changed code, touched methods below CRAP 10 and selected architecture checks passing. Review structural duplication manually. Require planned mutation proof and inspect survivors. Never manually mutate the working tree. Review coverage gaps and test count reductions independently. A successful script cannot certify business outcomes or release readiness.
