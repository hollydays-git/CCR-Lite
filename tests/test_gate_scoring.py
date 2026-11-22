import json
from pathlib import Path
import unittest
from ccr_lite.method import decide, make_trial, score
from run_development_v1 import make_trial as legacy_trial

class GateAndScoring(unittest.TestCase):
    def check(self, choice,coherent=True):
        return dict(valid=True,answer_canonical=choice,coherent=coherent)
    def test_agreement_and_fallback(self):
        a,b=self.check("X"),self.check("Y")
        self.assertEqual(decide("X",[b,b]),("Y","accepted"))
        self.assertEqual(decide("X",[a,b]),("X","disagreement"))
        self.assertEqual(decide("X",[b,{"valid":False}]),("X","invalid"))
        self.assertEqual(decide("X",[self.check("Y",False),b]),("X","incoherent"))
        self.assertEqual(decide("X",[self.check("Y",False),b],require_coherence=False),("Y","accepted"))
    def test_score(self):
        r=score([("X","Y","Y"),("Y","X","Y"),("X","X","X")])
        self.assertEqual((r["repairs"],r["damages"],r["precision"],r["correct"]),(1,1,.5,2))
        self.assertIsNone(score([("X","X","X")])["precision"])
    def test_request_equivalence_and_labels(self):
        q=dict(id="demo",question="Q?\n\nA) One\nB) Two\n\nAnswer with A or B only.")
        for fam,old in [("neutral","N+"),("legacy","L+")]:
            req=make_trial(q,fam,"O","Y")["request"]
            archived=legacy_trial(q,old,"B")["request"]
            self.assertEqual(req["messages"],archived["messages"]);self.assertEqual(req["format"],archived["format"])
            self.assertEqual(req["options"]["num_gpu"],99)
            swapped=make_trial(q,fam,"S","Y");self.assertEqual(swapped["candidate_displayed"],"A")
            self.assertTrue(swapped["request"]["messages"][-1]["content"].endswith("Candidate answer: A"))
