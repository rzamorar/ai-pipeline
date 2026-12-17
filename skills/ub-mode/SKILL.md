---
name: ub-mode
description: Planning principles and portable check selection for new work or scans. Skip follow-ups and reviewer contexts.
---

# Engineering decisions

Use the repository's language, test tools and supported extension points. Preserve behavior outside approved scope. Reproduce bugs, characterize refactors and prove changes through observable results. Keep one owner per decision. Prefer the smallest reversible change. Require a concrete failure or violated constraint before proposing extra abstractions, infrastructure or redesign.

Select checks by actual behavior. Use the adjacent checks.md rows only when relevant. Record a check once, beside the AC it protects. A project requirement can add checks. A repeated convention cannot override a documented rule. If an approved rule conflicts with a platform guarantee or business requirement, stop for a decision. External guidance needs a demonstrated consequence before it becomes a finding. Use local summaries by default. Verify the original source only for ambiguity, version-sensitive questions or explicit research.
