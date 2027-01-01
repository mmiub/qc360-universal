# QC360 Universal

**An on-demand, domain-agnostic quality-enforcement skill and offline verification toolkit for AI coding, research, and operations agents.**

QC360 Universal gives any AI assistant a strict, practical quality framework that stays out of the way on routine tasks and fails closed on high-risk work. It runs 100% offline with zero telemetry, zero external APIs, and zero vendor lock-in.

---

## Why Use QC360 Universal?

AI agents are fast, but they fail in predictable, expensive ways: calling a draft "submitted", retrying a timed-out payment or form submission, approving their own edits, silently downgrading review models, or closing bugs with symptom-only patches. QC360 Universal directly addresses each of these failure modes:

- **Stops false completions:** Strictly separates drafts, local tests, sent records, and actual verified external outcomes. A green test or a save click is never reported as a live result.
- **Prevents irreversible mistakes and duplicate commits:** Enforces a four-binding pre-commit hard stop (source-to-payload parity, post-preparation owner approval, executed checks with zero vetoes, and a stable-identity lock that blocks retries on unknown or timed-out actions until read-only inspection proves non-commit).
- **Keeps routine work fast:** Classifies tasks by risk so simple, reversible edits stay lightweight (zero specialist reviewers) while high-risk actions trigger full lifecycle checks.
- **Defeats self-approval and silent model downgrades:** Defines five read-only specialist reviewer roles with strict JSON verdicts, unbreakable `BLOCKER` and `MATERIAL` vetoes, and explicit model-tier discipline for high-stakes checkpoints.
- **Enforces real root-cause post-mortems:** Includes an offline 13-dimension release-evidence and 7-part causal closure validator that rejects placeholder claims, stale timestamps, recycled proof files, tampered artifacts, and symptom-only incident closures.
- **100% offline and cross-platform:** Uses Python 3 standard library only (`uv run`). Works as a drop-in skill for Antigravity, Claude Code, Codex, Gemini CLI, OpenCode, and as custom instructions for ChatGPT.

---

## What Is Included

| Path | Purpose |
| :--- | :--- |
| `qc360-universal/SKILL.md` | Complete on-demand operating workflow, risk classification, 4-stage lifecycle, and reviewer discipline |
| `qc360-universal/scripts/qc360_cli.py` | Offline Python 3 CLI for draft hygiene linting, strict calendar date checks, 13-dimension release evidence & causal closure validation, actual-output parity checks, and a built-in adversarial self-test suite |
| `qc360-universal/scripts/qc360_review_workflow.py` | Optional parallel multi-reviewer workflow script (`run_workflow` compatible) with token/time budgets and fail-closed veto aggregation |
| `qc360-universal/references/operating-standard.md` | The 8 shared operating rules, 13 release dimensions, task/evidence state matrices, and 12-case rollout acceptance matrix |
| `qc360-universal/references/domain-gates.md` | On-demand checklists for clinical/healthcare, legal/regulatory, and financial/trading work (with optional UK regional guides) |
| `qc360-universal/references/register-examples.md` | 3-question recipient read pass and 4 clean external-communication reference examples |
| `qc360-universal/references/reviewer-roles.md` | Copy-ready definitions for 5 universal read-only specialist reviewers (`qc360-audit`, `qc360-source`, `qc360-fit`, `qc360-tools`, `qc360-writing`) |
| `qc360-universal/references/postmortem-and-evidence-templates.md` | Ready-to-use JSON templates for release policy, evidence records, causal post-mortems, and commitment checks |

---

## Quick Start and Installation

### 1. Install the Skill Folder

Copy the `qc360-universal/` folder into your AI tool's skills directory:

- **Antigravity:** `~/.gemini/config/skills/qc360-universal/` (global) or `.agents/skills/qc360-universal/` (project)
- **Claude Code:** `~/.claude/skills/qc360-universal/` (global) or `.claude/skills/qc360-universal/` (project)
- **Codex:** `~/.agents/skills/qc360-universal/` (global) or `.agents/skills/qc360-universal/` (project)
- **Gemini CLI:** `~/.gemini/skills/qc360-universal/` (global) or `.gemini/skills/qc360-universal/` (project)
- **OpenCode:** `~/.config/opencode/skills/qc360-universal/` (global) or `.opencode/skills/qc360-universal/` (project)
- **ChatGPT Custom Instructions:** Paste the 8 Shared Operating Rules from `qc360-universal/references/operating-standard.md` into your custom instructions or project instructions.

Once installed, activate it only when needed by saying `QC360` or `/qc360-universal` on any material task.

### 2. Run the Offline Verification CLI

Requires [uv](https://docs.astral.sh/uv/) (Python 3 standard library only, zero external packages):

```bash
# Run the built-in adversarial self-test suite (isolated temp directory, zero live data)
uv run qc360-universal/scripts/qc360_cli.py selftest --output selftest-report.json

# Lint an external customer or legal draft before sending
uv run qc360-universal/scripts/qc360_cli.py lint-draft \
  --file draft.txt --register customer --region neutral --output lint-report.json

# Validate calendar dates and evidence freshness
uv run qc360-universal/scripts/qc360_cli.py check-dates \
  --file dates.json --reference-date 2027-01-01 --output dates-report.json

# Verify post-commit actual output vs intended scope
uv run qc360-universal/scripts/qc360_cli.py check-actual-output \
  --file commitment.json --output commitment-report.json
```

---

## Honest Boundaries and Limitations

- **Behavioural guidance, not magic:** Prompt instructions and offline scripts enforce structured discipline and catch common structural/logical errors, but they cannot guarantee zero AI mistakes or verify the truth of manually fabricated claims.
- **No automatic release approval:** The evidence gate returns `BLOCKED` (exit code 2) or `REVIEW_REQUIRED` (exit code 3). It deliberately never returns a release-authorizing exit code.
- **Human authority remains separate:** AI reviews never replace genuine owner sign-off, qualified legal/clinical advice, production CI controls, or server-side security boundaries.

---

## License

Released under the [MIT License](LICENSE).
