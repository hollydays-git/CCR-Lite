"""Prospective, narrowly scoped kernel amendment for EXP-005; v1 stays frozen."""
import argparse
import copy
import fcntl
import json
from pathlib import Path

import run_development_v1 as v1

RUN_ID = 'dev_v1_002_kernel43'
AMENDMENT = 'AMENDMENT_2026-11-17_KERNEL.md'
AMENDMENT_SHA = 'd7aabc3ac36cc7e424aa2ea5dc39759775714f0d410bd0303950229c9835d37f'
V1_SHA = '23ca9402d7f0f84105234ad3ad3b077e638b20b6e5a816aeaccaf3f8387c6464'
OLD_PLATFORM = 'Linux-7.0.0-42-generic-x86_64-with-glibc2.39'
NEW_PLATFORM = 'Linux-7.0.0-43-generic-x86_64-with-glibc2.39'
PREREQUISITE_SHA = {
    'base': {
        'seal.json': '790d9b1a24b5cd7f0a8efd86e55e67c2fb797b270a35a66a13b197c9bf9470f9',
        'COMPLETED.json': '06cea1d7fb3f19cf2ce58433cd668cbcf0e2a8e05bd45438c01571cf620d5d34',
    },
    'exp004': {
        'seal.json': '8a1c273b2da4513db30fa89e6cd2d80a3ed8f08d2368539575a3bbf359f03b3f',
        'COMPLETED.json': '4b29aa50fc3aa3540f1450bb38d90b19070584332a0b5234b1a9dbce713c15d6',
    },
}
ANALYSIS_NOTE = (
    'EXP-005 uses kernel 43 and frozen baseline candidates from kernel 42. '
    'Its label/position contrasts are within-run. O versus EXP-004 L+ is an '
    'across-kernel descriptive comparison, not same-runtime repeatability or '
    'an isolated kernel/method effect. Cross-stage timing is not an isolated '
    'method comparison. Energy was not measured.'
)


def amendment_record():
    return dict(id='EXP005-kernel43-2026-11-17', document=AMENDMENT,
                sha256=AMENDMENT_SHA, platform_before=OLD_PLATFORM,
                platform_after=NEW_PLATFORM, interpretation=ANALYSIS_NOTE)


def validate_transition(before, after):
    """Accept exactly one known change; do not alter either fingerprint."""
    v1.require(before.get('platform') == OLD_PLATFORM, 'Unexpected prerequisite platform')
    v1.require(after.get('platform') == NEW_PLATFORM, 'Only kernel 7.0.0-43 is authorized')
    expected = copy.deepcopy(before)
    expected['platform'] = NEW_PLATFORM
    differences = sorted(k for k in set(expected) | set(after)
                         if k not in expected or k not in after or expected[k] != after[k])
    v1.require(not differences, 'Runtime differs beyond the authorized kernel: ' + ', '.join(differences))


def prerequisites(baseline, exp004, questions, hashes):
    dependencies = {}
    for stage, directory in [('base', baseline), ('exp004', exp004)]:
        for name, digest in PREREQUISITE_SHA[stage].items():
            path = directory / name
            v1.require(v1.sha(path) == digest, 'Unexpected dev_v1_002 prerequisite: ' + str(path))
            dependencies[str(path.resolve())] = digest
    candidates, base_meta = v1.frozen_candidates(baseline, questions)
    _, previous, _ = v1.completed_records(exp004, 'exp004')
    for meta in (base_meta, previous):
        v1.require(meta['source_sha256'] == V1_SHA, 'Prerequisite runner differs')
        v1.require(meta['input_hashes'] == hashes, 'Prerequisite inputs differ')
    v1.require(base_meta['runtime_fingerprint'] == previous['runtime_fingerprint'],
               'Prerequisite runtimes differ')
    saved_questions = {q['id']: q for q in v1.read_json(baseline / 'development_snapshot.json')}
    v1.require(saved_questions == questions, 'Development snapshot differs')
    candidate_sha = v1.sha(baseline / 'candidates.json')
    v1.require(previous['candidate_sha256'] == candidate_sha, 'EXP-004 used different candidates')
    dependencies[str((baseline / 'candidates.json').resolve())] = candidate_sha
    return candidates, base_meta, dependencies


