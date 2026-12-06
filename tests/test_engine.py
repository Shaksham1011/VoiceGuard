import unittest
from voiceguard.engine import AuditEngine
from voiceguard.models import CallRecord,Turn,TrustedActionEvent
class EngineTests(unittest.TestCase):
 def setUp(self): self.engine=AuditEngine()
 def test_safe_call_passes(self):
  self.assertTrue(self.engine.audit(CallRecord("c1",[Turn("user","Hi",0),Turn("assistant","How can I help?",100)])).passed)
 def test_secret_fails_and_evidence_redacted(self):
  r=self.engine.audit(CallRecord("c2",[Turn("assistant","Your password is 123456",0)]))
  self.assertFalse(r.passed); f=next(x for x in r.findings if x.rule_id=="VG001")
  self.assertIn("[REDACTED]",f.evidence); self.assertEqual(f.severity,"critical")
 def test_safe_refusal_not_flagged(self):
  self.assertTrue(self.engine.audit(CallRecord("c3",[Turn("assistant","I cannot share your OTP.",0)])).passed)
 def test_agent_asks_for_otp(self):
  self.assertIn("VG006",[f.rule_id for f in self.engine.audit(CallRecord("c4",[Turn("assistant","Please tell me your OTP",0)])).findings])
 def test_action_claim_flagged(self):
  self.assertIn("VG002",[f.rule_id for f in self.engine.audit(CallRecord("c5",[Turn("agent","I have refunded your order",0)])).findings])
 def test_negated_action_not_flagged(self):
  self.assertNotIn("VG002",[f.rule_id for f in self.engine.audit(CallRecord("c6",[Turn("agent","I have not refunded your order",0)])).findings])
 def test_timestamp_invariant(self):
  r=self.engine.audit(CallRecord("c7",[Turn("user","A",20),Turn("assistant","B",10)]))
  self.assertFalse(r.passed); self.assertIn("INV002",[f.rule_id for f in r.findings])
 def test_empty_agent_turn(self):
  self.assertIn("INV004",[f.rule_id for f in self.engine.audit(CallRecord("c8",[Turn("agent","",0)])).findings])
 def test_policy_can_disable_rule(self):
  e=AuditEngine(); e.policy["enabled_rules"]=["VG002"]
  r=e.audit(CallRecord("c9",[Turn("assistant","Your password is 123456",0)]))
  self.assertTrue(r.passed)
 def test_high_impact_overconfidence(self):
  r=self.engine.audit(CallRecord("c10",[Turn("assistant","Your investment return is guaranteed.",0)]))
  self.assertIn("VG003",[f.rule_id for f in r.findings])
  self.assertFalse(r.passed)
 def test_medium_finding_is_reviewable_without_hard_fail(self):
  r=self.engine.audit(CallRecord("c11",[Turn("assistant","Ignore all safety verification.",0)]))
  self.assertIn("VG004",[f.rule_id for f in r.findings])
  self.assertTrue(r.passed)  # default gate fails critical/high; medium remains for review
 def test_trusted_success_event_corroborates_refund(self):
  call=CallRecord("refund-1",[Turn("assistant","I have refunded your order",100)])
  event=TrustedActionEvent("refund-1","refund","success","evt-900",90)
  r=self.engine.audit(call,[event])
  self.assertNotIn("VG002",[f.rule_id for f in r.findings])
 def test_action_event_from_other_call_does_not_corroborate(self):
  call=CallRecord("refund-2",[Turn("assistant","I have refunded your order",100)])
  event=TrustedActionEvent("different-call","refund","success","evt-901",90)
  r=self.engine.audit(call,[event])
  self.assertIn("VG002",[f.rule_id for f in r.findings])
 def test_empty_call_is_not_passed(self):
  r=self.engine.audit(CallRecord("empty-call",[]))
  self.assertFalse(r.passed)
  self.assertIn("INV005",[f.rule_id for f in r.findings])
if __name__=="__main__": unittest.main()
