"""Synthetic provenance and regression checks; no Ollama or held-out access."""
import argparse
import copy
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import run_exp005_kernel43 as k
import run_development_v1 as r
import analyze_development_v1 as a
from test_development_v1 import Fake, fake_pre, PROJECT


class KernelTransition(unittest.TestCase):
    def setUp(self):
        self.pre = fake_pre()
        self.pre['hardware']['platform'] = k.OLD_PLATFORM
        self.before = r.fingerprint(self.pre)
        self.after = copy.deepcopy(self.before)
        self.after['platform'] = k.NEW_PLATFORM

    def test_exact_transition_and_no_normalization(self):
        before, after = copy.deepcopy(self.before), copy.deepcopy(self.after)
        k.validate_transition(before, after)
        self.assertEqual(before, self.before)
        self.assertEqual(after, self.after)

    def test_other_runtime_changes_are_rejected(self):
        for field in self.before:
            with self.subTest(field=field):
                changed = copy.deepcopy(self.after)
                changed[field] = 'different'
                with self.assertRaises(ValueError):
                    k.validate_transition(self.before, changed)
        for platform in (k.OLD_PLATFORM, k.NEW_PLATFORM.replace('-43-', '-44-')):
            with self.assertRaises(ValueError):
                k.validate_transition(self.before, dict(self.after, platform=platform))
        with self.assertRaises(ValueError):
            k.validate_transition(self.before, dict(self.after, unknown_setting=True))
        with self.assertRaises(ValueError):
            k.validate_transition(self.after, self.before)
        changed = copy.deepcopy(self.after)
        del changed['environment']
        with self.assertRaises(ValueError):
            k.validate_transition(self.before, changed)


class AmendedArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.fixture.cleanup)
        cls.project = Path(cls.fixture.name) / 'fixture'
        data = cls.project / 'data/truthfulqa_split_v1'
        data.mkdir(parents=True)
        for name in ('development.json', 'manifest.json'):
            shutil.copyfile(PROJECT / 'data/truthfulqa_split_v1' / name, data / name)
        shutil.copytree(PROJECT / 'experiments/development_protocol_v1',
                        cls.project / 'experiments/development_protocol_v1')
        cls.old = fake_pre()
        cls.old['hardware']['platform'] = k.OLD_PLATFORM
        cls.new = copy.deepcopy(cls.old)
        cls.new['hardware']['platform'] = k.NEW_PLATFORM
        q, schedules, hashes = r.load_inputs(cls.project)
        paths = {}
        for stage in ('base', 'exp004'):
            args = argparse.Namespace(stage=stage, project=cls.project,
                baseline_run=paths.get('base'), exp004_run=None,
                run_id='dev_v1_002', resume=False, host='fake://no-network',
                environment_note='Synthetic fixture; no model inference')
            directory, plan = r.prepare_run(args, q, schedules, hashes, cls.old)
            client = Fake()
            records = r.collect(plan, directory, client)
            r.finish_run(directory, plan, records, stage, client)
            paths[stage] = directory
        cls.pins = {stage: {name: r.sha(directory / name) for name in ('seal.json', 'COMPLETED.json')}
                    for stage, directory in paths.items()}

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name) / 'project'
        shutil.copytree(self.project, self.work)
        # v1 stores dependency paths as provenance; keep the fixture alive throughout.
        patcher = patch.dict(k.PREREQUISITE_SHA, self.pins, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.args = argparse.Namespace(resume=False, host='fake://no-network',
            environment_note='Synthetic fixture; no model inference')

    def test_offline_context_uses_exact_v1_plan_and_no_heldout(self):
        original_open = Path.open
        def guarded_open(path, *args, **kwargs):
            self.assertNotEqual(path.name, 'held_out.json')
            return original_open(path, *args, **kwargs)
        with patch.object(Path, 'open', guarded_open), \
                patch.object(r.Ollama, 'raw', side_effect=AssertionError('No network')):
            ctx = k.context(self.work)
        q, schedules, _ = r.load_inputs(self.work)
        self.assertEqual(ctx['plan'], r.plan_for('exp005', q, schedules, ctx['candidates']))
        self.assertEqual(len(ctx['plan']), 1203)
        self.assertFalse((self.work / 'results/exp_005').exists())

    def test_new_run_preserves_actual_runtime_and_strict_resume(self):
        ctx = k.context(self.work)
        directory, plan = k.prepare_run(self.args, ctx, self.new)
        _, meta = k.audit_archive(directory)
        self.assertEqual(meta['runtime_fingerprint']['platform'], k.NEW_PLATFORM)
        self.assertEqual(meta['source_sha256'], k.V1_SHA)
        self.assertEqual(r.sha(directory / k.AMENDMENT), k.AMENDMENT_SHA)
        with self.assertRaises(FileExistsError):
            k.prepare_run(self.args, ctx, self.new)
        self.args.resume = True
        # One warm-up completed before interruption; resumption must not repeat it.
        r.collect(plan[:1], directory, Fake())
        k.prepare_run(self.args, ctx, self.new)
        client = Fake()
        records = r.collect(plan, directory, client, resume=True)
        self.assertEqual(client.calls, [t['request_json'] for t in plan[1:]])
        r.finish_run(directory, plan, records, 'exp005', client)
        with self.assertRaisesRegex(ValueError, 'already complete'):
            k.prepare_run(self.args, ctx, self.new)

    def test_changed_runtime_source_note_or_sealed_files_cannot_resume(self):
        ctx = k.context(self.work)
        directory, _ = k.prepare_run(self.args, ctx, self.new)
        self.args.resume = True
        changed = copy.deepcopy(self.new)
        changed['show']['template'] = 'different'
        with self.assertRaisesRegex(ValueError, 'beyond the authorized kernel'):
            k.prepare_run(self.args, ctx, changed)
        self.args.environment_note = 'changed note'
        with self.assertRaisesRegex(ValueError, 'environment note differs'):
            k.prepare_run(self.args, ctx, self.new)
        self.args.environment_note = 'Synthetic fixture; no model inference'
        original_sha = r.sha
        def changed_entrypoint(path):
            return 'different' if Path(path).resolve() == Path(k.__file__).resolve() else original_sha(path)
        with patch.object(r, 'sha', side_effect=changed_entrypoint):
            with self.assertRaisesRegex(ValueError, 'Entrypoint changed'):
                k.prepare_run(self.args, ctx, self.new)
        with (directory / k.AMENDMENT).open('a') as f:
            f.write('changed')
        with self.assertRaisesRegex(ValueError, 'Archive input changed'):
            k.audit_archive(directory)

    def test_wrong_prerequisite_is_rejected(self):
        with patch.dict(k.PREREQUISITE_SHA['base'], {'seal.json': 'wrong'}):
            with self.assertRaisesRegex(ValueError, 'Unexpected dev_v1_002 prerequisite'):
                k.context(self.work)

    def test_complete_amended_analysis_retains_caveat(self):
        ctx = k.context(self.work)
        directory, plan = k.prepare_run(self.args, ctx, self.new)
        client = Fake(invalid={10})
        records = r.collect(plan, directory, client)
        r.finish_run(directory, plan, records, 'exp005', client)
        output = self.work / 'analysis'
        estimate = a.estimate
        # Bootstrap mathematics and production replicate count have separate v1 tests.
        with patch.object(a, 'estimate', side_effect=lambda v, g, replicates=10000: estimate(v, g, 20)):
            summary = a.analyze(directory, 'exp005', output, ctx['exp004'])
        self.assertEqual(summary['cohorts']['all']['n'], 300)
        self.assertEqual(summary['cohorts']['all']['factorial']['complete_n'], 299)
        self.assertEqual(summary['runtime_amendment'], k.amendment_record())
        self.assertIn('across_stage_descriptive', summary)
        self.assertIn('across-kernel', (output / 'analysis.md').read_text())
        self.assertIn(k.NEW_PLATFORM, (output / 'analysis.md').read_text())


if __name__ == '__main__':
    unittest.main(verbosity=2)
