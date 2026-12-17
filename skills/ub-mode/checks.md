# Portable checks

Each line gives the trigger, owner, question, minimum evidence and reference. Use every applicable row. Keep references out of routine handoffs unless disputed.

| ID | Trigger | Owner | Question and evidence | Source |
|---|---|---|---|---|
| BOUND | Dependency or responsibility moves | architecture | What boundary applies? Cite the ADR or build rule and trace the changed dependency. | LOCAL |
| ONCE | Retried or concurrent write | architecture | What prevents duplicate effects? Trace the stable key, atomic enforcement, lifetime and ambiguous outcome. | AWS |
| RESUME | Multiple durable effects | architecture | How does each interrupted sequence finish? Trace persisted progress, reconciliation or compensation. | REC |
| STATE | Mutable shared state or migration | architecture | Who enforces invariants under overlap or mixed versions? Show locking, ownership or migration sequence and repair. | REL |
| RETRY | Remote failure or message delivery | practices | Who decides retry, termination and settlement? Trace error categories, backoff, limits, dead letters and replay. | AZ |
| OPS | Operator-visible failure or rollout | practices | How is failure detected and recovered? Show correlation, required audit, alert, operator action and rollback. | REL |
| API | Public schema, message or protocol changes | tests | Which old and new callers still work? Verify real serialization against contracts, including replay and field semantics. | API |
| REFACTOR | Existing behavior must survive restructuring | tests | Which characterization fails if observable behavior changes? Show before and after results. | MF |
| TRUST | Input, identity, settings or sensitive output | security | What crosses trust boundaries? Check validation, permissions, secrets and redaction on error paths. | LOCAL |
| LOAD | Fan-out, concurrency or resource pressure | security | What bounds peak work? Compare volume, timeout, memory and retries with capacity and lock budgets. | SRE |

LOCAL uses the applicable project policy and platform contract. References inform the check. The project need not use the source's stack.

- AWS https://docs.aws.amazon.com/wellarchitected/latest/framework/rel04-bp04.html
- REC https://learn.microsoft.com/azure/architecture/patterns/compensating-transaction
- REL https://docs.cloud.google.com/architecture/framework/reliability
- AZ https://learn.microsoft.com/azure/well-architected/reliability/handle-transient-faults
- API https://learn.microsoft.com/azure/architecture/microservices/design/api-design
- MF https://martinfowler.com/bliki/DefinitionOfRefactoring.html
- SRE https://sre.google/sre-book/handling-overload/
