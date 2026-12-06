# VoiceGuard — Interview Defense Notes

Use this as a study guide, not a script to memorize. Understand each file and run the project yourself.

## 60-second explanation
“I chose Problem 4 because autonomous voice agents can create safety and compliance risk at scale. VoiceGuard is a transcript audit pipeline with a responsive review dashboard. It validates records, runs versioned and explainable policy rules, checks invariants, redacts evidence, and returns structured findings through a CLI and REST API. I focused on correctness, traceability, request bounds, and safe integration boundaries rather than claiming that a few patterns solve semantic safety.”

## Demo order
1. Open `/` and confirm the API status is connected.
2. Click **Run sample suite**. Explain that the safe transcript passes and the intentionally unsafe samples produce findings.
3. Load a safe demo, analyze it, and show the empty-findings result.
4. Change the agent text to `Your password is 123456`, analyze, and show VG001 plus redacted evidence.
5. Show the policy catalog and severity profile.
6. Export the audit JSON and explain policy version, checks, processing time, and finding fields.
7. Open `/docs` and show the same API endpoint used by the UI.

## Execution flow
1. Pydantic validates the request and limits the call size.
2. Invariant detector checks call ID, nonempty call, ordered timestamps, speaker role, and empty agent turn.
3. Policy detector checks the agent turns against enabled rules.
4. Context exclusions handle selected safe refusals and negated action claims.
5. Evidence is redacted before returning.
6. Optional backend-authenticated action events corroborate consequential action claims.
7. Severity policy decides whether the audit is blocking.
8. Dashboard and CLI display the same structured result.

## Key design decisions
- **Regex rules:** deterministic, low latency, explainable; weak on context and paraphrases.
- **Detector interface:** lets new policy or semantic detectors be added without changing aggregation.
- **Policy JSON:** versioned rule selection and blocking severity.
- **Structured findings:** rule ID, severity, category, turn index, evidence, remediation, heuristic strength.
- **Request bounds:** limit turns, transcript characters, metadata, and batch size to avoid unbounded inputs.
- **Trusted action events:** transcript text cannot prove a refund or transfer. Only backend-authenticated events should corroborate.
- **Session history:** browser-only in-memory history; no transcript persistence by the dashboard.

## Metrics and limitations
The 12 synthetic examples are a small regression smoke set, not a representative corpus. Their perfect scores must not be presented as production accuracy. The benchmark is single-process engine timing, not HTTP load or a deployment SLA. Production calibration requires independently labeled transcripts, reviewer adjudication, train/validation/test separation, and drift monitoring.

The current implementation does not process audio, does not use a semantic model, and does not have persistent audit storage or a durable queue. State these limits directly.

## Scale discussion
100,000 calls/day averages about 1.16 calls/second. Average rate alone does not prove peak capacity. At 10×, burst arrival rate, transcript size, storage, and external model latency dominate. Add a durable queue, partition by call ID, bounded stateless workers, idempotent writes, dead-letter handling, append-only policy-versioned audit storage, and autoscaling on queue lag and p95/p99.

## Likely questions

**Why not an LLM for every call?**  
A model can improve semantic coverage but adds cost, latency, nondeterminism, and its own failure modes. Use deterministic high-confidence checks first and a calibrated semantic detector for ambiguous cases.

**How reduce false positives?**  
Context exclusions, policy tuning, labeled regression examples, reviewer adjudication, and transparent findings. Do not silently suppress a finding.

**How reduce false negatives?**  
Expand policy-specific examples, test paraphrases and multilingual cases, add semantic detection, and monitor drift.

**How verify a refund?**  
Correlate the claim with an authenticated transaction event. A transcript is not a ledger.

**What was the AI-assisted bug?**  
The initial assumption that a phrase like “I have refunded” proved completion was incorrect. The fix requires trusted event corroboration. AI-assisted changes were reviewed and regression-tested.

**What would you build next?**  
A representative evaluation corpus and calibrated semantic detector, followed by a durable queue, audit database, and measured burst-load validation.
