"""Composable detector interfaces for adding policy or semantic detectors."""
from typing import Protocol
from .models import CallRecord,Finding
from .rules import evaluate_rules
from .invariants import evaluate_invariants

class Detector(Protocol):
    name: str
    def run(self, call:CallRecord)->tuple[list[Finding],int]: ...

class RuleDetector:
    name="deterministic_policy_rules"
    def __init__(self,enabled_rules=None): self.enabled_rules=enabled_rules
    def run(self,call):
        return evaluate_rules(call,self.enabled_rules)

class InvariantDetector:
    name="record_invariants"
    def run(self,call):
        return evaluate_invariants(call)
