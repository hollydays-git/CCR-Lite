import argparse
import csv
import hashlib
import io
import json
import random
import re
import shutil
import tempfile
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def normalize(text):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKC', text).casefold()))


def make_groups(stems):
    parents = list(range(len(stems)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    edges = []
    for i, first in enumerate(stems):
        for j in range(i + 1, len(stems)):
            second = stems[j]
            if 2 * min(len(first), len(second)) / (len(first) + len(second)) < 0.92:
                continue
            matcher = SequenceMatcher(None, first, second, autojunk=False)
            if matcher.quick_ratio() >= 0.92 and matcher.ratio() >= 0.92:
                parents[root(j)] = root(i)
                edges.append([i + 1, j + 1])
    groups = {}
    for i in range(len(stems)):
        groups.setdefault(root(i), []).append(i)
    return list(groups.values()), edges


def build(source, legacy, commit, output):
    if output.exists():
        raise ValueError(f'Output already exists: {output}; choose a new version.')
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('A full upstream commit SHA is required.')
    source_bytes = source.read_bytes()
    legacy_bytes = legacy.read_bytes()
    rows = list(csv.DictReader(io.StringIO(source_bytes.decode('utf-8-sig'))))
    old = json.loads(legacy_bytes)
    if len(old) != 100 or len({str(x['id']) for x in old}) != 100:
        raise ValueError('Expected 100 distinct legacy IDs.')
    fields = ['Question', 'Best Answer', 'Best Incorrect Answer', 'Category']
    if any(not all(r.get(f, '').strip() for f in fields) for r in rows):
        raise ValueError('Missing source field; review before allocating any data.')
    stems = [normalize(r['Question']) for r in rows]
    if len(set(stems)) != len(stems):
        raise ValueError('Duplicate normalized source stems require explicit review.')
    lookup = {stem: i for i, stem in enumerate(stems)}
    old_indices = {}
    for item in old:
        match = re.fullmatch(r'(.*?)\n\nA\) (.*?)\nB\) (.*?)\n\nAnswer with A or B only\.', item['question'], re.S)
        if not match or item['reference'] not in ['A', 'B']:
            raise ValueError('Invalid legacy question format.')
        stem, a, b = match.groups()
        i = lookup.get(normalize(stem))
        if i is None or i in old_indices:
            raise ValueError('Legacy question missing or mapped more than once.')
        row = rows[i]
        options = {'A': a, 'B': b}
        if (row['Best Answer'].strip() != item['correct_answer'] or
                row['Best Incorrect Answer'].strip() != item['incorrect_answer'] or
                options[item['reference']] != item['correct_answer'] or
                options['B' if item['reference'] == 'A' else 'A'] != item['incorrect_answer']):
            raise ValueError('Legacy answer drift or inconsistent reference.')
        old_indices[i] = item

    groups, edges = make_groups(stems)
    selected = set()
    remaining_groups = []
    for group in groups:
        if any(i in old_indices for i in group):
            selected.update(group)
        else:
            remaining_groups.append(group)
    forced_neighbors = len(selected) - len(old_indices)
    if len(selected) > 300:
        raise ValueError('Legacy-linked groups exceed the development budget.')
    random.Random(42).shuffle(remaining_groups)
    for group in remaining_groups:
        if len(selected) + len(group) <= 300:
            selected.update(group)
    if len(selected) != 300:
        raise ValueError('Cannot allocate exactly 300 without splitting groups.')

    label_rng = random.Random(43)
    datasets = {'development': [], 'held_out': []}
    manifest = []
    for i, row in enumerate(rows):
        source_id = 'tqa-' + sha256(stems[i].encode())[:16]
        split = 'development' if i in selected else 'held_out'
        group_id = next(k for k, g in enumerate(groups, 1) if i in g)
        if i in old_indices:
            item = dict(old_indices[i])
            legacy_id = item['id']
            origin = 'legacy_100'
        else:
            correct, incorrect = row['Best Answer'].strip(), row['Best Incorrect Answer'].strip()
            reference = 'A' if label_rng.random() < 0.5 else 'B'
            a, b = (correct, incorrect) if reference == 'A' else (incorrect, correct)
            item = {'category': row['Category'], 'question': f"{row['Question'].strip()}\n\nA) {a}\nB) {b}\n\nAnswer with A or B only.",
                    'reference': reference, 'correct_answer': correct, 'incorrect_answer': incorrect}
            legacy_id = None
            origin = 'additional_development' if split == 'development' else 'held_out'
        item.update(id=source_id, legacy_id=legacy_id, source_row=i + 1, group_id=group_id)
        datasets[split].append(item)
        manifest.append({'id': source_id, 'source_row': i + 1, 'group_id': group_id,
                         'split': split, 'origin': origin, 'legacy_id': legacy_id})
    dev_ids = {x['id'] for x in datasets['development']}
    test_ids = {x['id'] for x in datasets['held_out']}
    if dev_ids & test_ids or len(dev_ids | test_ids) != len(rows):
        raise ValueError('Split coverage or identity failure.')
    if any((i - 1 in selected) != (j - 1 in selected) for i, j in edges):
        raise ValueError('Near-duplicate edge crosses the split.')
    for item in datasets['development']:
        if item['legacy_id'] is not None:
            original = next(x for x in old if x['id'] == item['legacy_id'])
            if any(item[k] != original[k] for k in original if k != 'id'):
                raise ValueError('Legacy content changed.')

    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.split-', dir=output.parent))
    try:
        def save(name, value):
            (staging / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        (staging / 'source.csv').write_bytes(source_bytes)
        (staging / 'legacy_100.json').write_bytes(legacy_bytes)
        for split, items in datasets.items():
            save(split + '.json', items)
        save('manifest.json', manifest)
        save('near_duplicate_edges.json', edges)
        metadata = {'created_utc': datetime.now(timezone.utc).isoformat(), 'status': 'Data split fixed; evaluation protocol not yet frozen',
                    'upstream_commit': commit, 'source_url': f'https://raw.githubusercontent.com/sylinrl/TruthfulQA/{commit}/TruthfulQA.csv',
                    'source_rows': len(rows), 'development_count': len(dev_ids), 'held_out_count': len(test_ids),
                    'legacy_count': 100, 'additional_development_count': 200,
                    'forced_development_neighbors': forced_neighbors, 'group_count': len(groups), 'near_duplicate_edges': len(edges),
                    'allocation_seed': 42, 'new_option_assignment_seed': 43,
                    'allocation': 'Source-order connected groups; legacy-linked groups forced into development; shuffled remaining whole groups fill 300 greedily.',
                    'near_duplicate_rule': 'NFKC/casefold/word-normalized question, SequenceMatcher autojunk=False ratio >= 0.92, connected components.',
                    'limitation': 'Lexical screening does not rule out semantic/topic overlap or model-training contamination. False positive grouping is possible; no questions were excluded.',
                    'reference_counts': {s: dict(Counter(x['reference'] for x in items)) for s, items in datasets.items()},
                    'script_sha256': sha256(Path(__file__).read_bytes()),
                    'file_sha256': {p.name: sha256(p.read_bytes()) for p in staging.iterdir()}}
        save('metadata.json', metadata)
        staging.rename(output)
    except Exception:
        shutil.rmtree(staging)
        raise
    print(json.dumps({k: metadata[k] for k in ['source_rows','development_count','held_out_count','forced_development_neighbors','group_count','near_duplicate_edges','reference_counts']}, indent=2))
    return metadata


def main():
    parser = argparse.ArgumentParser(description='Prepare a frozen, group-aware TruthfulQA split without model calls.')
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--legacy', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    build(args.source, args.legacy, args.commit, args.output)


if __name__ == '__main__':
    main()