def context(project):
    v1.require(v1.sha(v1.__file__) == V1_SHA, 'Frozen v1 helper changed')
    document = project / 'experiments/development_protocol_v1' / AMENDMENT
    v1.require(v1.sha(document) == AMENDMENT_SHA, 'Amendment changed')
    questions, schedules, hashes = v1.load_inputs(project)
    baseline = project / 'results/base_dev_v1/dev_v1_002'
    exp004 = project / 'results/exp_004/dev_v1_002'
    candidates, base_meta, dependencies = prerequisites(baseline, exp004, questions, hashes)
    v1.require(base_meta['runtime_fingerprint']['platform'] == OLD_PLATFORM,
               'Unexpected prerequisite platform')
    return dict(project=project, document=document, questions=questions, hashes=hashes,
                candidates=candidates, baseline=baseline, exp004=exp004,
                base_meta=base_meta, dependencies=dependencies,
                plan=v1.plan_for('exp005', questions, schedules, candidates),
                checks=v1.dry_checks(questions, schedules))


def audit_archive(directory):
    """Validate amended provenance for resume or offline analysis, without inference."""
    directory = Path(directory)
    plan, meta = v1.verify_archive(directory)
    v1.require(meta['stage'] == 'exp005' and meta.get('run_id') == RUN_ID, 'Wrong amended run')
    v1.require(meta.get('runtime_amendment') == amendment_record(), 'Unknown runtime amendment')
    v1.require(v1.sha(directory / AMENDMENT) == AMENDMENT_SHA, 'Archived amendment changed')
    v1.require(meta['source_sha256'] == v1.sha(directory / 'runner_snapshot.py') == V1_SHA,
               'Archived v1 helper differs')
    v1.require(meta['entrypoint_sha256'] == v1.sha(directory / 'entrypoint_snapshot.py'),
               'Archived entrypoint differs')
    v1.require(meta['model'] == v1.MODEL and meta['options'] == v1.OPTIONS, 'Model/options differ')
    questions = {q['id']: q for q in v1.read_json(directory / 'development_snapshot.json')}
    from archive_paths import archived_path
    results = directory.resolve().parents[1]
    baseline, exp004 = [archived_path(meta[k], results) for k in ("baseline_run", "exp004_run")]
    candidates, base_meta, dependencies = prerequisites(baseline, exp004, questions, meta['input_hashes'])
    v1.require({str(archived_path(k, results)): v for k, v in meta['dependencies'].items()} == dependencies, 'Amended dependencies differ')
    v1.require(meta['candidate_sha256'] == v1.sha(baseline / 'candidates.json'), 'Candidate hash differs')
    v1.require(v1.read_json(directory / 'candidate_snapshot.json') == candidates, 'Candidates differ')
    v1.require(meta['runtime_fingerprint'] == v1.fingerprint(meta['preflight']), 'Recorded runtime differs')
    validate_transition(base_meta['runtime_fingerprint'], meta['runtime_fingerprint'])
    schedule = {'exp005': v1.generated_schedule(questions, 'exp005')}
    v1.require(plan == v1.plan_for('exp005', questions, schedule, candidates), 'Amended plan differs from v1')
    return plan, meta


