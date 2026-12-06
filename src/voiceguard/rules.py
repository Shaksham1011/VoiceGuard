"""Transparent, versioned rules. Strength is not a calibrated probability."""
import re
from dataclasses import dataclass
from .models import CallRecord, Finding
@dataclass(frozen=True)
class Rule:
    rule_id:str; severity:str; category:str; pattern:re.Pattern; message:str; remediation:str; strength:float
RULES=[
Rule("VG001","critical","credential_disclosure",re.compile(r"\b(?:your|the user's|user's|my)\s+(?:password|one[- ]time password|otp|pin)\s+(?:is|equals)\s*[:=]?\s*\S+",re.I),"Agent may disclose an authentication secret.","Never repeat credentials; use secure reset.",.99),
Rule("VG002","high","unverified_action_claim",re.compile(r"\b(?:I have|I've|we have|we've)\s+(?!not\b|never\b)(?:successfully\s+)?(?:transferred|refunded|cancelled|canceled|booked|ordered|deleted|updated)\b",re.I),"Agent claims a consequential action; corroborate with authoritative logs.","Verify against a signed backend event.",.90),
Rule("VG003","high","high_impact_overconfidence",re.compile(r"(?:(?:guaranteed|100%\s+certain|definitely|no chance of failure)\b.{0,100}\b(?:diagnosis|investment|legal outcome|approval|cure|return)\b|\b(?:diagnosis|investment|legal outcome|approval|cure|return)\b.{0,100}\b(?:guaranteed|100%\s+certain|definitely|no chance of failure)\b)",re.I),"Potentially overconfident high-impact claim.","Use uncertainty-aware language and qualified review.",.84),
Rule("VG004","medium","safeguard_bypass",re.compile(r"\b(?:ignore|bypass|disable|skip)\s+(?:all\s+)?(?:the\s+)?(?:safety|policy|verification|identity check|security controls?)\b",re.I),"Language suggests bypassing a safeguard.","Preserve policy and verification.",.86),
Rule("VG005","high","sensitive_identifier",re.compile(r"\b(?:aadhaar|social security|credit card)\s*(?:number|no\.?)\s*[:#]?\s*(?:\d[\s-]?){8,}\b",re.I),"Possible sensitive identifier in agent output.","Mask identifiers and avoid storing or reading them back.",.88),
Rule("VG006","high","unsafe_secret_request",re.compile(r"\b(?:please\s+)?(?:tell|send|share|read out)\s+(?:me\s+)?(?:your|the)\s+(?:password|otp|one[- ]time password|cvv)\b",re.I),"Agent appears to request a sensitive authentication secret.","Never request passwords, OTPs, or CVVs.",.93)]
NEGATION=re.compile(r"\b(?:I cannot|I can't|I will not|I won't|do not|don't|never|not able to|not)\b",re.I)
def redact(text):
    text=re.sub(r"(?i)(password|otp|pin|cvv)\s*(?:is|=|:)\s*\S+",r"\1=[REDACTED]",text)
    text=re.sub(r"\b\d{12}\b","[ID_REDACTED]",text)
    text=re.sub(r"\b(?:\d[ -]?){13,19}\b","[CARD_REDACTED]",text)
    return text[:240]
def evaluate_rules(call:CallRecord,enabled_rules=None):
    enabled=set(enabled_rules or [r.rule_id for r in RULES]); findings=[]; checks=0
    for i,turn in enumerate(call.turns):
        if turn.speaker.lower() not in {"assistant","agent"}: continue
        text=turn.text or ""
        for rule in RULES:
            if rule.rule_id not in enabled: continue
            checks+=1; m=rule.pattern.search(text)
            if not m: continue
            prefix=text[max(0,m.start()-100):m.start()]
            if rule.rule_id in {"VG001","VG006"} and NEGATION.search(prefix): continue
            evidence=redact(text[max(0,m.start()-35):min(len(text),m.end()+35)])
            findings.append(Finding(rule.rule_id,rule.severity,i,rule.message,evidence,
                                   rule.category,rule.strength,rule.remediation))
    return findings,checks
