# Security Policy

## Reporting
Report vulnerabilities privately to the maintainers.

## Disclosure
Coordinate disclosure after a fix is available.

## Upstream Software Lifecycle Governance

### Scope and ownership
- Applies to all third-party software consumed directly or indirectly, including base images referenced by `Dockerfile FROM` and deployment manifests (`image:` fields).
- Derived images are upstream products too. If a Dockerfile uses `FROM upstream/...`, that base remains upstream-managed.
- Local build does **not** imply local software ownership; patch intake, CVE tracking, and lifecycle review still apply.

### Asset classes
| Class | Definition | Baseline expectation |
|---|---|---|
| `upstream-digest-pinned` | Upstream image pinned by immutable digest (`@sha256:...`) | Preferred default when practical. |
| `upstream-tag` | Upstream image pinned by mutable or semver tag (`:1.2`, `:latest`) | Allowed only with explicit review cadence and rollback mapping. |
| `upstream-derived-base` | Local/derived image built `FROM` upstream content | Treated as upstream for intake, patching, and emergency response. |

### Review cadence
- `critical` assets: weekly review.
- `high` assets: biweekly review.
- `medium` assets: monthly review.
- `low` assets: quarterly review.
- Every cadence check must update `docs/security/upstream-image-inventory.yaml:last_reviewed`.

### CVE emergency path
1. Open a security incident ticket and identify impacted inventory entries.
2. Triage severity and exploitability within one business day for high/critical advisories.
3. Patch to a safe upstream reference (prefer digest pinning) and run required validation.
4. Roll out with staged deployment/canary where supported.
5. Keep rollback-ready reference mapping in the same PR.
6. Record outcome, decision rationale, and residual risk in PR and incident record.

### Rollout and rollback rules
- Every upstream reference change must include old → new mapping in PR description.
- Rollout must be reversible without rebuilding unknown artifacts.
- Keep last known-good reference documented in inventory notes or release metadata.
- Block promotion if required validation evidence is missing.

### Auditability requirements
- `docs/security/upstream-image-inventory.yaml` is the source of truth for upstream software references.
- Every change to upstream references must include:
  - updated inventory entries,
  - validation evidence (logs/tests/scans),
  - rollback plan,
  - reviewer approval trace.

