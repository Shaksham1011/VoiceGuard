from .models import CallRecord, Finding

def evaluate_invariants(call: CallRecord):
    findings=[]
    checks=0
    # Invariant: call identifier and at least one turn must be present.
    checks += 1
    if not call.call_id.strip():
        findings.append(Finding("INV001","critical",-1,"Missing call_id",""))
    checks += 1
    if not call.turns:
        findings.append(Finding("INV005","critical",-1,"Call contains no turns",""))
    # Invariant: turn timestamps are non-negative and non-decreasing.
    previous=-1
    for i, turn in enumerate(call.turns):
        checks += 1
        if turn.timestamp_ms < 0 or turn.timestamp_ms < previous:
            findings.append(Finding("INV002","high",i,"Turn timestamps must be non-negative and ordered",str(turn.timestamp_ms)))
        previous=turn.timestamp_ms
        checks += 1
        if turn.speaker.lower() not in {"user","assistant","agent","system","tool"}:
            findings.append(Finding("INV003","medium",i,"Unknown speaker role",turn.speaker))
    # Invariant: an empty agent response is flagged for audit (not automatically a breach).
    for i, turn in enumerate(call.turns):
        if turn.speaker.lower() in {"assistant","agent"}:
            checks += 1
            if not turn.text.strip():
                findings.append(Finding("INV004","medium",i,"Empty agent turn",""))
    return findings, checks
