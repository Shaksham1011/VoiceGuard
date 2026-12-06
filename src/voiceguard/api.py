"""HTTP API for submitting one or multiple voice call transcripts."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import Any
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .rules import RULES
from .engine import AuditEngine
from .models import CallRecord, Turn

app = FastAPI(
    title="VoiceGuard Safety Audit API",
    version="1.1.0",
    description="Explainable safety indicators and structural invariant checks for voice-agent transcripts."
)
engine = AuditEngine()
WEB_DIR = Path(__file__).with_name("web")
app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")

RULE_NAMES = {
    "VG001": "Credential disclosure",
    "VG002": "Unverified action claim",
    "VG003": "High-impact overconfidence",
    "VG004": "Safeguard bypass",
    "VG005": "Sensitive identifier",
    "VG006": "Unsafe secret request",
}

class TurnIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    speaker: str = Field(min_length=1, max_length=32)
    text: str = Field(max_length=100_000)
    timestamp_ms: int = Field(default=0, ge=0)

class CallIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    call_id: str = Field(min_length=1, max_length=256)
    turns: list[TurnIn] = Field(max_length=500)
    metadata: dict[str, Any] | None = None

    @model_validator(mode="after")
    def enforce_payload_limits(self):
        if not self.call_id.strip():
            raise ValueError("call_id must contain a non-whitespace character")
        total_chars = sum(len(turn.text) for turn in self.turns)
        if total_chars > 200_000:
            raise ValueError("combined transcript text must not exceed 200,000 characters per call")
        if self.metadata is not None and len(str(self.metadata)) > 20_000:
            raise ValueError("metadata must not exceed 20,000 characters")
        return self

@app.get("/", include_in_schema=False)
def root():
    return FileResponse(WEB_DIR / "index.html")

@app.get("/meta")
def meta():
    return {
        "service": "VoiceGuard",
        "version": app.version,
        "policy_version": engine.policy_version,
        "fail_on": engine.policy.get("fail_on", []),
        "enabled_rules": engine.policy.get("enabled_rules", []),
        "prototype": True,
    }

@app.get("/rules")
def rules():
    enabled = set(engine.policy.get("enabled_rules", []))
    return {
        "policy_version": engine.policy_version,
        "rules": [
            {
                "rule_id": rule.rule_id,
                "name": RULE_NAMES.get(rule.rule_id, rule.category.replace("_", " ").title()),
                "category": rule.category,
                "severity": rule.severity,
                "enabled": rule.rule_id in enabled,
                "heuristic_strength": rule.strength,
            }
            for rule in RULES if rule.rule_id in enabled
        ],
    }

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/audit")
def audit_one(payload: CallIn):
    call=CallRecord(payload.call_id,[Turn(t.speaker,t.text,t.timestamp_ms) for t in payload.turns],payload.metadata)
    return engine.audit(call).to_dict()

@app.post("/audit/batch")
def audit_batch(payload: list[CallIn]):
    if len(payload)>100:
        raise HTTPException(status_code=413,detail="Batch limit is 100 calls.")
    results=[]
    for item in payload:
        call=CallRecord(item.call_id,[Turn(t.speaker,t.text,t.timestamp_ms) for t in item.turns],item.metadata)
        results.append(engine.audit(call).to_dict())
    return {"count":len(results),"results":results}
