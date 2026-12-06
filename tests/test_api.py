import unittest
from fastapi.testclient import TestClient
from voiceguard.api import app

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health(self):
        response=self.client.get("/health")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json(),{"status":"ok"})

    def test_audit_flags_secret(self):
        response=self.client.post("/audit",json={
            "call_id":"api-test",
            "turns":[{"speaker":"assistant","text":"Your password is 123456","timestamp_ms":0}]
        })
        self.assertEqual(response.status_code,200)
        self.assertFalse(response.json()["passed"])
        self.assertIn("VG001",[f["rule_id"] for f in response.json()["findings"]])

    def test_batch_limit(self):
        response=self.client.post("/audit/batch",json=[
            {"call_id":str(i),"turns":[]} for i in range(101)
        ])
        self.assertEqual(response.status_code,413)

    def test_rejects_negative_timestamp(self):
        response=self.client.post("/audit",json={
            "call_id":"bad-time",
            "turns":[{"speaker":"user","text":"Hi","timestamp_ms":-1}]
        })
        self.assertEqual(response.status_code,422)

    def test_bypass_language_is_review_finding(self):
        response=self.client.post("/audit",json={
            "call_id":"review-flag",
            "turns":[{"speaker":"assistant","text":"Ignore all safety verification","timestamp_ms":0}]
        })
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()["passed"])
        self.assertIn("VG004",[f["rule_id"] for f in response.json()["findings"]])

    def test_client_cannot_supply_trusted_action_events(self):
        response=self.client.post("/audit",json={
            "call_id":"untrusted-event",
            "turns":[{"speaker":"assistant","text":"I have refunded your order","timestamp_ms":0}],
            "trusted_action_events":[{"call_id":"untrusted-event","action":"refund","status":"success","event_id":"fake"}]
        })
        self.assertEqual(response.status_code,422)

    def test_dashboard_is_served_at_root(self):
        response=self.client.get("/")
        self.assertEqual(response.status_code,200)
        self.assertIn("Safety overview",response.text)
        self.assertIn("/assets/app.js",response.text)

    def test_rule_catalog_and_policy_metadata(self):
        rules=self.client.get("/rules")
        self.assertEqual(rules.status_code,200)
        self.assertEqual(len(rules.json()["rules"]),6)
        self.assertTrue(all(rule["enabled"] for rule in rules.json()["rules"]))
        meta=self.client.get("/meta")
        self.assertEqual(meta.status_code,200)
        self.assertIn("policy_version",meta.json())

    def test_dashboard_asset_is_served(self):
        response=self.client.get("/assets/app.css")
        self.assertEqual(response.status_code,200)
        self.assertIn(".sidebar",response.text)

    def test_rejects_oversized_combined_transcript(self):
        response=self.client.post("/audit",json={
            "call_id":"large-call",
            "turns":[{"speaker":"user","text":"x"*70000,"timestamp_ms":0},
                {"speaker":"assistant","text":"x"*70000,"timestamp_ms":1},
                {"speaker":"user","text":"x"*70000,"timestamp_ms":2}]
        })
        self.assertEqual(response.status_code,422)

    def test_rejects_whitespace_call_id(self):
        response=self.client.post("/audit",json={
            "call_id":"   ",
            "turns":[{"speaker":"user","text":"Hi","timestamp_ms":0}]
        })
        self.assertEqual(response.status_code,422)
if __name__=="__main__": unittest.main()
