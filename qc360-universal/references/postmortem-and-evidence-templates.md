# QC360 Universal Evidence, Policy, and Post-Mortem Templates

Copy and adapt these generic JSON templates for `uv run scripts/qc360_cli.py check-evidence` and `check-actual-output`. Store sanitised evidence only; never include credentials, secrets, or private customer records.

---

## 1. `policy.json` (13 Mandatory Dimensions + Project Config)

```json
{
  "version": "1.0.0",
  "dimensions": [
    { "id": "scope", "title": "Requirements & scope", "criterion": "Verify acceptance criteria, source facts, boundaries, and exclusions." },
    { "id": "facts", "title": "Data & provenance", "criterion": "Verify source, dates, identifiers, conflicts, missing facts, and deduplication." },
    { "id": "logic", "title": "Business rules", "criterion": "Positive, negative, and boundary tests against actual entry points." },
    { "id": "state", "title": "State & authorization", "criterion": "Test transitions, roles, approvals, no bypass, and immutable evidence." },
    { "id": "security", "title": "Security & privacy", "criterion": "Isolation, least privilege, secret handling, retention, deletion, and redaction." },
    { "id": "failure", "title": "Failure & recovery", "criterion": "Timeouts, duplicate/replayed events, partial failure, retries, and rollback." },
    { "id": "integrations", "title": "Integrations & side effects", "criterion": "Mocked failures, staging success, reconciliation, no unauthorised live actions." },
    { "id": "ux", "title": "Human-eye & accessibility", "criterion": "Actual screens on mobile/desktop, keyboard, empty/loading/error states, truthful copy." },
    { "id": "legal", "title": "Legal & commercial", "criterion": "Qualified review where required; exact terms, consent, pricing, and refunds." },
    { "id": "quality", "title": "Code & tests", "criterion": "Syntax, lint, types, build, test suites, independent regressions, and negative cases." },
    { "id": "release", "title": "Release & reproducibility", "criterion": "Clean revision, dependency lock, migrations, staging evidence, version, and rollback." },
    { "id": "ops", "title": "Operations & monitoring", "criterion": "Alerts, performance, resource budget, backup/restore, ownership, and incident follow-up." },
    { "id": "postmortem", "title": "Post-mortem & learning", "criterion": "Root cause, impacted scope, containment, corrected regression, independently verified closure." }
  ],
  "projects": [
    {
      "id": "example-app",
      "name": "Example Application",
      "checks": [
        "EX-01 checkout requires explicit version-bound approval before payment"
      ],
      "incidents": [
        "EX-01"
      ],
      "allowOwnerRiskAcceptance": false
    }
  ]
}
```

---

## 2. `evidence.json` (Per-Check Revision-Bound Proof)

```json
{
  "records": {
    "scope": {
      "projectId": "example-app",
      "checkId": "scope",
      "status": "PASS",
      "kind": "manual",
      "fingerprint": "REPLACE_WITH_EXACT_REVISION_FINGERPRINT",
      "method": "Compared release checklist against signed requirements document",
      "expected": "All mandatory scope items accounted for with explicit exclusions",
      "observed": "All 6 scope requirements matched revision abc1234 with 0 omissions",
      "reviewer": "reviewer-a",
      "checkedAt": "2027-01-01T12:00:00Z",
      "artifacts": [
        {
          "path": "scope-proof.txt",
          "sha256": "REPLACE_WITH_64_CHAR_HEX_SHA256"
        }
      ]
    },
    "legal": {
      "projectId": "example-app",
      "checkId": "legal",
      "status": "PASS",
      "kind": "qualified-review",
      "fingerprint": "REPLACE_WITH_EXACT_REVISION_FINGERPRINT",
      "method": "Independent qualified legal counsel review of terms and privacy notice",
      "expected": "Terms and consent wording comply with applicable statutory rules",
      "observed": "Counsel signed off revision abc1234 with no open legal blockers",
      "reviewer": "external-counsel",
      "checkedAt": "2027-01-01T12:00:00Z",
      "artifacts": [
        {
          "path": "legal-signoff.txt",
          "sha256": "REPLACE_WITH_64_CHAR_HEX_SHA256"
        }
      ]
    }
  }
}
```

---

## 3. `incidents.json` (7-Part Causal Post-Mortem and Distinct Closure)

```json
[
  {
    "id": "EX-01",
    "project": "example-app",
    "severity": "P0",
    "title": "Checkout accepted stale draft approval after price edit",
    "status": "CLOSED",
    "causalAnalysis": {
      "symptom": "Checkout endpoint accepted payment using an outdated approval flag after cart totals changed.",
      "containment": "Paused live checkout route and held pending orders until version binding was enforced.",
      "rootCause": "Server handler checked boolean approved status without verifying payload revision hash.",
      "failedSafeguard": "Previous unit tests only checked happy-path approval and omitted post-edit invalidation.",
      "systemicCorrection": "Bind every approval token to the exact payload revision hash at the server entry point.",
      "prevention": "Automated negative regression test rejects stale-revision approvals on every build.",
      "verification": "Confirmed stale-revision request fails with 409 while matching-revision control succeeds."
    },
    "relatedWorkflows": [
      {
        "workflow": "Order amendment endpoint",
        "result": "Verified amendment clears prior approval token and requires fresh confirmation."
      }
    ],
    "regressionFile": "regression-ex01.txt",
    "regressionSha256": "REPLACE_WITH_64_CHAR_HEX_SHA256",
    "regressionCommand": "uv run pytest tests/test_checkout_approval.py",
    "closure": {
      "projectId": "example-app",
      "checkId": "closure:EX-01",
      "status": "PASS",
      "kind": "automated",
      "fingerprint": "REPLACE_WITH_EXACT_REVISION_FINGERPRINT",
      "method": "Independent closure verification of causal chain and regression suite",
      "expected": "Negative and positive controls pass on clean target revision",
      "observed": "Suite exited 0 with both stale-approval rejection and valid control verified",
      "reviewer": "independent-closure-reviewer",
      "checkedAt": "2027-01-01T12:30:00Z",
      "command": "uv run pytest tests/test_checkout_approval.py",
      "exitCode": 0,
      "artifacts": [
        {
          "path": "closure-ex01-proof.txt",
          "sha256": "REPLACE_WITH_64_CHAR_HEX_SHA256"
        }
      ]
    }
  }
]
```

---

## 4. `commitment.json` (Post-Commit Actual-Output Parity Check)

```json
{
  "intention": {
    "target": "order-1042",
    "revision": "rev-7",
    "environment": "production",
    "actionId": "submit-invoice-1042"
  },
  "authority": {
    "status": "VERIFIED",
    "bound": {
      "target": "order-1042",
      "revision": "rev-7",
      "environment": "production",
      "actionId": "submit-invoice-1042"
    },
    "sourceRef": "approval-log-2027-01-01.json"
  },
  "observation": {
    "kind": "SUBMISSION_RECEIPT",
    "sourceRef": "portal-readback-1042.json",
    "target": "order-1042",
    "environment": "production",
    "actionId": "submit-invoice-1042",
    "revision": "rev-7",
    "payloadVerified": true,
    "payloadSourceRef": "portal-rendered-payload-1042.json"
  }
}
```
