#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    evidence: dict = field(default_factory=dict)


def parse_owner_repo(remote_url: str) -> tuple[str, str] | None:
    m = re.search(r"github\.com[:/]+(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?$", remote_url)
    if m:
        return m.group("owner"), m.group("repo")
    m = re.search(r"bitbucket\.org[:/]+(?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?$", remote_url)
    if m:
        return m.group("owner"), m.group("repo")
    return None


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def workflow_files(repo: Path) -> list[Path]:
    wf = repo / ".github" / "workflows"
    if not wf.exists():
        return []
    files = sorted(list(wf.glob("*.yml")) + list(wf.glob("*.yaml")))
    return [p for p in files if p.is_file()]


def event_has_explicit_branches(text: str, event: str) -> tuple[bool, bool]:
    lines = text.splitlines()
    pattern = re.compile(rf"^(?P<indent>\s*){re.escape(event)}\s*:\s*$")
    for i, line in enumerate(lines):
        m = pattern.match(line)
        if not m:
            continue
        base_indent = len(m.group("indent"))
        found_scope = False
        j = i + 1
        while j < len(lines):
            cur = lines[j]
            if not cur.strip():
                j += 1
                continue
            indent = len(cur) - len(cur.lstrip(" "))
            if indent <= base_indent:
                break
            if re.match(r"^\s*branches\s*:\s*$", cur) or re.match(r"^\s*branches-ignore\s*:\s*$", cur):
                found_scope = True
            j += 1
        return True, found_scope
    return False, False


def likely_flaky_external_check(text: str) -> list[str]:
    hits = []
    patterns = {
        "F301": r"(?i)lychee|htmlproofer|linkinator|markdown-link-check|linkcheck",
        "F302": r"(?i)https?://",
    }
    for rule_id, pat in patterns.items():
        if re.search(pat, text):
            hits.append(rule_id)
    return hits


def default_branch_from_git(repo: Path) -> str | None:
    cp = subprocess.run(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    if cp.returncode != 0:
        return None
    ref = cp.stdout.strip()
    if "/" not in ref:
        return None
    return ref.split("/", 1)[1]


def branch_protection_status(repo: Path) -> tuple[str, dict]:
    gh = shutil.which("gh")
    if not gh:
        return "unknown", {"reason": "gh-cli-not-found"}

    cp = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=repo, text=True, capture_output=True)
    if cp.returncode != 0:
        return "unknown", {"reason": "no-origin-remote"}
    parsed = parse_owner_repo(cp.stdout.strip())
    if not parsed:
        return "unknown", {"reason": "unsupported-remote-url"}
    owner, name = parsed

    branch = default_branch_from_git(repo)
    if not branch:
        return "unknown", {"reason": "cannot-detect-default-branch", "repo": f"{owner}/{name}"}

    api = subprocess.run(
        [gh, "api", f"repos/{owner}/{name}/branches/{branch}/protection"],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    if api.returncode != 0:
        return "unknown", {"reason": "gh-api-failed", "stderr": api.stderr.strip(), "repo": f"{owner}/{name}", "branch": branch}

    try:
        data = json.loads(api.stdout)
    except json.JSONDecodeError:
        return "unknown", {"reason": "invalid-api-json", "repo": f"{owner}/{name}", "branch": branch}

    checks = {
        "force_push_blocked": data.get("allow_force_pushes", {}).get("enabled") is False,
        "deletion_blocked": data.get("allow_deletions", {}).get("enabled") is False,
        "pr_required": data.get("required_pull_request_reviews") is not None,
        "checks_required": data.get("required_status_checks") is not None,
        "conversation_resolution_required": data.get("required_conversation_resolution", {}).get("enabled") is True,
    }
    compliant = all(checks.values())
    return ("compliant" if compliant else "noncompliant", {"repo": f"{owner}/{name}", "branch": branch, "checks": checks})


def audit(repo: Path) -> dict:
    findings: list[Finding] = []

    agents = repo / "AGENTS.md"
    if agents.exists():
        text = read_text(agents)
        if "## Branch and CI Governance Baseline" not in text:
            findings.append(Finding("R201", "error", "Missing AGENTS branch/CI governance section"))
    else:
        findings.append(Finding("R200", "error", "Missing AGENTS.md"))

    wf_doc = repo / "docs" / "agents" / "workflows.md"
    if wf_doc.exists():
        wt = read_text(wf_doc)
        if "<!-- ORG_CI_GOVERNANCE_START -->" not in wt:
            findings.append(Finding("R202", "warn", "Missing org CI governance block in docs/agents/workflows.md"))
    else:
        findings.append(Finding("R202", "warn", "Missing docs/agents/workflows.md"))

    policy = repo / "docs" / "security" / "branch-ci-governance-policy.md"
    if not policy.exists():
        findings.append(Finding("R203", "error", "Missing docs/security/branch-ci-governance-policy.md"))

    pr1 = repo / ".github" / "pull_request_template.md"
    pr2 = repo / ".github" / "PULL_REQUEST_TEMPLATE.md"
    pr = pr1 if pr1.exists() else pr2
    if not pr.exists():
        findings.append(Finding("R204", "warn", "Missing pull request template"))
    else:
        if "## Branch & CI governance checklist" not in read_text(pr):
            findings.append(Finding("R205", "warn", "Missing PR branch/CI governance checklist"))

    for wf in workflow_files(repo):
        text = read_text(wf)
        for event, rule in (("push", "R206"), ("pull_request", "R207")):
            present, scoped = event_has_explicit_branches(text, event)
            if present and not scoped:
                findings.append(Finding(rule, "warn", f"Workflow {wf.relative_to(repo)} has {event} trigger without explicit branch scope"))
        flaky = likely_flaky_external_check(text)
        if "F301" in flaky and "F302" in flaky:
            findings.append(Finding("R208", "warn", f"Workflow {wf.relative_to(repo)} may run flaky external-link checks; keep non-blocking unless proven stable"))

    bp_state, bp_evidence = branch_protection_status(repo)
    if bp_state == "noncompliant":
        findings.append(Finding("R209", "warn", "Default branch protection is non-compliant with baseline", bp_evidence))
    elif bp_state == "unknown":
        findings.append(Finding("R210", "info", "Branch protection status unknown", bp_evidence))

    severities = {"error": 3, "warn": 2, "info": 1}
    highest = "ok"
    if findings:
        highest = max(findings, key=lambda f: severities.get(f.severity, 0)).severity

    return {
        "repo": str(repo),
        "findings": [asdict(f) for f in findings],
        "status": highest,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Audit branch protection and CI trigger governance baselines")
    p.add_argument("--repo", type=Path, default=Path("."))
    p.add_argument("--mode", choices=["warn", "enforce"], default="warn")
    p.add_argument("--out-json", type=Path, default=None)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo = args.repo.resolve()
    result = audit(repo)
    print(json.dumps(result, indent=2))

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")

    if args.mode == "warn":
        return 0

    for finding in result["findings"]:
        if finding.get("severity") == "error":
            return 1
        if finding.get("rule_id") in {"R206", "R207"}:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
