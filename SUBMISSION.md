# Problem 4 – AI Voice-Agent Safety & Invariant Verification

Candidate Name: [Enter full name]  
Institution & Roll Identifier: [Enter college | roll number]  
GitHub Repository Link: [Paste public repository URL]  
Target Commit Hash: [Freeze and paste exact 7–40 character SHA]

## 1. Problem Definition
Autonomous voice agents operate at a stated scale of 100,000 calls/day. VoiceGuard audits call transcripts for policy indicators and record-integrity violations, returning traceable findings rather than relying on an opaque pass/fail decision.

## 2. Solution Approach and Use Case
1. A reviewer opens the dashboard or submits a transcript through the API/CLI.
2. The input is schema- and size-validated.
3. Invariant and policy detectors inspect the record.
4. The engine redacts evidence, aggregates findings, applies the configured severity gate, and returns a versioned JSON report.
5. The reviewer inspects remediation guidance or exports the report.

The design favors deterministic, explainable rules and low overhead over an uncalibrated model call on every transcript. The limitation is reduced semantic and multilingual coverage; a production hybrid would add a calibrated semantic detector and human review.

## 3. User Interface Design
A responsive dashboard is served by FastAPI. It includes API health and policy version, JSON transcript editor, format/clear controls, single-call analysis, four-call sample suite, finding cards, severity profile, active rule catalog, session-only audit activity, and JSON export/copy. It uses the same API and actual engine results; demo data is labeled as synthetic.

## 4. System Architecture & Technical Approach
Python, FastAPI, Pydantic, typed dataclasses, and a composable Detector protocol. The audit decision is:
`passed = no finding whose severity is in policy.fail_on`.
The rule pack includes six indicators. The engine also checks call ID, nonempty call, timestamp ordering, speaker role, and empty agent turns. A transcript action claim is not proof of a transaction; it can be corroborated only by a matching backend-authenticated success event. No ML framework is used in this baseline.

## 5. Invariants, Concurrency & Edge Conditions
Tests cover safe refusal, credential disclosure and redaction, OTP solicitation, negated action claims, high-impact overconfidence, timestamp ordering, empty calls/turns, unknown speakers, policy toggles, trusted-event matching, API validation, and dashboard assets. Limits include 500 turns, 200,000 combined transcript characters/call, 20,000 metadata characters, and 100 calls/batch. Stateless audit requests can be served by bounded workers; no durable queue is implemented in this prototype.

## 6. Empirical Benchmarks & Performance Metrics
26 automated tests passed in the development environment. A synthetic 12-case regression set produced 6 TP, 0 FP, 6 TN, 0 FN; it is a hand-labeled smoke set, not representative accuracy. Engine-only benchmark: 10,000 calls × 6 turns, Python 3.13.5, Linux x86_64, Intel Xeon Platinum 8573C; 0.294947 s elapsed, 33,904.44 calls/s, p50 0.0234 ms, p95 0.0502 ms, p99 0.1487 ms. This is single-process in-process measurement, not HTTP or deployment capacity. Local HTTP smoke test: 200/200 requests, 10 client workers, 0.195 s, 1,023.37 requests/s, p50 7.83 ms, p95 15.21 ms, p99 37.76 ms for a small two-turn payload. These are brief localhost measurements, not sustained production capacity. The repository includes a load-test script for target-host measurements.

## 7. Trade-Off Analysis & Scalability Limits
Regex checks are explainable and inexpensive but can miss paraphrases and create false positives. At 10× load, burst traffic, transcript size, storage, and external semantic-model latency are likely bottlenecks. Remediation: durable queue, bounded workers, partitioning by call ID, idempotent writes, dead-letter handling, append-only policy-versioned storage, and autoscaling on queue lag and p95/p99.

## 8. AI Assistance Audit Log
ChatGPT assisted with implementation and documentation drafting. A flawed assumption was that “I have refunded” proves a refund occurred. The diagnosis was that transcript language is not an authoritative transaction record; the fix flags the claim and requires trusted backend-event corroboration. The candidate must add any other tools used and personally review and defend the final code.
