from dataclasses import dataclass,field
import json,time,re
from pathlib import Path
from .models import CallRecord,AuditResult,TrustedActionEvent
from .detectors import RuleDetector,InvariantDetector,Detector
DEFAULT_POLICY={"policy_version":"voiceguard-baseline-1.1","fail_on":["critical","high"],
"enabled_rules":["VG001","VG002","VG003","VG004","VG005","VG006"]}
ACTION_MAP={"transferred":"transfer","refunded":"refund","cancelled":"cancel","canceled":"cancel",
"booked":"booking","ordered":"order","deleted":"delete","updated":"update"}
@dataclass
class AuditEngine:
    critical_fail:bool=True; high_fail:bool=True; policy_path:str|None=None
    policy:dict=field(init=False); detectors:list[Detector]=field(init=False)
    def __post_init__(self):
        self.policy=dict(DEFAULT_POLICY)
        default_path=Path(__file__).with_name("policy.json")
        chosen=Path(self.policy_path) if self.policy_path else default_path
        if chosen.exists():
            with open(chosen,encoding="utf-8") as f: self.policy.update(json.load(f))
        self.policy_version=str(self.policy.get("policy_version",DEFAULT_POLICY["policy_version"]))
        self.detectors=[InvariantDetector(),RuleDetector(self.policy.get("enabled_rules"))]
    def _corroborate_action_claims(self,call,findings,events):
        """Clear VG002 only when a trusted success event matches call/action and has an event ID."""
        if not events: return findings
        kept=[]
        for finding in findings:
            if finding.rule_id!="VG002":
                kept.append(finding); continue
            turn_text=call.turns[finding.turn_index].text if 0<=finding.turn_index<len(call.turns) else ""
            match=re.search(r"\b(transferred|refunded|cancelled|canceled|booked|ordered|deleted|updated)\b",turn_text,re.I)
            action=ACTION_MAP.get(match.group(1).lower()) if match else None
            verified=any(
                e.call_id==call.call_id and e.action.lower()==action and
                e.status.lower()=="success" and bool(e.event_id.strip())
                for e in events
            )
            if not verified: kept.append(finding)
        return kept
    def audit(self,call:CallRecord,trusted_action_events:list[TrustedActionEvent]|None=None)->AuditResult:
        start=time.perf_counter(); findings=[]; checks=0
        for detector in self.detectors:
            if isinstance(detector,RuleDetector):
                detector.enabled_rules=self.policy.get("enabled_rules")
            found,count=detector.run(call); findings.extend(found); checks+=count
        findings=self._corroborate_action_claims(call,findings,trusted_action_events)
        fail=set(self.policy.get("fail_on",[]))
        if not self.critical_fail: fail.discard("critical")
        if not self.high_fail: fail.discard("high")
        passed=not any(f.severity in fail for f in findings)
        return AuditResult(call.call_id,passed,findings,checks,self.policy_version,
                           (time.perf_counter()-start)*1000)
