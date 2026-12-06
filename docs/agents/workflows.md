# Workflows

Agent workflows and escalation paths.

<!-- ORG_CI_GOVERNANCE_START -->
## Org-wide CI Governance Baseline

### Trigger clarity (mandatory)
- Every workflow must declare exact trigger events and branch scope.
- `push`/`pull_request` workflows must list branch filters explicitly.
- Trigger behavior is documented in this file and summarized in `AGENTS.md`.

### Default-branch protection baseline (mandatory)
- Protect default branch and require PR merges.
- Disallow force-push and branch deletion.
- Require resolved review conversations.
- For production-flagged repos with 4-eye capability: require at least one non-author approval.
- Solo/non-production repos may allow owner-merge with documented rationale.
- Require passing status checks before merge.

### Required-check quality (mandatory)
- Only deterministic checks belong to merge-blocking gates.
- Checks that depend on third-party uptime/rate limits/content drift (for example external-link checks) run as advisory, scheduled, or manual jobs.

### Observability (recommended)
- Use stable workflow/job names for run triage.
- Keep one clearly named deploy job per environment.

### Automation proposal
Use policy audit automation to:
1. detect workflows missing explicit branch trigger scopes,
2. detect likely flaky external-dependency checks in required paths,
3. report branch-protection state via provider API/CLI,
4. fail only in enforce mode after bootstrap.

### Rollout mode
- Phase 0 (bootstrap): add docs + checklists + inventory of workflows and branch protections.
- Phase 1 (warn-only): run audit in CI without blocking merges.
- Phase 2 (enforce): block merges on missing trigger clarity or non-compliant branch-protection baseline.

### Exception process
- Time-boxed exception with owner, reason, risk, compensating controls, and expiry date.
- Expired exceptions fail CI until renewed or removed.
<!-- ORG_CI_GOVERNANCE_END -->
