---
name: qc360-universal
description: >-
  On-demand, domain-agnostic quality-enforcement skill for AI-assisted work.
  Activate ONLY when explicitly invoked ("QC360", "/qc360-universal", "run
  QC360"). Enforces proportionate risk checks, 3-horizon context verification,
  fail-closed pre-commit hard stops, 13-dimension release-evidence and causal
  post-mortem validation, generic read-only specialist reviewer workflows, and
  offline deterministic draft, date, and actual-output checks.
---

# QC360 Universal (On-Demand Quality Enforcement System)

## Overview

QC360 Universal is a domain-agnostic, owner-agnostic quality-enforcement system for any technical, operational, business, clinical, legal, or financial task when explicitly invoked.

### Hard Activation and Safety Boundaries
- **On-demand ONLY:** Activate strictly when the user explicitly invokes QC360. Never run automatically on ordinary tasks, passive mentions, or when the user opts out.
- **Sticky across pauses and blockers:** Once invoked on a scoped task, keep QC360 active across every step, pause, blocker resolution, and resumed turn until verified completion or explicit cancellation. On long multi-turn tasks, record a 3-line checkpoint (`[QC360:ACTIVE scope=<target> mode=<mode>]`) in the session scratch directory so context compaction does not drop it. Deactivate automatically when the scoped task ends.
- **Strict scope, privacy, and secret isolation:** Never load or leak personal profiles, private accounts, or data from one client/project into another. Unknown or ambiguous scope, target, or authority defaults strictly to isolated read-only preparation with zero inherited access. Never search for, print, log, or disclose credentials or secrets; store sanitised evidence only.
- **Honest boundary:** Prompt rules and local scripts enforce structured rigour, never 100% error elimination or autonomous release approval. External portals, manual truth, and human sign-off remain separate.

## Dependencies

- **`uv`:** Required to run the offline Python 3 standard-library CLI (`scripts/qc360_cli.py`).
- **`run-workflow` (optional):** Used by `scripts/qc360_review_workflow.py` when running 1 to 3 read-only specialist reviewers in parallel on material tasks.

## Quick Start

1. Explicitly invoke QC360 on a scoped task (for example: `"Apply QC360 while preparing this release"`).
2. Classify risk (routine reversible vs material/high-risk) and follow the numbered workflow below.
3. Run deterministic offline checks via `uv run`:

```bash
uv run scripts/qc360_cli.py selftest --output selftest.json
uv run scripts/qc360_cli.py lint-draft --file draft.txt --register customer --region neutral --output lint.json
```

## Utility Scripts

All CLI commands use Python 3 standard library only, write structured JSON to `--output`, print a concise status line to stdout, and use strict exit codes (`0` pass, `1` error/usage, `2` `BLOCKED` or hold, `3` `REVIEW_REQUIRED`).

### `scripts/qc360_cli.py`
- **`lint-draft`**: Deterministic external-copy hygiene checker.
  - Required args: `--file <path> --register <general|customer|legal|clinical|application> --region <neutral|uk> --output <path>`
  - Blocks empty drafts, em-dashes, unfilled placeholders, banned guarantees (`legal`/`customer`), hostile phrasing (`customer`), and US clinical naming/units when `--register clinical --region uk`.
- **`check-dates`**: Strict real-calendar date and freshness validator.
  - Required args: `--file <dates.json> --reference-date <YYYY-MM-DD> --output <path>`
  - Rejects impossible calendar dates (for example `2027-02-29` or `2027-04-31`), silent rollovers, future dates, and stale evidence exceeding `max_age_days`.
- **`check-evidence`**: Universal 13-dimension release-evidence and 7-part causal post-mortem gate.
  - Required args: `--policy <path> --evidence <path> --incidents <path> --artifact-root <dir> --project-id <id> --fingerprint <str> --dirty <true|false> --output <path>`
  - Returns exit `2` (`BLOCKED`) on any gap, dirty tree, stale/reused/tampered proof, or incomplete causal closure; returns exit `3` (`REVIEW_REQUIRED`) when complete. Never exits `0` as release approval.
- **`check-actual-output`**: Post-commit and actual-output parity checker.
  - Required args: `--file <commitment.json> --output <path>`
  - Strictly separates `SENT_RECORD`, `RECIPIENT_RECEIPT`, `SUBMISSION_RECEIPT`, `PAYMENT_EVENT`, `NONE_CONFIRMED`, and `UNKNOWN`, blocking retries on uncertain commits (`RECONCILE_NO_RETRY`).
- **`selftest`**: Runs the built-in adversarial synthetic test suite in an isolated temporary directory.
  - Required args: `--output <path>`

### `scripts/qc360_review_workflow.py` (Optional)
- Ready-to-run `run_workflow` script that dispatches 1 to 3 read-only specialist reviewers (`audit`, `source`, `fit`, `tools`, `writing`) in parallel under a token/time budget, enforces strict JSON verdict schemas, and fails closed on any `FAIL`, `UNVERIFIED`, `BLOCKER`, or `MATERIAL` finding.

## Workflow

### 1. Identify Reason, Mode, and 3-Horizon Context
1. **State the objective:** Confirm exact target, account/project, revision, acceptance criteria, and the specific risk to prevent.
2. **Select active mode(s):**
   - **Enforce-While-Working:** Guard every phase through verified final outcome.
   - **Thought-Challenge:** Stress-test goals, assumptions, trade-offs, and alternatives before committing effort or spend.
   - **Retrospective Audit:** Independently verify finished outputs against original sources and real external readback. Label evidence strictly (`VERIFIED`, `UNVERIFIED`, `CONTRADICTORY`, `STALE`, `NOT_APPLICABLE`). Never backdate approvals or re-run irreversible actions during an audit.
   - **Causal Post-Mortem:** Diagnose symptom, containment, root cause, failed safeguard, systemic correction, prevention, positive + negative verification, related workflows, and residual gap. Keep incidents `OPEN` until current-revision proof and distinct closure review pass.
3. **Run targeted 3-horizon context and anti-drift check:**
   - Check current files/runtime state, relevant prior baselines/incidents, and latest directives/external conditions.
   - Identify the single canonical master source and verify downstream copies, manifests, templates, and caches. Flag lagging or conflicting copies as `STALE` or `CONTRADICTORY` and block their use until reconciled.

### 2. Classify Risk (Fail Closed) and Enforce the 4-Stage Lifecycle
Treat work as **material/high-risk** whenever it touches personal/private data, accounts/permissions/security, money/billing, external messages/submissions, customer journeys, releases/deployments, clinical/legal/financial/eligibility conclusions, decision-critical maths/dates/counts, irreversible actions, or prior failure areas. If in doubt, classify as material/high-risk. **Routine reversible** work (strictly local, easily undone, zero external/privacy/financial impact) needs only a focused source-to-output check plus deterministic checks for exact numbers/dates.

For material/high-risk work, enforce all four stages:
1. **Before starting:** Challenge assumptions and scope. Read full raw authoritative sources verbatim whenever eligibility, contracts, policies, or clinical/legal rules matter. Preserve all existing project gates; never incur unapproved spend.
2. **During execution:** Verify input completeness against all supplied source items before computing or submitting. Run deterministic local checks (`qc360_cli.py`) for dates, counts, calculations, and hashes. Fail closed on invalid values. Test positive, negative, and boundary cases using isolated synthetic fixtures or approved staging only. Any edit invalidates prior checks on the affected part.
3. **Pre-commit hard stop:** Before any external, irreversible, paid, data-deleting, publishing, or permission/security action, verify all four bindings on the exact final payload:
   - **100% source-to-payload parity:** Every required field, recipient, attachment, date, and substantive claim matches current authoritative sources.
   - **Post-prep, tamper-clean owner approval:** Explicit owner approval granted after final preparation and inspection of this exact payload. Any post-approval edit voids prior approval.
   - **Executed checks with zero vetoes:** All applicable gates, deterministic checks, and required reviews actually ran on this exact final revision with zero unresolved `BLOCKER`/`MATERIAL` defects.
   - **No prior `UNKNOWN`/`PENDING` commit:** Bind duplicate-sensitive actions to a stable operation identity (target/account/entity, not draft revision). If a commit freezes, times out, or returns an ambiguous result, mark it `UNKNOWN`/`PENDING` and hard-block all retries and alternative-route attempts until read-only inspection of the external destination proves non-commit.
4. **Post-action verification:** Strictly separate work done, evidence verified, external action sent/submitted, and real external outcome. Verify genuine external readback. Unreadable/403/404 sources are `UNVERIFIED`/`BLOCKED`, never proof of absence. On failure, hold only the affected step, preserve valid progress, and continue safe independent work.

### 3. Lean Specialist Reviewers, Model Floor, and Veto Discipline
- **Single accountable executor:** The main agent owns execution, commands, readbacks, and authorised edits.
- **Selective read-only review:** Use 0 reviewers on routine reversible work; use 1 to 3 targeted read-only reviewers (`references/reviewer-roles.md`) matching the exact risk on material work.
- **Model-floor rule:** Never silently downgrade material QC360 reviewers to a weak/low-tier model via inheritance. Explicitly select a strong model tier for material checkpoints and report the tier used.
- **Independence and unbreakable vetoes:** Supply reviewers with exact raw sources, deterministic outputs, and the exact final artefact (never a laundered summary). Reviewers must never approve their own material authorship. `BLOCKER` and `MATERIAL` defects are unbreakable vetoes; only `OPTIONAL` items are non-blocking. Two review rounds is a loop-control default, never an auto-pass; unresolved blockers stay `BLOCKED` and escalate to the user.

### 4. External Copy Checks and On-Demand Domain Gates
- **External copy (skip on pure code/internal technical work):** Run `uv run scripts/qc360_cli.py lint-draft` first, fix every blocker, and optionally apply the 3-question recipient read pass in `references/register-examples.md`.
- **Domain checklists:** For clinical/healthcare, legal/regulatory, or financial/trading tasks, load only the matching section of `references/domain-gates.md` and verify live primary sources at action time.

### 5. Honest Reporting and Stopping Rule
- **Stop immediately** once acceptance criteria pass with real proof, or once a genuine blocker/decision fork is isolated.
- **Report clearly:** Lead with the verified outcome, real risks or unverified limits, and exact personal action needed. For material work, include a compact evidence summary (target/revision, verified vs missing scope, checks/reviewers actually run, real proof, task/evidence states, and a short delta lesson only if a real defect occurred). See `references/operating-standard.md` for full status definitions.

## Rate Limiting

All scripts in `qc360-universal` run 100% offline using the Python 3 standard library and make zero external API calls. If you extend this skill with any external API wrapper in the future, enforce documented provider rate limits (defaulting to 1 request per second if undocumented) with monotonic timing and exponential backoff on HTTP 429/5xx responses.

## Common Mistakes

1. **Treating drafts, save clicks, or passing tests as live completion:** Always verify genuine external readback matching exact target, revision, and timestamp.
2. **Retrying timed-out irreversible actions:** Never retry or switch routes after an ambiguous/timed-out commit until read-only destination inspection proves non-commit.
3. **Downgrading reviewer blockers or allowing self-approval:** Never dismiss a `BLOCKER`, `MATERIAL`, `FAIL`, or `UNVERIFIED` verdict as cosmetic, and never let an author approve their own material output.
4. **Recycling one generic proof artifact across release dimensions:** Every release check requires its own fresh, hash-verified, unique evidence artifact bound to the exact revision fingerprint.
5. **Relying on summaries for material clauses:** Always read full raw authoritative sources verbatim when eligibility, legal, clinical, or financial rules apply.
