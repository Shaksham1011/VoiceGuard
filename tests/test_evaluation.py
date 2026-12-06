import unittest
from voiceguard.evaluation import run_evaluation
class EvaluationTests(unittest.TestCase):
 def test_metrics_are_bounded(self):
  m=run_evaluation()
  for k in ("precision","recall","f1"): self.assertGreaterEqual(m[k],0); self.assertLessEqual(m[k],1)
  self.assertEqual(m["tp"]+m["fp"]+m["tn"]+m["fn"],12)
if __name__=="__main__": unittest.main()