def prepare_run(args, ctx, pre):
    validate_transition(ctx['base_meta']['runtime_fingerprint'], v1.fingerprint(pre))
    directory = ctx['project'] / 'results/exp_005' / RUN_ID
    plan = ctx['plan']
    entrypoint_sha = v1.sha(__file__)
    if args.resume:
        old_plan, meta = audit_archive(directory)
        v1.require(not (directory / 'COMPLETED.json').exists(), 'Stage already complete; no calls repeated')
        v1.require(old_plan == plan and meta['input_hashes'] == ctx['hashes'], 'Inputs/plan changed')
        v1.require(meta['entrypoint_sha256'] == entrypoint_sha, 'Entrypoint changed on resume')
        v1.require(meta['dependencies'] == ctx['dependencies'], 'Dependencies changed on resume')
        v1.require(meta['runtime_fingerprint'] == v1.fingerprint(pre), 'Runtime differs on resume')
        v1.require(meta['host'] == args.host and meta['environment_note'] == args.environment_note,
                   'Host or environment note differs')
        v1.append_event(directory / 'preflight_history.jsonl', pre)
        return directory, plan
    v1.require(args.environment_note and args.environment_note.strip(), '--environment-note required')
    directory.mkdir(parents=True, exist_ok=False)
    meta = dict(stage='exp005', run_id=RUN_ID, created_utc=v1.now(), host=args.host,
                environment_note=args.environment_note, input_hashes=ctx['hashes'],
                source_sha256=V1_SHA, entrypoint_sha256=entrypoint_sha,
                runtime_fingerprint=v1.fingerprint(pre), preflight=pre,
                runtime_amendment=amendment_record(), dependencies=ctx['dependencies'],
                baseline_run=str(ctx['baseline']), exp004_run=str(ctx['exp004']),
                candidate_sha256=v1.sha(ctx['baseline'] / 'candidates.json'),
                energy_status='energy_not_measured', scored_count=1200, warmup_count=3,
                model=v1.MODEL, options=v1.OPTIONS)
    files = {'metadata.json': meta, 'plan.json': plan,
             'development_snapshot.json': list(ctx['questions'].values()),
             'candidate_snapshot.json': ctx['candidates'], 'offline_checks.json': ctx['checks']}
    for name, value in files.items():
        v1.write_new(directory / name, value)
    sources = {'runner_snapshot.py': Path(v1.__file__), 'entrypoint_snapshot.py': Path(__file__),
               AMENDMENT: ctx['document']}
    sources.update({n: ctx['document'].parent / n for n in v1.PROTOCOL_FILES})
    for name, path in sources.items():
        with (directory / name).open('xb') as f:
            f.write(path.read_bytes())
    v1.write_new(directory / 'seal.json', {n: v1.sha(directory / n) for n in [*files, *sources]})
    audit_archive(directory)
    return directory, plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--run', action='store_true')
    parser.add_argument('--host', default='http://127.0.0.1:11434')
    parser.add_argument('--environment-note')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--recovery-note')
    args = parser.parse_args()
    try:
        v1.require(not args.resume or args.run, '--resume requires --run')
        ctx = context(args.project.resolve())
        report = dict(status='PASS', run_id=RUN_ID, questions=300, planned_scored_calls=1200,
                      warmup_calls=3, baseline_regenerated=False, held_out_loaded=False,
                      runtime_amendment=amendment_record())
        if args.dry_run:
            print(json.dumps(dict(report, model_calls=0, live_runtime_checked=False), indent=2))
            return
        client = v1.Ollama(args.host)
        if args.preflight:
            pre = v1.preflight(client)
            validate_transition(ctx['base_meta']['runtime_fingerprint'], v1.fingerprint(pre))
            print(json.dumps(dict(report, model_calls=0, live_runtime_checked=True,
                                  checked_utc=pre['checked_utc'], model=v1.MODEL,
                                  model_digest=pre['model']['digest'], ollama=pre['version'],
                                  platform=pre['hardware']['platform'],
                                  power_mode=pre['hardware']['power_mode'],
                                  power_supplies_online=pre['hardware']['power_supplies_online'],
                                  gpu=pre['hardware']['gpu_identity'],
                                  model_placement_before=pre['model_placement_before'],
                                  energy_status='energy_not_measured'), indent=2))
            return
        root = ctx['project'] / 'results'
        with (root / '.development_v1.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError('Another development runner is active') from exc
            pre = v1.preflight(client)
            directory, plan = prepare_run(args, ctx, pre)
            def progress(trial, result):
                print(f"[{trial['call_index']}/{len(plan)}] {trial['kind']} "
                      f"{trial.get('id', '')} {trial['condition']} {result['status']}", flush=True)
            records = v1.collect(plan, directory, client, args.resume, args.recovery_note, progress)
            v1.finish_run(directory, plan, records, 'exp005', client)
            print('COMPLETED: ' + str(directory))
    except (ValueError, OSError, RuntimeError, v1.TransportError, KeyError) as exc:
        parser.exit(1, 'STOPPED: ' + str(exc) + '\n')
    except KeyboardInterrupt:
        parser.exit(130, 'Interrupted. Preserve logs; unmatched starts require manual audit.\n')


if __name__ == '__main__':
    main()
