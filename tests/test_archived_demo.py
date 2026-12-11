import csv
import json
from pathlib import Path
import unittest

from ccr_lite.demo import LLAMA, QWEN, SELECTED, decisions, questions, replay

ROOT = Path(__file__).resolve().parents[1]


class ArchivedDemo(unittest.TestCase):
    def test_all_development_decisions_in_both_interfaces(self):
        page = (ROOT / 'app/offline/index.html').read_text()
        payload = page.split('const db = ', 1)[1]
        db, _ = json.JSONDecoder().raw_decode(payload)
        qs = questions(ROOT)
        self.assertEqual(len(qs), 300)
        self.assertEqual(set(db['questions']), set(qs))
        for model, folder, column in [
            (QWEN, 'exp_006/five_arm_20261126', 'legacy2'),
            (LLAMA, 't3_1_llama/processed', 'final'),
        ]:
            with (ROOT / 'results' / folder / 'per_question.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), len(qs))
            self.assertEqual({row['id'] for row in rows}, set(qs))
            calls = replay(ROOT, model)
            cases = db['models'][model]['cases']
            self.assertEqual(set(cases), set(qs))
            for row in rows:
                qid = row['id']
                with self.subTest(model=model, question=qid):
                    answers = decisions(calls[qid])
                    choice, reason = answers[SELECTED]
                    self.assertEqual(choice, row[column] or None)
                    self.assertEqual(answers['Baseline'][0], row['baseline'] or None)
                    self.assertEqual(cases[qid]['decisions'][SELECTED], [choice, reason])
                    self.assertEqual(cases[qid]['records'].keys(), calls[qid].keys())
                    if model == LLAMA:
                        self.assertEqual(reason, row['decision'])
                    if not row['baseline']:
                        self.assertEqual(set(calls[qid]), {'baseline'})
