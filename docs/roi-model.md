# Business Case / ROI Model

A prototype only matters if it moves a business metric. This is the back-of-the-
envelope model an SE would walk a buyer through. **All numbers are illustrative
inputs** — the point is the structure and the levers, which you'd recalibrate
with the customer's real data in a discovery/ROI workshop.

## Levers the solution pulls

| Lever | Mechanism | Primary metric |
|-------|-----------|----------------|
| **Containment / deflection** | Agent fully resolves order-status & stock queries without a human | % contacts automated |
| **Average handle time (AHT)** | For escalations, context + summary handed to the human | seconds/contact |
| **24/7 + multilingual coverage** | One graph serves all hours and languages | CSAT, abandonment |
| **Consistency** | Same flows everywhere → fewer errors/re-contacts | first-contact resolution |

## Worked example (illustrative)

Assumptions:

| Input | Value |
|-------|-------|
| Annual contact volume | 5,000,000 |
| Share that is order-status / stock / product Q&A | 45% (2,250,000) |
| Containment on that automatable slice | 60% |
| Fully-loaded cost per human-handled contact | $5.50 |
| AHT reduction on escalated contacts (context handoff) | 20% |

Calculation:

- Contacts automated = 2,250,000 × 60% = **1,350,000**
- Direct deflection savings = 1,350,000 × $5.50 = **$7.43M / yr**
- Escalated automatable contacts = 900,000; AHT savings ≈ 900,000 × $5.50 × 20%
  = **$0.99M / yr**
- **Indicative gross annual benefit ≈ $8.4M** (before platform + integration
  cost), plus non-cash gains: 24/7 coverage, faster answers, higher CSAT, and
  reduced agent burnout on repetitive tickets.

## Sensitivity

The model is dominated by two inputs: **automatable share** and **containment
rate**. In a POV you instrument both directly:

- Automatable share → from contact-reason tagging / conversation intelligence.
- Containment → measured live in the POV, not assumed.

This is why the prototype logs the `handoff_trail` and which agent resolved each
turn — those signals become the containment numerator in a real deployment.

## What I'd measure in a POV

1. **Containment rate** by intent.
2. **CSAT / deflection satisfaction** for automated vs. human-handled.
3. **AHT delta** on escalated contacts (with vs. without context handoff).
4. **Language coverage** — resolution parity across top languages.
5. **Escalation precision** — did we hand off to humans at the right moments?

## Cost side (to keep it honest)

Benefits net against: platform/licensing, LLM inference (managed via small+large
model routing), integration build (OMS/CRM/telephony), and ongoing tuning/eval.
A credible business case shows payback period and net benefit, not just gross
savings — that's the conversation an ROI workshop is built to have.
