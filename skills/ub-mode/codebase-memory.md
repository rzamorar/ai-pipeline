# Using codebase-memory

Call index_status once. Use the index only if it matches this repo root, branch and HEAD. If it is missing, old or unclear, use native search. Never reindex.

- Planner: list_projects to find the repo, then search_graph or get_architecture. Record the project and revision in plan.md.
- Implementer: search_code, get_code_snippet or trace_path for named symbols. After your first edit, read the files instead.
- Review lead: detect_changes for the same range as the diff. Git decides what changed. Tell architecture whether the index is current.

Confirm every hit in the source. A graph result alone never closes a check.
