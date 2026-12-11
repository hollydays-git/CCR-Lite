import unittest
from ccr_lite.demo import ARCHIVES, decisions, replay, SELECTED
from ccr_lite.lazy_gate import lazy_gate
from ccr_lite.method import decide


class LazyGateTest(unittest.TestCase):
    def test_branches(self):
        for candidate in ('X', 'Y'):
            other = 'Y' if candidate == 'X' else 'X'
            for original in ({'valid': False}, {'valid': True, 'coherent': False, 'answer_canonical': other},
                             {'valid': True, 'coherent': True, 'answer_canonical': candidate},
                             {'valid': True, 'coherent': True, 'answer_canonical': other}):
                for swapped in ({'valid': False}, {'valid': True, 'coherent': False, 'answer_canonical': other},
                                {'valid': True, 'coherent': True, 'answer_canonical': candidate},
                                {'valid': True, 'coherent': True, 'answer_canonical': other}):
                    calls = []
                    def check():
                        calls.append(True)
                        return swapped
                    (answer, _), called = lazy_gate(candidate, original, check)
                    self.assertEqual(answer, decide(candidate, [original, swapped])[0])
                    self.assertEqual(called, bool(calls))

    def test_archived_development(self):
        for name in ARCHIVES:
            second_calls = 0
            records = replay('.', name)
            self.assertEqual(len(records), 300)
            for qid, calls in records.items():
                with self.subTest(model=name, question=qid):
                    baseline = calls['baseline']['parsed']
                    if not baseline['valid']:
                        self.assertEqual(decisions(calls)[SELECTED][0], None)
                        continue
                    candidate = baseline['answer_canonical']
                    (answer, _), used = lazy_gate(candidate, calls['O']['parsed'], lambda: calls['S']['parsed'])
                    self.assertEqual(answer, decisions(calls)[SELECTED][0])
                    second_calls += used
            if 'Llama' in name:
                self.assertEqual(second_calls, 101)
