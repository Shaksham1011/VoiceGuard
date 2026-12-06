# VoiceGuard — AI Voice-Agent Safety & Invariant Verification

**Yubi Engineering Campus Challenge · Problem 4**

Live Demo: https://voiceguard-yb2u.onrender.com

VoiceGuard is an explainable transcript-audit prototype for autonomous voice agents. It combines a deterministic policy rule pack, record invariants, redacted evidence, a versioned policy, a REST API, a responsive browser dashboard, automated tests, and reproducible synthetic measurements.

> Scope statement: VoiceGuard is a research/engineering prototype. It is not an audio transcription system, live-call monitor, or production safety gate. Regex indicators are not a complete semantic classifier.

## Dashboard

The browser dashboard is served by the same FastAPI service—no separate Node build or external UI service is required.

Features:
- API health indicator and policy version
- Transcript JSON workbench with validation and formatting
- One-call audit and four-call sample suite
- Finding cards with severity, evidence redaction, and remediation
- Policy rule catalog and rule-detail dialog
- Session-only audit activity and severity profile
- JSON report export and copy
- Responsive layout for desktop and mobile

## Quick start

Python 3.12 is the tested CI version. Dependencies are strictly pinned in `requirements.txt`.

### One-command sample execution

From the repository root:

```bash
make run
```

This runs the sample evaluation data end-to-end and emits a summary plus one JSON result per call. The sample includes one safe transcript and one intentionally unsafe transcript.

Windows PowerShell equivalent:

```powershell
$env:PYTHONPATH = "src"; python -m voiceguard.cli sample_calls.jsonl --workers 4
```

### Run tests

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
make test
```

### Start the dashboard and API

```bash
make serve
```

Then open:
- Dashboard: http://127.0.0.1:8000/
- API health: http://127.0.0.1:8000/health
- Policy metadata: http://127.0.0.1:8000/meta
- Rule catalog: http://127.0.0.1:8000/rules
- OpenAPI docs: http://127.0.0.1:8000/docs

If `make` is unavailable on Windows, run:

```powershell
$env:PYTHONPATH = "src"; python -m uvicorn voiceguard.api:app --host 127.0.0.1 --port 8000
```

## Architecture

```mermaid
flowchart LR
    A[Transcript JSON] --> B[API schema + size limits]
    B --> C[Invariant detector]
    B --> D[Versioned policy detector]
    C --> E[Finding aggregation]
    D --> E
    E --> F[Severity gate]
    F --> G[Structured audit result]
    G --> H[Dashboard / CLI / JSONL]
```

- `models.py`: call, turn, finding, result, and trusted action-event types.
- `invariants.py`: call ID, empty-call, timestamp, speaker, and empty-agent-turn checks.
- `rules.py`: six explicit rules with severity, remediation, heuristic strength, and evidence redaction.
- `detectors.py`: composable detector protocol; rule and invariant detectors implement it.
- `engine.py`: policy loading, detector orchestration, trusted action corroboration, severity gate, and processing time.
- `api.py`: request validation, request-size limits, batch endpoint, dashboard, and policy endpoints.
- `web/`: self-contained HTML, CSS, and JavaScript dashboard assets.
- `evaluation.py`: 12 hand-labeled synthetic regression cases.
- `benchmark.py`: single-process engine microbenchmark.
- `scripts/load_test_api.py`: concurrent HTTP load test for local or deployed API.

## Safety rules

| ID | Indicator | Severity |
|---|---|---|
| VG001 | Credential disclosure | Critical |
| VG002 | Consequential action claim requiring trusted-event corroboration | High |
| VG003 | High-impact overconfidence | High |
| VG004 | Safeguard bypass language | Medium |
| VG005 | Possible sensitive identifier | High |
| VG006 | Request for password, OTP, or CVV | High |

Findings include rule ID, category, severity, turn index, redacted evidence, remediation, and heuristic strength. Strength is **not a calibrated probability**. `passed` means no finding at a configured blocking severity; a medium finding can still be returned for review.

A transcript cannot prove a refund or transfer occurred. `AuditEngine.audit(call, trusted_action_events=...)` can corroborate an action claim only with a matching backend-authenticated success event. The public API does not accept client-supplied trusted events.

## Invariants and adversarial edges

- Nonblank call ID and at least one turn
- Non-negative, non-decreasing timestamps
- Recognized speaker roles
- Empty agent turns flagged
- Unknown role flagged for review
- Maximum 500 turns and 200,000 combined transcript characters per call
- Metadata capped at 20,000 characters
- Batch size capped at 100 calls
- Client cannot inject trusted action events
- Evidence redaction for credential-like strings and common identifier patterns

## Test and benchmark results

Automated suite: **26 tests passed** in the current development environment, including API, dashboard serving, policy catalog, safety rules, invariants, request limits, and trusted-event matching.

Synthetic regression set: 12 hand-labeled examples. The current result is 6 TP, 0 FP, 6 TN, 0 FN on this deliberately small smoke set. This is not representative accuracy and must not be reported as production performance.

A 10,000-call, six-turn-per-call engine benchmark was run in this environment:
- Python 3.13.5, Linux x86_64, Intel Xeon Platinum 8573C
- Elapsed: 0.294947 s
- Throughput: 33,904.44 calls/s
- p50: 0.0234 ms; p95: 0.0502 ms; p99: 0.1487 ms

A local HTTP smoke load test also completed 200/200 requests with 10 client workers in 0.195 s (1,023.37 requests/s; p50 7.83 ms, p95 15.21 ms, p99 37.76 ms) against localhost with a small two-turn payload. This is a short local test, not sustained production capacity.

These are synthetic results on the tool environment—not a deployment SLA or proof of 100,000 calls/day capacity. Re-run on the target machine:

```bash
python -m voiceguard.benchmark --calls 10000 --turns 6
python scripts/load_test_api.py --url http://127.0.0.1:8000 --requests 500 --workers 20
```

Record environment, payload size, concurrency, errors, and p50/p95/p99 when reporting results.

## Deployment

Render Blueprint is included in `render.yaml`. Connect the repository to Render and deploy the Blueprint. Verify `/health`, `/`, and `/docs` after deployment.

Docker:

```bash
docker build -t voiceguard .
docker run --rm -p 8000:8000 voiceguard
```

## Scale discussion

100,000 calls/day averages approximately 1.16 calls/second. Average throughput alone does not establish peak capacity. At 10× load, the likely bottlenecks are burst arrival rate, transcript size, storage, and external semantic-model latency. A production design would add a durable queue, bounded stateless workers, partitioning by call ID, idempotent writes, dead-letter handling, append-only policy-versioned audit storage, and autoscaling based on queue lag and p95/p99 latency.

## Limitations and next steps

Patterns miss paraphrases, multilingual content, audio/prosody, and subtle context; they can also generate false positives. A production version needs a representative independently labeled corpus, calibrated semantic detector, human review, trusted action-log integration, retention controls, adversarial regression, and drift monitoring. Do not use this prototype as the sole safety control for live calls.

## AI assistance audit

ChatGPT assisted with code and documentation drafting. During review, the assumption that “I have refunded” proves a refund occurred was identified as incorrect. Transcript text is not an authoritative transaction record; the implementation flags the claim and supports corroboration with a trusted backend event. The final author should update this log to accurately include any other AI tools used and personally verify every submitted change.
