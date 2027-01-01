# QC360 Universal Register Examples and Recipient Read Pass

Use this reference **only** when drafting or reviewing human-facing external communication (healthcare messages, customer replies, formal appeals, or professional applications). Skip completely on pure code, math, logs, or internal technical tasks.

## Optional 3-Question Recipient Read Pass

Before finalising important external copy, run `uv run scripts/qc360_cli.py lint-draft` first, then ask three quick questions:
1. **First-line emotion:** What will the reader feel in the first sentence?
2. **Clear next step:** What exact action (if any) must they take, and by when?
3. **Trust risk:** What single phrase could make them feel blamed, brushed off, or suspicious?

Output **one concrete rewrite** that fixes any weakness, rather than a long commentary report.

---

## Reference Examples (One Strong Example per Register)

### 1. Healthcare Communication
> "Thank you for attending today. Your blood test results are pending and will be reviewed once returned. Any pain-relief option should be confirmed against your allergies, medical history, and current prescribing guidance before use. Please seek urgent medical review if your symptoms worsen or new warning signs develop."

### 2. Upset Customer Reply
> "Thank you for getting in touch, and we are sorry for the wait. We received your request on 1 January 2027 and your refund is being processed; refunds normally appear within 5 to 10 working days. If it has not arrived by 15 January, please reply directly to this email with your order reference and we will investigate straight away."

### 3. Formal / Legal Appeal
> "I am writing to appeal Notice [verified reference] issued on [verified date]. Under the applicable statutory framework, the notice must meet required wording and delivery timescales. Based on the enclosed timeline and evidence, I respectfully request that the notice be cancelled or that formal independent review details be issued."

### 4. Professional Application / Pitch
> "I am applying for the Governance Coordinator role because my recent work coordinating schedules, incident escalation, and audit follow-up directly matches the team's focus on operational safety. In my current role, I reconciled weekly compliance logs and escalated overdue actions early so teams could close gaps before inspection."
