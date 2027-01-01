#!/usr/bin/env python3
"""QC360 Universal Offline Verification CLI (Python 3 stdlib only).

Subcommands:
  - lint-draft: External copy hygiene and tone linter.
  - check-dates: Strict real-calendar date and freshness validator.
  - check-evidence: 13-dimension release evidence and causal post-mortem gate.
  - check-actual-output: Post-commit actual-output vs intention parity checker.
  - selftest: Isolated adversarial synthetic self-test suite.

All subcommands write structured JSON to --output and print a concise status line
to stdout. Exit codes:
  0 = PASS
  1 = Usage or runtime error
  2 = BLOCKED / HOLD / lint or validation failure
  3 = REVIEW_REQUIRED (check-evidence complete; never auto-approves release)
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

MANDATORY_DIMENSIONS = (
    "scope",
    "facts",
    "logic",
    "state",
    "security",
    "failure",
    "integrations",
    "ux",
    "legal",
    "quality",
    "release",
    "ops",
    "postmortem",
)

HEX64_RE = re.compile(r"^[a-f0-9]{64}$", re.IGNORECASE)
ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
GENERIC_PLACEHOLDER_RE = re.compile(
    r"^(?:pass|yes|ok|n/a|unknown|placeholder|test|done|verified|success)[.! ]*$",
    re.IGNORECASE,
)

BANNED_GUARANTEES = (
    re.compile(r"\bguaranteed\s+cancellation\b", re.IGNORECASE),
    re.compile(r"\b100%\s+guaranteed\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+outcome\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+approval\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+refund\b", re.IGNORECASE),
    re.compile(r"\bwe\s+guarantee\b", re.IGNORECASE),
)

HOSTILE_CUSTOMER_PHRASES = (
    re.compile(r"\bdo\s+not\s+send\s+follow-up\s+emails\b", re.IGNORECASE),
    re.compile(r"\bas\s+already\s+stated\s+on\s+our\s+website\b", re.IGNORECASE),
    re.compile(r"\bno\s+error\s+occurred\s+on\s+our\s+side\b", re.IGNORECASE),
    re.compile(
        r"\bthere\s+have\s+been\s+no\s+errors\s+on\s+our\s+side\b", re.IGNORECASE
    ),
    re.compile(r"\bper\s+our\s+policy\s+section\b", re.IGNORECASE),
)

US_CLINICAL_TERMS = (
    re.compile(r"\bacetaminophen\b", re.IGNORECASE),
    re.compile(r"\bepinephrine\b", re.IGNORECASE),
    re.compile(r"\balbuterol\b", re.IGNORECASE),
    re.compile(r"\bmeperidine\b", re.IGNORECASE),
    re.compile(r"\bmg/dL\b"),
    re.compile(r"\bmEq/L\b"),
)

PLACEHOLDER_PATTERNS = (
    re.compile(r"\b0000000\b"),
    re.compile(r"\[INSERT\b", re.IGNORECASE),
    re.compile(r"\[NAME\]", re.IGNORECASE),
    re.compile(r"\[YOUR\s+NAME\]", re.IGNORECASE),
    re.compile(r"\bTBD\b"),
    re.compile(r"\bTODO\b"),
    re.compile(r"\bPLACEHOLDER\b", re.IGNORECASE),
    re.compile(r"<INSERT\b", re.IGNORECASE),
)

MAX_ARTIFACT_BYTES = 20 * 1024 * 1024


def sha256_bytes(data: bytes) -> str:
  return hashlib.sha256(data).hexdigest()


def write_json_output(data: Any, output_path: str) -> None:
  out = Path(output_path)
  out.parent.mkdir(parents=True, exist_ok=True)
  with out.open("w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2)
    fh.write("\n")


def is_nonempty_str(val: Any, min_len: int = 1, max_len: int = 512) -> bool:
  if not isinstance(val, str):
    return False
  s = val.strip()
  return min_len <= len(s) <= max_len


def is_meaningful(val: Any, min_len: int) -> bool:
  if not isinstance(val, str):
    return False
  s = val.strip()
  return len(s) >= min_len and not GENERIC_PLACEHOLDER_RE.match(s)


def parse_iso_timestamp(val: Any) -> dt.datetime | None:
  if not isinstance(val, str) or not val.strip():
    return None
  raw = val.strip()
  if raw.endswith("Z"):
    raw = raw[:-1] + "+00:00"
  try:
    parsed = dt.datetime.fromisoformat(raw)
  except ValueError:
    return None
  if parsed.tzinfo is None:
    parsed = parsed.replace(tzinfo=dt.timezone.utc)
  return parsed.astimezone(dt.timezone.utc)


def lint_draft(text: str, register: str, region: str) -> dict[str, Any]:
  blockers: list[str] = []
  if not isinstance(text, str) or not text.strip():
    return {
        "ok": False,
        "register": register,
        "region": region,
        "blockers": ["Draft text is empty or missing."],
    }

  if "\u2014" in text:
    blockers.append(
        "Em-dash character detected (forbidden; use a hyphen, colon, or comma)."
    )

  if register in ("legal", "customer"):
    for rx in BANNED_GUARANTEES:
      m = rx.search(text)
      if m:
        blockers.append(
            f'Banned outcome guarantee phrase "{m.group(0)}" detected in {register} draft.'
        )

  if register == "customer":
    for rx in HOSTILE_CUSTOMER_PHRASES:
      m = rx.search(text)
      if m:
        blockers.append(
            f'Hostile or dismissive customer phrase "{m.group(0)}" detected.'
        )

  if register == "clinical" and region == "uk":
    for rx in US_CLINICAL_TERMS:
      m = rx.search(text)
      if m:
        blockers.append(
            f'US clinical term or unit "{m.group(0)}" detected; use UK clinical naming and SI units.'
        )

  for rx in PLACEHOLDER_PATTERNS:
    m = rx.search(text)
    if m:
      blockers.append(
          f'Unfilled synthetic placeholder "{m.group(0)}" detected in external draft.'
      )

  return {
      "ok": len(blockers) == 0,
      "register": register,
      "region": region,
      "blockers": blockers,
  }


def check_dates(
    items: list[dict[str, Any]], reference_date_str: str
) -> dict[str, Any]:
  m_ref = ISO_DATE_RE.match(reference_date_str.strip())
  if not m_ref:
    raise ValueError("reference-date must be YYYY-MM-DD")
  ref_date = dt.date(int(m_ref.group(1)), int(m_ref.group(2)), int(m_ref.group(3)))
  ref_dt_end = dt.datetime(
      ref_date.year, ref_date.month, ref_date.day, 23, 59, 59, tzinfo=dt.timezone.utc
  )

  results: list[dict[str, Any]] = []
  failures: list[dict[str, Any]] = []

  for idx, item in enumerate(items):
    item_id = str(item.get("id", f"item-{idx}"))
    raw_date = item.get("date")
    max_age = item.get("max_age_days")
    entry: dict[str, Any] = {"id": item_id, "date": raw_date, "status": "VALID"}

    if not isinstance(raw_date, str) or not raw_date.strip():
      entry["status"] = "INVALID"
      entry["reason"] = "Date value is missing or not a string."
      failures.append(entry)
      results.append(entry)
      continue

    raw_clean = raw_date.strip()
    m_date = ISO_DATE_RE.match(raw_clean)
    if m_date:
      try:
        parsed_date = dt.date(
            int(m_date.group(1)), int(m_date.group(2)), int(m_date.group(3))
        )
      except ValueError as exc:
        entry["status"] = "INVALID"
        entry["reason"] = f"Impossible calendar date: {exc}"
        failures.append(entry)
        results.append(entry)
        continue
      delta_days = (ref_date - parsed_date).days
      if delta_days < 0:
        entry["status"] = "FUTURE"
        entry["reason"] = f"Date is {-delta_days} day(s) in the future."
        failures.append(entry)
      elif max_age is not None and delta_days > int(max_age):
        entry["status"] = "STALE"
        entry["reason"] = (
            f"Date is {delta_days} day(s) old, exceeding max_age_days={max_age}."
        )
        failures.append(entry)
      else:
        entry["age_days"] = delta_days
      results.append(entry)
      continue

    parsed_ts = parse_iso_timestamp(raw_clean)
    if parsed_ts is None:
      entry["status"] = "INVALID"
      entry["reason"] = "Unparseable or impossible ISO date/timestamp."
      failures.append(entry)
      results.append(entry)
      continue

    if parsed_ts > ref_dt_end + dt.timedelta(minutes=5):
      entry["status"] = "FUTURE"
      entry["reason"] = "Timestamp is in the future beyond tolerance."
      failures.append(entry)
    else:
      age_days = (ref_date - parsed_ts.date()).days
      if max_age is not None and age_days > int(max_age):
        entry["status"] = "STALE"
        entry["reason"] = (
            f"Timestamp is {age_days} day(s) old, exceeding max_age_days={max_age}."
        )
        failures.append(entry)
      else:
        entry["age_days"] = max(0, age_days)
    results.append(entry)

  return {
      "ok": len(failures) == 0,
      "referenceDate": reference_date_str,
      "checked": len(results),
      "failed": len(failures),
      "results": results,
      "failures": failures,
  }


def _within_root(root: Path, candidate: Path) -> bool:
  try:
    rel = candidate.relative_to(root)
    return str(rel) not in ("", ".")
  except ValueError:
    return False


def _artifact_ok(art: Any, root: Path) -> bool:
  if not isinstance(art, dict):
    return False
  rel_path = art.get("path")
  digest = art.get("sha256")
  if not isinstance(rel_path, str) or not isinstance(digest, str):
    return False
  if not HEX64_RE.match(digest):
    return False
  try:
    root_real = root.resolve(strict=True)
    candidate = (root_real / rel_path)
    if candidate.is_symlink():
      return False
    resolved = candidate.resolve(strict=True)
    if not _within_root(root_real, resolved):
      return False
    if not resolved.is_file():
      return False
    if resolved.stat().st_size > MAX_ARTIFACT_BYTES:
      return False
    return sha256_bytes(resolved.read_bytes()) == digest.lower()
  except OSError:
    return False


def _evidence_record_ok(
    rec: Any,
    artifact_root: Path,
    project_id: str,
    check_id: str,
    fingerprint: str,
    allow_owner_risk: bool,
    now_utc: dt.datetime,
) -> bool:
  if not isinstance(rec, dict):
    return False
  if rec.get("status") != "PASS":
    return False
  if rec.get("projectId") != project_id or rec.get("checkId") != check_id:
    return False
  if rec.get("fingerprint") != fingerprint:
    return False
  if not (
      is_meaningful(rec.get("method"), 15)
      and is_meaningful(rec.get("expected"), 15)
      and is_meaningful(rec.get("observed"), 15)
      and is_meaningful(rec.get("reviewer"), 3)
  ):
    return False
  ts = parse_iso_timestamp(rec.get("checkedAt"))
  if ts is None:
    return False
  age_sec = (now_utc - ts).total_seconds()
  if age_sec < -300 or age_sec > 30 * 86400:
    return False
  artifacts = rec.get("artifacts")
  if not isinstance(artifacts, list) or not artifacts:
    return False
  hashes: list[str] = []
  for a in artifacts:
    if not _artifact_ok(a, artifact_root):
      return False
    hashes.append(a["sha256"].lower())
  if len(set(hashes)) != len(hashes):
    return False

  kind = rec.get("kind")
  if kind == "automated":
    exit_code = rec.get("exitCode")
    if isinstance(exit_code, bool) or exit_code != 0:
      return False
    if not is_meaningful(rec.get("command"), 5):
      return False

  if check_id == "legal":
    if kind == "qualified-review":
      return True
    if kind == "owner-risk-accepted":
      return bool(
          allow_owner_risk is True
          and rec.get("solicitorReviewed") is False
          and is_meaningful(rec.get("ownerDirective"), 15)
          and is_meaningful(rec.get("acceptedRisks"), 25)
      )
    return False

  return kind in ("automated", "manual", "qualified-review")


def _causal_chain_ok(incident: dict[str, Any], artifact_root: Path) -> bool:
  causal = incident.get("causalAnalysis")
  if not isinstance(causal, dict):
    return False
  fields = (
      "symptom",
      "containment",
      "rootCause",
      "failedSafeguard",
      "systemicCorrection",
      "prevention",
      "verification",
  )
  values: list[str] = []
  for k in fields:
    val = causal.get(k)
    if not is_meaningful(val, 25):
      return False
    values.append(val.strip().lower())
  if len(set(values)) != len(values):
    return False

  rel_wf = incident.get("relatedWorkflows")
  if not isinstance(rel_wf, list) or not rel_wf:
    return False
  for wf in rel_wf:
    if not isinstance(wf, dict):
      return False
    if not (
        is_meaningful(wf.get("workflow"), 5)
        and is_meaningful(wf.get("result"), 15)
    ):
      return False

  reg_file = incident.get("regressionFile")
  reg_sha = incident.get("regressionSha256")
  reg_cmd = incident.get("regressionCommand")
  if not (
      isinstance(reg_file, str)
      and reg_file.strip()
      and isinstance(reg_sha, str)
      and HEX64_RE.match(reg_sha)
      and is_meaningful(reg_cmd, 8)
  ):
    return False

  return _artifact_ok({"path": reg_file, "sha256": reg_sha}, artifact_root)


def check_evidence(
    policy: dict[str, Any],
    evidence: dict[str, Any],
    incidents: list[dict[str, Any]],
    artifact_root: Path,
    project_id: str,
    fingerprint: str,
    dirty: bool,
    now_utc: dt.datetime | None = None,
) -> dict[str, Any]:
  now = now_utc or dt.datetime.now(dt.timezone.utc)
  dims = policy.get("dimensions")
  projects = policy.get("projects")
  if not isinstance(dims, list) or not isinstance(projects, list):
    raise ValueError("Invalid policy shape: dimensions and projects must be lists.")
  dim_ids = [d.get("id") for d in dims if isinstance(d, dict)]
  if len(set(dim_ids)) != len(dim_ids) or any(
      d not in dim_ids for d in MANDATORY_DIMENSIONS
  ):
    raise ValueError("Policy is missing or duplicating mandatory dimensions.")

  proj = next(
      (p for p in projects if isinstance(p, dict) and p.get("id") == project_id),
      None,
  )
  if proj is None:
    raise ValueError(f"Unknown project_id in policy: {project_id}")

  allow_owner_risk = bool(proj.get("allowOwnerRiskAcceptance") is True)
  records = evidence.get("records") if isinstance(evidence, dict) else {}
  if not isinstance(records, dict):
    records = {}

  project_incidents = [
      i for i in incidents if isinstance(i, dict) and i.get("project") == project_id
  ]
  checks: list[dict[str, str]] = []
  for c in proj.get("checks", []):
    cid = str(c).split(" ")[0]
    checks.append({"id": cid, "title": str(c)})
  for inc in project_incidents:
    iid = str(inc.get("id", ""))
    if iid and not any(x["id"] == iid for x in checks):
      checks.append({"id": iid, "title": str(inc.get("title", iid))})

  all_items = [
      {"id": d["id"], "title": d.get("title", d["id"])} for d in dims
  ] + checks

  usage: dict[str, int] = {}
  for item in all_items:
    rec = records.get(item["id"])
    if _evidence_record_ok(
        rec,
        artifact_root,
        project_id,
        item["id"],
        fingerprint,
        allow_owner_risk,
        now,
    ):
      for a in rec["artifacts"]:
        h = a["sha256"].lower()
        usage[h] = usage.get(h, 0) + 1

  def recorded_unique(cid: str) -> bool:
    rec = records.get(cid)
    if not _evidence_record_ok(
        rec, artifact_root, project_id, cid, fingerprint, allow_owner_risk, now
    ):
      return False
    return any(usage.get(a["sha256"].lower(), 0) == 1 for a in rec["artifacts"])

  states = [
      {
          "id": item["id"],
          "title": item["title"],
          "status": "EVIDENCE_RECORDED"
          if recorded_unique(item["id"])
          else "NOT_VERIFIED",
      }
      for item in all_items
  ]

  reasons: list[str] = []
  if dirty:
    reasons.append("Working tree has uncommitted changes; release revision not clean.")

  for st in states:
    if st["status"] != "EVIDENCE_RECORDED":
      reasons.append(f'{st["id"]} evidence missing, invalid, stale, or reused.')

  missing_req = [
      rid
      for rid in proj.get("incidents", [])
      if not any(inc.get("id") == rid for inc in project_incidents)
  ]
  if missing_req:
    reasons.append(
        "Missing required incident definitions: " + ", ".join(missing_req)
    )

  blockers: list[dict[str, str]] = []
  for inc in project_incidents:
    iid = str(inc.get("id", ""))
    sev = str(inc.get("severity", "?"))
    title = str(inc.get("title", ""))
    closure = inc.get("closure")
    base_rec = records.get(iid)

    base_ok = recorded_unique(iid)
    causal_ok = _causal_chain_ok(inc, artifact_root)
    closure_ok = _evidence_record_ok(
        closure,
        artifact_root,
        project_id,
        f"closure:{iid}",
        fingerprint,
        allow_owner_risk,
        now,
    )
    distinct_reviewer = (
        base_ok
        and closure_ok
        and str(closure.get("reviewer", "")).strip().lower()
        != str(base_rec.get("reviewer", "")).strip().lower()
    )
    distinct_artifact = closure_ok and any(
        a["sha256"].lower() not in usage for a in closure.get("artifacts", [])
    )

    if (
        inc.get("status") != "CLOSED"
        or not base_ok
        or not causal_ok
        or not closure_ok
        or not distinct_reviewer
        or not distinct_artifact
    ):
      blockers.append({"id": iid, "severity": sev, "title": title})
      reasons.append(f"{iid} ({sev}) open or unverified causal closure.")

  gate = "BLOCKED" if reasons else "REVIEW_REQUIRED"
  return {
      "project": project_id,
      "fingerprint": fingerprint,
      "dirty": dirty,
      "gate": gate,
      "coverage": {
          "recorded": sum(1 for x in states if x["status"] == "EVIDENCE_RECORDED"),
          "total": len(states),
      },
      "blockers": blockers,
      "reasons": reasons,
      "note": (
          "REVIEW_REQUIRED never authorizes release on its own; "
          "independent human review and sign-off remain mandatory."
      ),
  }


def check_actual_output(data: dict[str, Any]) -> dict[str, Any]:
  out: dict[str, Any] = {
      "observedOutcome": "UNKNOWN",
      "intendedCompletion": "UNVERIFIED",
      "authority": "UNKNOWN",
      "nextAction": "RECONCILE_NO_RETRY",
      "flags": [],
  }
  if not isinstance(data, dict):
    out["flags"].append("MISSING_INTENT")
    return out

  intent = data.get("intention")
  if not isinstance(intent, dict) or not all(
      is_nonempty_str(intent.get(k))
      for k in ("target", "revision", "environment", "actionId")
  ):
    out["flags"].append("MISSING_INTENT")
    return out

  auth = data.get("authority")
  if not isinstance(auth, dict) or auth.get("status") not in (
      "VERIFIED",
      "NOT_REQUIRED",
      "MISSING",
      "UNKNOWN",
  ):
    out["flags"].append("AUTHORITY_UNKNOWN")
  elif auth["status"] == "VERIFIED" and (
      auth.get("bound") != intent or not is_nonempty_str(auth.get("sourceRef"))
  ):
    out["authority"] = "UNKNOWN"
    out["flags"].append("AUTHORITY_SCOPE_MISMATCH")
  else:
    out["authority"] = auth["status"]
    if auth["status"] in ("MISSING", "UNKNOWN"):
      out["flags"].append("AUTHORITY_" + auth["status"])

  obs = data.get("observation")
  valid_kinds = (
      "SENT_RECORD",
      "RECIPIENT_RECEIPT",
      "SUBMISSION_RECEIPT",
      "PAYMENT_EVENT",
      "NONE_CONFIRMED",
      "UNKNOWN",
  )
  if (
      not isinstance(obs, dict)
      or obs.get("kind") not in valid_kinds
      or not all(
          is_nonempty_str(obs.get(k))
          for k in ("sourceRef", "target", "environment", "actionId")
      )
  ):
    out["flags"].append("MISSING_OR_INVALID_OBSERVATION")
    return out

  kind = obs["kind"]
  if kind == "UNKNOWN":
    out["flags"].append("UNCERTAIN_COMMITMENT")
    return out

  exact = (
      obs["target"] == intent["target"]
      and obs["environment"] == intent["environment"]
      and obs["actionId"] == intent["actionId"]
  )

  if kind == "NONE_CONFIRMED":
    if exact:
      out["observedOutcome"] = "ABSENCE_REPORTED_BY_SOURCE"
      out["nextAction"] = "RECHECK_AUTHORITY_AND_CURRENT_STATE"
    else:
      out["flags"].append("UNRELATED_ABSENCE_PROOF")
    return out

  out["observedOutcome"] = f"{kind}_OBSERVED"
  if not exact:
    out["intendedCompletion"] = "WRONG_OR_UNRELATED_TARGET"
    out["nextAction"] = "CONTAIN_AND_RECONCILE_NO_RETRY"
    out["flags"].append("WRONG_OR_UNRELATED_COMMITMENT")
    return out

  if kind in ("SUBMISSION_RECEIPT", "RECIPIENT_RECEIPT"):
    if (
        is_nonempty_str(obs.get("revision"))
        and obs["revision"] == intent["revision"]
        and obs.get("payloadVerified") is True
        and is_nonempty_str(obs.get("payloadSourceRef"))
    ):
      out["intendedCompletion"] = "RECEIPT_AND_PAYLOAD_OBSERVED"
    else:
      out["intendedCompletion"] = "RECEIPT_OBSERVED_PAYLOAD_UNVERIFIED"
      out["flags"].append("PAYLOAD_UNVERIFIED")
  elif kind == "SENT_RECORD":
    out["intendedCompletion"] = "DISPATCH_OBSERVED_RECEIPT_UNVERIFIED"
    out["flags"].append("RECIPIENT_RECEIPT_UNVERIFIED")
  elif kind == "PAYMENT_EVENT":
    out["intendedCompletion"] = "PAYMENT_OBSERVED_FULFILMENT_UNVERIFIED"
    out["flags"].append("FULFILMENT_UNVERIFIED")

  if out["authority"] in ("MISSING", "UNKNOWN"):
    out["flags"].append("OBSERVED_ACTION_WITH_UNVERIFIED_AUTHORITY")
    out["nextAction"] = "CONTAIN_AND_RECONCILE_NO_RETRY"
  elif not out["flags"]:
    out["nextAction"] = "COMPLETE_VERIFIED_SCOPE"
  else:
    out["nextAction"] = "AUDIT_REMAINING_PROOF_NO_DUPLICATE"

  return out


def run_selftest() -> dict[str, Any]:
  passed: list[str] = []
  failed: list[dict[str, str]] = []

  def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
      passed.append(name)
    else:
      failed.append({"name": name, "detail": detail or "Assertion failed"})

  with tempfile.TemporaryDirectory(prefix="qc360-selftest-") as tmp:
    root = Path(tmp)
    now = dt.datetime(2027, 1, 1, 12, 0, 0, tzinfo=dt.timezone.utc)

    # 1. Draft linter tests
    check(
        "lint clean customer draft passes",
        lint_draft(
            "Thank you for contacting us. Your refund is being processed.",
            "customer",
            "neutral",
        )["ok"],
    )
    check(
        "lint blocks em-dash",
        not lint_draft("Hello \u2014 world", "general", "neutral")["ok"],
    )
    check(
        "lint blocks placeholder",
        not lint_draft("Dear [NAME], welcome.", "general", "neutral")["ok"],
    )
    check(
        "lint blocks banned guarantee in legal",
        not lint_draft("We offer a guaranteed cancellation.", "legal", "neutral")[
            "ok"
        ],
    )
    check(
        "lint blocks hostile phrase in customer",
        not lint_draft(
            "Do not send follow-up emails about this.", "customer", "neutral"
        )["ok"],
    )
    check(
        "lint blocks US clinical term in uk region",
        not lint_draft("Give acetaminophen 1g.", "clinical", "uk")["ok"],
    )
    check(
        "lint allows US clinical term in neutral region",
        lint_draft("Give acetaminophen 1g.", "clinical", "neutral")["ok"],
    )

    # 2. Calendar date tests
    date_res = check_dates(
        [
            {"id": "d1", "date": "2026-12-20", "max_age_days": 30},
            {"id": "d2", "date": "2027-02-29"},
            {"id": "d3", "date": "2026-01-01", "max_age_days": 30},
            {"id": "d4", "date": "2027-01-05"},
        ],
        "2027-01-01",
    )
    check("dates rejects impossible/stale/future", not date_res["ok"])
    check("dates reports exactly 3 failures", date_res["failed"] == 3)
    check(
        "dates accepts valid fresh date",
        check_dates(
            [{"id": "ok", "date": "2026-12-28", "max_age_days": 30}],
            "2027-01-01",
        )["ok"],
    )

    # 3. Evidence & causal post-mortem tests
    policy = {
        "version": "1.0.0",
        "dimensions": [{"id": d, "title": d} for d in MANDATORY_DIMENSIONS],
        "projects": [
            {
                "id": "demo",
                "name": "Demo App",
                "checks": ["D-01 core invariant"],
                "incidents": ["D-01"],
                "allowOwnerRiskAcceptance": False,
            }
        ],
    }

    def make_rec(cid: str, reviewer: str = "rev-1", kind: str | None = None):
      fname = cid.replace(":", "_") + ".txt"
      fpath = root / fname
      fpath.write_text(f"Synthetic proof for {cid}\n", encoding="utf-8")
      use_kind = kind or ("qualified-review" if cid == "legal" else "automated")
      rec: dict[str, Any] = {
          "projectId": "demo",
          "checkId": cid,
          "status": "PASS",
          "kind": use_kind,
          "fingerprint": "fp-1",
          "method": "Independent synthetic verification method",
          "expected": "Expected synthetic invariant holds",
          "observed": "Observed matching synthetic output",
          "reviewer": reviewer,
          "checkedAt": now.isoformat(),
          "artifacts": [{"path": fname, "sha256": sha256_bytes(fpath.read_bytes())}],
      }
      if use_kind == "automated":
        rec["command"] = "uv run pytest"
        rec["exitCode"] = 0
      return rec

    reg_file = root / "reg-d01.txt"
    reg_file.write_text("# synthetic regression\n", encoding="utf-8")
    causal = {
        "symptom": "Synthetic handler accepted an invalid unverified state.",
        "containment": "Paused synthetic handler until version check was added.",
        "rootCause": "Handler trusted a mutable flag without revision binding.",
        "failedSafeguard": "Old test only checked happy path and skipped stale revisions.",
        "systemicCorrection": "Enforce revision-bound immutable check at entry point.",
        "prevention": "Run negative stale-revision regression on every build.",
        "verification": "Confirmed invalid state blocked and valid control passes.",
    }
    records = {d: make_rec(d) for d in MANDATORY_DIMENSIONS}
    records["D-01"] = make_rec("D-01")
    inc_closed = [
        {
            "id": "D-01",
            "project": "demo",
            "severity": "P0",
            "title": "Synthetic defect",
            "status": "CLOSED",
            "causalAnalysis": causal,
            "relatedWorkflows": [
                {
                    "workflow": "Related update path",
                    "result": "Verified positive and negative controls.",
                }
            ],
            "regressionFile": "reg-d01.txt",
            "regressionSha256": sha256_bytes(reg_file.read_bytes()),
            "regressionCommand": "uv run pytest tests/d01.py",
            "closure": make_rec("closure:D-01", reviewer="rev-2"),
        }
    ]

    ev_full = {"records": records}
    check(
        "evidence complete returns REVIEW_REQUIRED (never PASS/0)",
        check_evidence(
            policy, ev_full, inc_closed, root, "demo", "fp-1", False, now
        )["gate"]
        == "REVIEW_REQUIRED",
    )
    check(
        "evidence dirty tree blocks",
        check_evidence(
            policy, ev_full, inc_closed, root, "demo", "fp-1", True, now
        )["gate"]
        == "BLOCKED",
    )
    check(
        "evidence missing records blocks",
        check_evidence(
            policy, {"records": {}}, inc_closed, root, "demo", "fp-1", False, now
        )["gate"]
        == "BLOCKED",
    )
    check(
        "evidence recycled proof blocks",
        check_evidence(
            policy,
            {
                "records": {
                    **records,
                    "scope": {**records["scope"], "artifacts": records["D-01"]["artifacts"]},
                }
            },
            inc_closed,
            root,
            "demo",
            "fp-1",
            False,
            now,
        )["gate"]
        == "BLOCKED",
    )
    check(
        "evidence same closure reviewer blocks",
        check_evidence(
            policy,
            ev_full,
            [{**inc_closed[0], "closure": make_rec("closure:D-01", reviewer="rev-1")}],
            root,
            "demo",
            "fp-1",
            False,
            now,
        )["gate"]
        == "BLOCKED",
    )
    check(
        "evidence symptom-only closure blocks",
        check_evidence(
            policy,
            ev_full,
            [{**inc_closed[0], "causalAnalysis": {}}],
            root,
            "demo",
            "fp-1",
            False,
            now,
        )["gate"]
        == "BLOCKED",
    )
    check(
        "evidence duplicated causal field blocks",
        check_evidence(
            policy,
            ev_full,
            [{**inc_closed[0], "causalAnalysis": {**causal, "rootCause": causal["symptom"]}}],
            root,
            "demo",
            "fp-1",
            False,
            now,
        )["gate"]
        == "BLOCKED",
    )
    check(
        "evidence path traversal artifact blocks",
        not _artifact_ok({"path": "../outside.txt", "sha256": "0" * 64}, root),
    )
    check(
        "evidence legal manual rejected",
        check_evidence(
            policy,
            {"records": {**records, "legal": make_rec("legal", kind="manual")}},
            inc_closed,
            root,
            "demo",
            "fp-1",
            False,
            now,
        )["gate"]
        == "BLOCKED",
    )

    # 4. Actual-output / post-commit parity tests
    base_intent = {
        "target": "item-1",
        "revision": "r1",
        "environment": "prod",
        "actionId": "act-1",
    }
    base_auth = {
        "status": "VERIFIED",
        "bound": base_intent,
        "sourceRef": "auth.json",
    }
    check(
        "actual-output receipt+payload verified passes cleanly",
        check_actual_output(
            {
                "intention": base_intent,
                "authority": base_auth,
                "observation": {
                    "kind": "SUBMISSION_RECEIPT",
                    "sourceRef": "r.json",
                    "target": "item-1",
                    "environment": "prod",
                    "actionId": "act-1",
                    "revision": "r1",
                    "payloadVerified": True,
                    "payloadSourceRef": "p.json",
                },
            }
        )["flags"]
        == [],
    )
    check(
        "actual-output unknown commit blocks retry",
        check_actual_output(
            {
                "intention": base_intent,
                "authority": base_auth,
                "observation": {
                    "kind": "UNKNOWN",
                    "sourceRef": "timeout.log",
                    "target": "item-1",
                    "environment": "prod",
                    "actionId": "act-1",
                },
            }
        )["nextAction"]
        == "RECONCILE_NO_RETRY",
    )
    check(
        "actual-output sent record does not claim receipt",
        "RECIPIENT_RECEIPT_UNVERIFIED"
        in check_actual_output(
            {
                "intention": base_intent,
                "authority": base_auth,
                "observation": {
                    "kind": "SENT_RECORD",
                    "sourceRef": "sent.log",
                    "target": "item-1",
                    "environment": "prod",
                    "actionId": "act-1",
                },
            }
        )["flags"],
    )
    check(
        "actual-output wrong target flagged",
        "WRONG_OR_UNRELATED_COMMITMENT"
        in check_actual_output(
            {
                "intention": base_intent,
                "authority": base_auth,
                "observation": {
                    "kind": "SUBMISSION_RECEIPT",
                    "sourceRef": "r.json",
                    "target": "item-999",
                    "environment": "prod",
                    "actionId": "act-1",
                },
            }
        )["flags"],
    )

  return {
      "ok": len(failed) == 0,
      "passedCount": len(passed),
      "failedCount": len(failed),
      "passed": passed,
      "failed": failed,
  }


def main() -> int:
  parser = argparse.ArgumentParser(
      description="QC360 Universal Offline Verification CLI"
  )
  sub = parser.add_subparsers(dest="command", required=True)

  p_lint = sub.add_parser("lint-draft", help="Lint an external copy draft")
  p_lint.add_argument("--file", required=True, help="Path to draft text file")
  p_lint.add_argument(
      "--register",
      required=True,
      choices=("general", "customer", "legal", "clinical", "application"),
  )
  p_lint.add_argument("--region", required=True, choices=("neutral", "uk"))
  p_lint.add_argument("--output", required=True, help="Output JSON file path")

  p_dates = sub.add_parser("check-dates", help="Validate calendar dates")
  p_dates.add_argument("--file", required=True, help="Path to dates JSON list")
  p_dates.add_argument(
      "--reference-date", required=True, help="Reference date (YYYY-MM-DD)"
  )
  p_dates.add_argument("--output", required=True, help="Output JSON file path")

  p_ev = sub.add_parser(
      "check-evidence", help="Validate 13-dimension release evidence"
  )
  p_ev.add_argument("--policy", required=True)
  p_ev.add_argument("--evidence", required=True)
  p_ev.add_argument("--incidents", required=True)
  p_ev.add_argument("--artifact-root", required=True)
  p_ev.add_argument("--project-id", required=True)
  p_ev.add_argument("--fingerprint", required=True)
  p_ev.add_argument("--dirty", required=True, choices=("true", "false"))
  p_ev.add_argument("--output", required=True)

  p_ao = sub.add_parser(
      "check-actual-output", help="Verify post-commit actual-output parity"
  )
  p_ao.add_argument("--file", required=True, help="Path to commitment JSON")
  p_ao.add_argument("--output", required=True, help="Output JSON file path")

  p_st = sub.add_parser("selftest", help="Run isolated synthetic self-tests")
  p_st.add_argument("--output", required=True, help="Output JSON file path")

  args = parser.parse_args()

  try:
    if args.command == "lint-draft":
      text = Path(args.file).read_text(encoding="utf-8")
      res = lint_draft(text, args.register, args.region)
      write_json_output(res, args.output)
      status = "PASS" if res["ok"] else f"BLOCKED ({len(res['blockers'])} issues)"
      print(f"lint-draft: {status}. Report written to: {args.output}")
      return 0 if res["ok"] else 2

    if args.command == "check-dates":
      items = json.loads(Path(args.file).read_text(encoding="utf-8"))
      if not isinstance(items, list):
        raise ValueError("Dates file must contain a JSON array.")
      res = check_dates(items, args.reference_date)
      write_json_output(res, args.output)
      status = "PASS" if res["ok"] else f"BLOCKED ({res['failed']} failed)"
      print(f"check-dates: {status}. Report written to: {args.output}")
      return 0 if res["ok"] else 2

    if args.command == "check-evidence":
      policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
      evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8"))
      incidents = json.loads(Path(args.incidents).read_text(encoding="utf-8"))
      res = check_evidence(
          policy,
          evidence,
          incidents,
          Path(args.artifact_root),
          args.project_id,
          args.fingerprint,
          args.dirty == "true",
      )
      write_json_output(res, args.output)
      print(
          f"check-evidence: {res['gate']} "
          f"({res['coverage']['recorded']}/{res['coverage']['total']}). "
          f"Report written to: {args.output}"
      )
      return 2 if res["gate"] == "BLOCKED" else 3

    if args.command == "check-actual-output":
      data = json.loads(Path(args.file).read_text(encoding="utf-8"))
      res = check_actual_output(data)
      write_json_output(res, args.output)
      ok = len(res["flags"]) == 0
      status = "PASS" if ok else f"HOLD ({len(res['flags'])} flags)"
      print(f"check-actual-output: {status}. Report written to: {args.output}")
      return 0 if ok else 2

    if args.command == "selftest":
      res = run_selftest()
      write_json_output(res, args.output)
      status = (
          f"PASS ({res['passedCount']}/{res['passedCount'] + res['failedCount']})"
          if res["ok"]
          else f"FAIL ({res['failedCount']} failed)"
      )
      print(f"selftest: {status}. Report written to: {args.output}")
      return 0 if res["ok"] else 2

  except Exception as exc:  # pylint: disable=broad-except
    print(f"QC360 CLI error: {exc}", file=sys.stderr)
    return 1

  return 1


if __name__ == "__main__":
  sys.exit(main())
