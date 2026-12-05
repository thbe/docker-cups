# Graphify Governance

## Scope controls
Keep semantic extraction focused on source and content structure.

Baseline `.graphifyignore` entries:

- `_site/`
- `graphify-out/`
- `.jekyll-cache/`
- `.sass-cache/`
- `.cache/`
- `cache/`
- `node_modules/`
- `vendor/`
- `.agents/`
- `.context/`
- `static/images/`

## Runtime profile
- Model: `Qwen4-35B-A3B-oQ6e-mtp`
- Endpoint: `http://127.0.0.1:8000/v1`
- `GRAPHIFY_DISABLE_THINKING=1`
- `GRAPHIFY_MAX_OUTPUT_TOKENS=16384`
- `--token-budget 900`
- `--max-concurrency 1`
- `--api-timeout 240`

## Run policy
- Prefer incremental extraction (`graphify cluster-only --no-label`) for routine updates.
- Re-run full extraction only when ignore scope or topology changes materially.
- Treat partial/truncated extraction as non-authoritative.
- Record run status, warnings, and artifact counts in governance notes.
