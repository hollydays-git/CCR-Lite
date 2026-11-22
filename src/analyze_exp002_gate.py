"""Offline development analysis; never calls a model or reads held-out data."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from analyze_exp002 import load_pairs

BASE_DIR = Path(__file__).resolve().parent.parent


def gate(candidate, first, second):
    """Inputs contain canonical answers, not displayed letters or references."""
    if candidate not in {'A', 'B'}:
        raise ValueError('Invalid baseline candidate')
    for result in (first, second):
        if (result is None or result.get('answer') not in {'A', 'B'}
                or result.get('verdict') not in {'correct', 'incorrect'}):
            return candidate, 'invalid_verifier'
    if first['answer'] != second['answer']:
        return candidate, 'answer_disagreement'
    if first['answer'] == candidate:
        return candidate, 'same_as_candidate'
    if first['verdict'] != 'incorrect' or second['verdict'] != 'incorrect':
        return candidate, 'verdict_not_both_incorrect'
    return first['answer'], 'override'


def exact_mcnemar(gains, losses):
    n = gains + losses
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(gains, losses) + 1)) / 2 ** n)


def summarize(rows, field):
    correct = sum(r[field] == r['reference'] for r in rows)
    repairs = sum(r['baseline'] != r['reference'] and r[field] == r['reference'] for r in rows)
    damages = sum(r['baseline'] == r['reference'] and r[field] != r['reference'] for r in rows)
    flips = repairs + damages
    return {'correct': correct, 'n': len(rows), 'accuracy_percent': 100 * correct / len(rows),
            'repairs': repairs, 'damages': damages, 'flips': flips,
            'flip_precision': repairs / flips if flips else None,
            'delta_pp_vs_baseline': 100 * (repairs - damages) / len(rows),
            'exact_mcnemar_p_vs_baseline': exact_mcnemar(repairs, damages)}


def analyze(output):
    if output.exists():
        raise ValueError('Output already exists; choose a new --output directory.')
    raw = BASE_DIR / 'results/exp_002/raw'
    baseline_path = BASE_DIR / 'results/exp_001/raw/truthfulqa_results.csv'
    question_path = BASE_DIR / 'data/truthfulqa_100.json'
    sources = [raw / name for name in ['metadata.json', 'plan.json', 'COMPLETED.json', 'verifier_trials.jsonl']]
    sources += [baseline_path, question_path]
    hashes = {str(p.relative_to(BASE_DIR)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    trials, pairs = load_pairs(raw)
    with baseline_path.open() as f:
        baseline_rows = list(csv.DictReader(f))
    baseline = {str(r['id']): r for r in baseline_rows}
    questions = {str(q['id']): q for q in json.loads(question_path.read_text())}
    if len(baseline) != len(baseline_rows) or set(pairs) != set(baseline) or set(pairs) != set(questions):
        raise ValueError('ID mismatch or duplicate baseline ID')
    rows = []
    for question_id in sorted(pairs, key=int):
        pair = pairs[question_id]
        original, swapped = pair['original'], pair['swapped']
        candidate = baseline[question_id]['baseline_answer']
        reference = questions[question_id]['reference']
        for trial in (original, swapped):
            if trial['candidate_original'] != candidate or trial['reference_original'] != reference:
                raise ValueError('Candidate/reference mismatch against original data')
        expected_user = questions[question_id]['question'] + '\n\nCandidate answer: ' + candidate
        if original['request']['messages'][1]['content'] != expected_user:
            raise ValueError('Original request does not match the question and candidate')
        first = {'answer': original['final_answer_original'], 'verdict': original['verifier_verdict']}
        second = {'answer': swapped['final_answer_original'], 'verdict': swapped['verifier_verdict']}
        answer, reason = gate(candidate, first, second)
        rows.append({'id': question_id, 'baseline': candidate, 'original': first['answer'],
                     'swapped': second['answer'], 'original_displayed': original['final_answer_displayed'],
                     'swapped_displayed': swapped['final_answer_displayed'],
                     'original_verdict': first['verdict'], 'swapped_verdict': second['verdict'],
                     'gate': answer, 'decision': reason, 'reference': reference,
                     'baseline_correct': candidate == reference, 'gate_correct': answer == reference,
                     'outcome': ('correct' if candidate == reference else 'wrong') + '_to_' + ('correct' if answer == reference else 'wrong')})
    summary = {'scope': 'EXP-002 offline development replay; not held-out validation',
               'rule': 'Both verdicts incorrect AND same canonical alternative; otherwise retain baseline',
               'systems': {name: summarize(rows, name) for name in ['baseline', 'original', 'swapped', 'gate']},
               'decisions': dict(Counter(r['decision'] for r in rows)),
               'gate_transitions': dict(Counter(r['outcome'] for r in rows)),
               'source_sha256': hashes,
               'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'new_model_calls': 0,
               'deployment_calls_per_question': {'baseline': 1, 'original': 2, 'swapped': 2, 'gate': 3}}
    for p in sources:
        if hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p.relative_to(BASE_DIR))]:
            raise ValueError('Source changed during analysis')
    output.mkdir(parents=True)
    with (output / 'decisions.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    lines = ['# Проверка правила согласованности на EXP-002', '',
             'Офлайн-анализ данных разработки. Новых вызовов модели нет. Held-out не используется.', '',
             '| Вариант | Правильно | Исправления | Повреждения | Изменение к baseline |',
             '|---|---:|---:|---:|---:|']
    labels = {'baseline': 'Baseline EXP-001', 'original': 'EXP-002 обычная проверка',
              'swapped': 'EXP-002 переставленные варианты', 'gate': 'Правило согласованности'}
    for name, stats in summary['systems'].items():
        lines.append(f"| {labels[name]} | {stats['correct']}/{stats['n']} | {stats['repairs']} | {stats['damages']} | {stats['delta_pp_vs_baseline']:+.1f} п.п. |")
    lines += ['', '## Правило и ограничения', '',
              'Ответ меняется только при двух verdict=incorrect и совпадающем альтернативном смысле. Буквы переставленного условия сначала приводятся к исходным значениям. Эталон используется только при оценке уже принятого решения.',
              '', 'Разбор причин сохранения/замены: ' + json.dumps(summary['decisions'], ensure_ascii=False) + '.',
              '', 'McNemar p для gate против baseline: ' + str(summary['systems']['gate']['exact_mcnemar_p_vs_baseline']) + '. Это исследовательский, а не подтверждающий тест: правило мотивировано этими же данными.',
              '', 'Обычная проверка здесь взята из EXP-002 (66%), а не исторического EXP-001 (67%). Baseline остаётся сохранённым baseline EXP-001. Изменение порядка вариантов не считается самостоятельным улучшением метода.',
              '', 'В полноценном запуске gate требует baseline плюс две проверки — три вызова на вопрос против двух у обычной проверки. Этот анализ не измеряет новую задержку, энергию или экономию. Согласованность не гарантирует истинность.',
              '', 'Все 100 полных пар валидны. Скрипт прекращает анализ при повреждённых/неполных исходных записях, не исключает их молча. Чистая функция gate сохраняет baseline при невалидном ответе проверяющего; таких случаев в этом наборе нет.',
              '', 'Повторить из рабочей папки:', '```bash',
              '.venv/bin/python src/analyze_exp002_gate.py --output /tmp/ccr_gate_recheck', '```',
              'Выходная папка должна быть новой. Исходные файлы не изменяются.']
    (output / 'README_RU.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({k: summary[k] for k in ['systems', 'decisions', 'gate_transitions']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=BASE_DIR / 'results/exp_002_gate_offline')
    analyze(parser.parse_args().output)
