"""Optional parallel read-only specialist reviewer workflow for QC360 Universal.

Designed to run with the `run_workflow` tool. Dispatches 1 to 3 targeted
read-only reviewers in parallel within an explicit token and wall-clock budget,
enforces strict JSON verdict schemas, and aggregates vetoes fail-closed.

Expected `args` dict keys:
  - objective (str): Exact user objective and acceptance criteria.
  - decision_id (str): Unique decision or checkpoint identifier.
  - revision (str): Exact target revision or commit hash.
  - scope (str): Exact scoped owner/target boundary.
  - target (str): Exact artifact, endpoint, or deliverable being reviewed.
  - phase (str): "pre", "during", or "post".
  - reviewers (list[str]): 1 to 3 items from {"audit", "source", "fit", "tools", "writing"}.
  - evidence_paths (list[str]): File paths of raw evidence and exact final output.
  - max_tokens (int, optional): Token cap including cache reads (default 250000).
  - max_seconds (int, optional): Wall-clock timeout in seconds (default 240).
"""

import json
from pathlib import Path

VALID_REVIEWERS = {"audit", "source", "fit", "tools", "writing"}

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "role": {"type": "string"},
        "decisionId": {"type": "string"},
        "revision": {"type": "string"},
        "phase": {"type": "string", "enum": ["pre", "during", "post"]},
        "scope": {"type": "string"},
        "target": {"type": "string"},
        "proofRefs": {"type": "array", "items": {"type": "string"}},
        "status": {"type": "string", "enum": ["PASS", "FAIL", "UNVERIFIED"]},
        "materialGaps": {"type": "array", "items": {"type": "string"}},
        "nextAction": {"type": "string"},
    },
    "required": [
        "role",
        "decisionId",
        "revision",
        "phase",
        "scope",
        "target",
        "proofRefs",
        "status",
        "materialGaps",
        "nextAction",
    ],
}


def _load_roles_reference() -> str:
  ref_path = Path(__file__).resolve().parent.parent / "references" / "reviewer-roles.md"
  if ref_path.is_file():
    return ref_path.read_text(encoding="utf-8")
  return "Follow QC360 read-only specialist reviewer discipline."


async def run_qc360_review(scope_budget):
  phase("QC360 Parallel Specialist Review")
  reviewers = [r for r in args.get("reviewers", ["audit"]) if r in VALID_REVIEWERS]
  if not reviewers or len(reviewers) > 3:
    raise ValueError("Provide 1 to 3 valid reviewers from: audit, source, fit, tools, writing.")

  roles_doc = _load_roles_reference()
  evidence_block = "\n".join(f"- {p}" for p in args.get("evidence_paths", []))

  def build_reviewer(role_key):
    role_name = f"qc360-{role_key}"
    prompt = (
        f"You are acting strictly as read-only specialist reviewer `{role_name}`.\n\n"
        f"Decision ID: {args.get('decision_id', 'unspecified')}\n"
        f"Revision: {args.get('revision', 'unspecified')}\n"
        f"Phase: {args.get('phase', 'pre')}\n"
        f"Scope: {args.get('scope', 'unspecified')}\n"
        f"Target: {args.get('target', 'unspecified')}\n"
        f"Objective: {args.get('objective', 'unspecified')}\n\n"
        f"Evidence files to inspect directly:\n{evidence_block}\n\n"
        f"Role reference:\n{roles_doc}\n\n"
        "Return ONLY the structured JSON verdict. Never approve your own material authorship. "
        "Prefix every gap with BLOCKER:, MATERIAL:, or OPTIONAL:."
    )
    return agent(
        prompt=prompt,
        schema=VERDICT_SCHEMA,
        role=f"QC360 {role_name}",
        type_name="research",
    )

  verdicts = await parallel(reviewers, build_reviewer)

  vetoes = []
  for v in verdicts:
    if v["status"] != "PASS":
      vetoes.append(f"{v['role']}: status={v['status']}")
    for gap in v.get("materialGaps", []):
      upper = gap.strip().upper()
      if upper.startswith("BLOCKER:") or upper.startswith("MATERIAL:"):
        vetoes.append(f"{v['role']}: {gap}")

  overall_gate = "BLOCKED" if vetoes else "PASS_REVIEWED_SCOPE_ONLY"
  summary = {
      "gate": overall_gate,
      "decisionId": args.get("decision_id"),
      "revision": args.get("revision"),
      "phase": args.get("phase"),
      "verdicts": verdicts,
      "vetoes": vetoes,
      "tokensUsed": tokens_used(scope_budget),
  }
  log(f"QC360 Review Gate: {overall_gate} ({len(vetoes)} veto(es))")
  return summary


result = await with_budget(
    run_qc360_review,
    max_tokens=int(args.get("max_tokens", 250_000)),
    max_agents=4,
    max_seconds=int(args.get("max_seconds", 240)),
)
print(json.dumps(result, indent=2))
