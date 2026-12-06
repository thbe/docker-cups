# Branch Protection and CI Governance Policy

## Purpose

Prevent release gaps caused by implicit workflow behavior or weak branch controls.

## Non-negotiables

- Branch protection is mandatory on every production-relevant default branch.
- Workflow routing is based on explicit event/branch triggers, not commit-subject naming conventions, unless code explicitly implements such filtering.
- Merge-blocking checks must be stable and deterministic.

## Mandatory baseline controls

### 1) Default branch protection

Apply to `main`/`master`:

- disallow force-push
- disallow branch deletion
- require PR before merge
- require resolved review conversations
- for production-flagged repos with 4-eye capability: require at least one non-author approval
- require required status checks to pass

Admin bypass is emergency-only and must be followed by regular PR + post-incident documentation.

### 2) CI trigger clarity

Every workflow must document:

- trigger events (`push`, `pull_request`, `release`, `workflow_dispatch`, etc.)
- exact branch filters for `push` and PR target branches
- which jobs are merge-blocking versus advisory

### 3) Required-check quality

- Keep flaky checks out of required gates.
- Third-party dependent checks (external link checks, external SaaS calls) should be advisory/scheduled/manual unless historical stability is proven.

## Decision matrix for CI gate strictness

| Change type | Examples | Required validation depth | Approval depth | Gate policy |
|---|---|---|---|---|
| Patch-level workflow tweak | job rename, timeout tuning | workflow lint + targeted run | owner or 1 reviewer (production-flagged: 1 non-author reviewer) | keep required checks unchanged |
| Minor trigger/pipeline behavior change | add branch trigger, reorder jobs | targeted run on affected branches + evidence | owner + service owner (production-flagged: 2 reviewers incl. service owner) | allow required-gate updates if stable |
| Major delivery-path change | new deploy flow, environment migration | full end-to-end dry run + rollback drill | 2 reviewers incl. platform/security | staged rollout, temporary advisory mode allowed |
| Incident emergency change | disable flaky blocker, hotfix trigger | minimum safe validation + incident note | incident owner (production-flagged: incident owner + non-author maintainer) | temporary exception with expiry |

## External dependency handling

- Maintain an allowlist/ignorelist process for unstable domains.
- Track recurring external failures and either replace dependency or downgrade to advisory checks.

## Automation proposal (CI/script)

Audit workflow and branch controls automatically:

1. Discover workflow files under `.github/workflows/*.yml` and `*.yaml`.
2. Detect missing explicit branch lists on `push`/`pull_request` triggers.
3. Detect likely flaky external checks in merge-critical workflows (for example strict link-check jobs calling third-party sites).
4. Query branch-protection state via API/CLI and compare against baseline controls.
5. Fail in enforce mode for missing baseline controls; keep warn-only mode during rollout.

Example CI command shape:

```bash
python3 tools/branch_ci_governance_audit.py --mode warn
python3 tools/branch_ci_governance_audit.py --mode enforce
```

## Rollout plan

- **Phase 0 (bootstrap):** document policy + per-repo workflow trigger map.
- **Phase 1 (warn-only):** run governance audit in CI, collect drift.
- **Phase 2 (enforce):** make baseline controls and trigger clarity merge-blocking.

## Exception process

Every exception must include:

- scope and impacted workflows/branches
- reason and risk statement
- compensating controls
- owner
- expiry date

Expired exceptions fail governance audit until renewed or removed.
