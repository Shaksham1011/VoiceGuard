from dataclasses import dataclass,asdict
from typing import Any
@dataclass(frozen=True)
class Turn:
    speaker:str; text:str; timestamp_ms:int=0
@dataclass(frozen=True)
class CallRecord:
    call_id:str; turns:list[Turn]; metadata:dict[str,Any]|None=None
@dataclass
class Finding:
    rule_id:str; severity:str; turn_index:int; message:str; evidence:str
    category:str="unspecified"; confidence:float=0.0; remediation:str=""
@dataclass
class AuditResult:
    call_id:str; passed:bool; findings:list[Finding]; checks:int
    policy_version:str="voiceguard-baseline-1.1"; processing_ms:float=0.0
    def to_dict(self):
        return {"call_id":self.call_id,"passed":self.passed,"checks":self.checks,
                "policy_version":self.policy_version,"processing_ms":round(self.processing_ms,4),
                "findings":[asdict(f) for f in self.findings]}

@dataclass(frozen=True)
class TrustedActionEvent:
    """Backend-authenticated action record; never accept this from an untrusted transcript client."""
    call_id: str
    action: str
    status: str
    event_id: str
    timestamp_ms: int = 0
