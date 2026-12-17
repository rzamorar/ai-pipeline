# Portable checks

Use every row whose trigger matches the change.

| ID | Trigger | Owner | Question and evidence | Source |
|---|---|---|---|---|
| BOUND | Dependency or responsibility moves | architecture | What boundary applies? Cite the ADR or build rule and trace the changed dependency. | LOCAL |
| ONCE | Retried or concurrent write | architecture | What prevents duplicate effects? Trace the stable key, atomic enforcement, lifetime and ambiguous outcome. | AWS |
| RESUME | Multiple durable effects | architecture | How does each interrupted sequence finish? Trace persisted progress, reconciliation or compensation. | REC |
| STATE | Mutable shared state or migration | architecture | Who enforces invariants under overlap or mixed versions? Show locking, ownership or migration sequence and repair. | REL |
| ORDER | Messages or updates that can arrive late or out of order | architecture | What stops an old message overwriting newer state? Show the session, sequence or version check. | LOCAL |
| RETRY | Remote failure or message delivery | practices | Who decides retry, termination and settlement? Trace error categories, backoff, limits, dead letters and replay. | AZ |
| LOG | New failure path, message handler or external call | practices | Can one failed business item be traced from logs alone? Show the exception, business ID, correlation ID across each hop and log level. | LOCAL |
| OPS | Failure that someone must act on | practices | Who finds out, how fast, and what do they do? Show the alert or query, dead-letter handling and replay steps. | REL |
| CONFIG | New or changed setting, secret or package | practices | What happens if it is missing or wrong? Show startup validation, the value's source in each environment and why the package is needed. | LOCAL |
| RELEASE | Schema, contract, message or deploy-order change | practices | Can the previous version run again after this one has written data? Show deploy order, rollback steps and what happens to messages in flight. | REL |
| API | Public schema, message or protocol changes | tests | Which old and new callers still work? Verify real serialization against contracts, including replay and field semantics. | API |
| REFACTOR | Existing behavior must survive restructuring | tests | Which characterization fails if observable behavior changes? Show before and after results. | MF |
| TRUST | Input, identity, settings or sensitive output | security | What crosses trust boundaries? Check validation, permissions, secrets and redaction on error paths. | LOCAL |
| PERF | New query, loop over remote calls or large payload | security | What does it cost at production volume? Show query count, index, paging and payload limit. | LOCAL |
| LOAD | Fan-out, concurrency or resource pressure | security | What bounds peak work? Compare volume, timeout, memory and retries with capacity and lock budgets. | SRE |

LOCAL means the project's own policy and the platform's documentation. Open the other sources only to settle a dispute.

- AWS https://docs.aws.amazon.com/wellarchitected/latest/framework/rel04-bp04.html
- REC https://learn.microsoft.com/azure/architecture/patterns/compensating-transaction
- REL https://docs.cloud.google.com/architecture/framework/reliability
- AZ https://learn.microsoft.com/azure/well-architected/reliability/handle-transient-faults
- API https://learn.microsoft.com/azure/architecture/microservices/design/api-design
- MF https://martinfowler.com/bliki/DefinitionOfRefactoring.html
- SRE https://sre.google/sre-book/handling-overload/
