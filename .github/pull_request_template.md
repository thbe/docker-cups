## Summary

- 

## Validation

- 

## Upstream update checklist

- [ ] `docs/security/upstream-image-inventory.yaml` updated for every upstream asset touched.
- [ ] Old → new upstream reference mapping documented in this PR.
- [ ] Validation evidence attached (tests/scans/runtime checks).
- [ ] Rollback plan documented with last known-good reference.

## Branch & CI governance checklist

- [ ] Default branch protection baseline is configured (`no force-push`, `no deletion`, `PR required`, `resolved conversations`, `required checks`).
- [ ] If this is a production-flagged repo with 4-eye capability, at least one non-author approval is required.
- [ ] Workflow trigger scope changed? If yes, old → new trigger matrix documented in this PR.
- [ ] Merge-blocking checks remain stable/deterministic; flaky third-party checks are advisory/scheduled/manual.
- [ ] Rollback path for workflow/policy change documented.
