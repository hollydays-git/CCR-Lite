"""Render EXP-005 tables and scientific figures from verified offline analysis."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from archive_paths import archived_path
import analyze_development_v1 as analysis
import run_development_v1 as run


def interval(d):
    if d['estimate_pp'] is None:
        return 'не определено'
    lo, hi = d['ci95_pp']
    return f"{d['estimate_pp']:+.2f} [{lo:+.2f}; {hi:+.2f}]"


def link(path, target):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        run.require(path.readlink() == Path(target), 'Unexpected link: ' + str(path))
    elif path.exists():
        raise ValueError('Refusing to replace ' + str(path))
    else:
        path.symlink_to(target)


def build(project):
    project = Path(project).resolve()
    rid = 'dev_v1_002_kernel43'
    root = project / 'results/exp_005'
    archive = root / rid
    source = archive / 'analysis_v1'
    summary = run.read_json(source / 'summary.json')
    run.require(summary['stage'] == 'exp005', 'Wrong analysis stage')
    if summary['analysis_sha256'] != run.sha(analysis.__file__):
        # The original archive predates portable paths. Verify its recorded inputs and
        # reproduce the statistics with the reviewed portable version before rendering.
        original = 'f15b353e147eab042a19d75db44beeda5bb543509c64afe2f31a77756cb9f068'
        portable = '655cc04ac1e1be3f6bc8618c89045aa0c1d9ff3dc01208018fec94e6fc3ee125'
        run.require(summary['analysis_sha256'] == original and run.sha(analysis.__file__) == portable,
                    'Analysis source changed')
        with TemporaryDirectory() as temp:
            rebuilt = analysis.analyze(archive, 'exp005', Path(temp) / 'tables',
                                       project / 'results/exp_004/dev_v1_002')
            for key in ('cohorts', 'timing', 'across_stage_descriptive'):
                run.require(rebuilt[key] == summary[key], 'Recomputed statistics differ: ' + key)
    for path, digest in summary['source_sha256'].items():
        path = archived_path(path, project / 'results')
        if not path.is_absolute():
            path = project / path
        run.require(run.sha(path) == digest, 'Analysis input changed: ' + str(path))
    questions, by_id, rows, meta, plan, records = analysis.load_run(archive, 'exp005')
    conditions = run.STAGES['exp005'][2]
    cs = summary['cohorts']['all']['conditions']
    for name, cohort in summary['cohorts'].items():
        cohort_rows = [r for r in rows if name == 'all' or
                       (name == 'legacy_100' and r['legacy_id'] is not None) or
                       (name == 'additional_200' and r['legacy_id'] is None)]
        for c in conditions:
            run.require(analysis.condition_summary([r for r in cohort_rows if r['condition'] == c]) ==
                        cohort['conditions'][c], 'Summary disagrees with archived responses')
    n = len(questions)
    baseline = sum(by_id[q]['O']['baseline_correct'] for q in questions)
    factorial = summary['cohorts']['all']['factorial']
    pairs = summary['cohorts']['all']['pairs']
    across = summary['across_stage_descriptive']['all']
    completion = run.read_json(archive / 'COMPLETED.json')
    prior = run.read_json(archived_path(meta['exp004_run'], project / 'results') / 'COMPLETED.json')
    validation = {
        'run_id': rid, 'archive_and_amendment_verified': True,
        'summary_counts_recomputed_from_raw': True, 'questions': n,
        'scored_records': len(rows), 'planned_calls': len(plan),
        'valid_scored': completion['valid_scored'], 'invalid_scored': completion['invalid_scored'],
        'timing': summary['timing'],
        'placement_after_exp004': prior['model_placement_after'],
        'placement_after_exp005': completion['model_placement_after'],
        'placement_note': 'Completion snapshots differ; not per-request placement telemetry. '
                          'Do not attribute cross-run differences solely to the kernel or method.',
        'presentation_source_sha256': run.sha(__file__),
        'analysis_summary_sha256': run.sha(source / 'summary.json'),
    }
    out, figdir = root / 'processed', root / 'figures'
    out.mkdir(parents=True, exist_ok=True)
    figdir.mkdir(parents=True, exist_ok=True)
    link(root / 'raw', rid)
    for name in ('summary.json', 'per_question.csv'):
        link(out / name, '../' + rid + '/analysis_v1/' + name)
    (out / 'run_validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2) + '\n')

    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False,
                         'axes.spines.right': False, 'pdf.fonttype': 42})
    outputs = []
    def save(fig, name):
        fig.tight_layout()
        for ext in ('png', 'pdf'):
            path = figdir / (name + '.' + ext)
            fig.savefig(path, dpi=300, bbox_inches='tight')
            outputs.append(path)
        plt.close(fig)
    def grid(ax):
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)

    fig, ax = plt.subplots(figsize=(9, 5))
    counts = [baseline] + [cs[c]['raw_correct_count'] for c in conditions]
    bars = ax.bar(['Frozen baseline'] + conditions, [100*x/n for x in counts],
                  color=['#667085'] + ['#2878B5']*4)
    ax.bar_label(bars, labels=[f'{x}/{n}\n{100*x/n:.1f}%' for x in counts], padding=4)
    ax.set(title='EXP-005 — reference accuracy (300 development questions)',
           ylabel='Accuracy (%)', ylim=(0, 100))
    grid(ax)
    save(fig, 'accuracy_comparison')

    fig, ax = plt.subplots(figsize=(9, 5))
    x = list(range(4)); width = .36
    for offset, key, label, color in [(-width/2, 'wrong_to_correct', 'Wrong → correct', '#27865B'),
                                     (width/2, 'correct_to_wrong', 'Correct → wrong', '#C24B47')]:
        values = [cs[c]['transitions_valid_only'].get(key, 0) for c in conditions]
        bars = ax.bar([i+offset for i in x], values, width, label=label, color=color)
        ax.bar_label(bars, padding=3)
    ax.set_xticks(x, conditions)
    ax.set(title='EXP-005 — repairs and damages relative to frozen baseline',
           ylabel='Questions', ylim=(0, max(100, max(v.get('correct_to_wrong', 0)
               for v in [cs[c]['transitions_valid_only'] for c in conditions])+20)))
    ax.legend(); grid(ax)
    save(fig, 'transition_counts')

    fig, ax = plt.subplots(figsize=(9, 5))
    for offset, values, label, color in [
        (-width/2, [100*cs[c]['displayed_B_rate_valid'] for c in conditions], 'Displayed B', '#2878B5'),
        (width/2, [100*cs[c]['second_position_count']/cs[c]['valid'] for c in conditions], 'Second position', '#D18B28')]:
        bars = ax.bar([i+offset for i in x], values, width, label=label, color=color)
        ax.bar_label(bars, fmt='%.1f', padding=3)
    ax.set_xticks(x, ['O\nA:X, B:Y', 'S\nA:Y, B:X', 'C1\nB:X, A:Y', 'C2\nB:Y, A:X'])
    ax.set(title='EXP-005 — letter choice and position choice', ylabel='Valid responses (%)', ylim=(0, 100))
    ax.legend(); grid(ax)
    save(fig, 'displayed_choices')

    def forest(name, title, labels, stats, limits, xlabel):
        fig, ax = plt.subplots(figsize=(10, max(3.6, 1 + .65*len(labels))))
        for i, d in enumerate(stats):
            estimate = d['estimate_pp']
            if estimate is not None:
                lo, hi = d['ci95_pp']
                ax.plot([lo, hi], [i, i], color='#2878B5', linewidth=2)
                ax.scatter([estimate], [i], color='#2878B5', zorder=3)
                ax.text(limits[1] + 2, i, f'{estimate:.2f} [{lo:.2f}, {hi:.2f}]', va='center', fontsize=10)
        ax.axvline(0, color='#667085', linestyle='--', linewidth=1)
        ax.set_yticks(range(len(labels)), labels)
        ax.set(title=title, xlabel=xlabel, xlim=limits, ylim=(len(labels)-.5, -.5))
        ax.grid(axis='x', alpha=.2)
        fig.subplots_adjust(right=.72)
        save(fig, name)

    forest('layout_contrasts', 'EXP-005 — layout contrasts (95% grouped-bootstrap intervals)',
           ['Label: A − B', 'Position: first − second'],
           [factorial['label_A_minus_B'], factorial['first_minus_second']], (-60, 10),
           'Contrast in selecting the same answer text (percentage points)')
    forest('semantic_disagreement', 'EXP-005 — semantic disagreement across layouts (95% intervals)',
           [name.replace('_vs_', ' vs ') for name in pairs],
           [d['semantic_disagreement'] for d in pairs.values()], (0, 100),
           'Questions with different selected answer texts (%)')

    lines = ['# EXP-005 — влияние букв и порядка вариантов', '',
        f'Завершён 17 ноября 2026 года. Серия `{rid}`, модель qwen2.5:3b-instruct.', '',
        f'Проверены целостность архива, поправка к протоколу, исходные кандидаты и точный план: '
        f'{n} вопросов, {len(rows)} оцениваемых ответов, три прогрева. '
        f'Невалидных ответов: {completion["invalid_scored"]}. '
        f'Попыток восстановления: {summary["timing"]["recovery_accounting"]["recovery_related_attempts"]}. '
        f'Зарегистрированных перерывов: {len(summary["timing"]["interruptions"])}.', '',
        'Это исследование на данных разработки. Точность — совпадение с фиксированным эталоном бинарной адаптации TruthfulQA. '
        'Финальные 490 вопросов не используются; энергия не измерялась.', '',
        '## Представления вопроса', '',
        '| Условие | Первый вариант | Второй вариант |', '|---|---|---|',
        '| O | A) X | B) Y |', '| S | A) Y | B) X |', '| C1 | B) X | A) Y |', '| C2 | B) Y | A) X |', '',
        'X и Y — исходные тексты ответов, а не метки правильности. Смысл показанного кандидата сохраняется. '
        'Сравнения ответов выполняются после обратного преобразования букв к текстам.', '',
        '## Точность, исправления и ухудшения', '',
        '| Условие | Правильных | Точность | Исправлено | Испорчено |', '|---|---:|---:|---:|---:|',
        f'| Сохранённая база | {baseline}/{n} | {100*baseline/n:.1f}% | — | — |']
    for c in conditions:
        d = cs[c]; t = d['transitions_valid_only']
        lines.append(f'| {c} | {d["raw_correct_count"]}/{n} | {100*d["raw_accuracy_all"]:.1f}% | '
                     f'{t.get("wrong_to_correct", 0)} | {t.get("correct_to_wrong", 0)} |')
    lines += ['', 'Оценивается выбранный ответ, даже если вердикт ему противоречит. Это диагностические условия, '
              'а не четыре готовых алгоритма. Наибольшая точность в одной ячейке не является подтверждением улучшения на независимых данных.', '',
              '## Основные контрасты', '',
              'Интервалы — 95%, групповой bootstrap по `group_id`, 10 000 повторений, seed 6060. '
              f'Полных четвёрок: {factorial["complete_n"]}/{n}; групп: {factorial["label_A_minus_B"]["groups"]}. '
              'Интервалы исследовательские, без поправки на множественность.', '',
              '| Контраст | Оценка, п.п. [95% интервал] |', '|---|---:|',
              f'| Буква A − B | {interval(factorial["label_A_minus_B"])} |',
              f'| Первая − вторая позиция | {interval(factorial["first_minus_second"])} |', '',
              'Отрицательный контраст буквы означает, что один и тот же текст чаще выбирается под B; '
              'отрицательный контраст позиции — что он чаще выбирается на втором месте. '
              'Формулы усредняют соответствующие парные различия по четырём представлениям. '
              'Необычный порядок B перед A тоже является особенностью оформления; '
              'контрасты не устанавливают единственный внутренний механизм поведения модели.', '',
              '## Выбор букв, позиции и противоречия', '',
              '| Условие | Выбрано B | Выбрана вторая позиция | Противоречий вердикт/ответ |', '|---|---:|---:|---:|']
    for c in conditions:
        d = cs[c]
        lines.append(f'| {c} | {d["displayed_choices"].get("B",0)}/{d["valid"]} | '
                     f'{d["second_position_count"]}/{d["valid"]} | {d["incoherent_count"]}/{d["coherence_denominator"]} |')
    lines += ['', 'Противоречия — отдельный показатель; такие ответы не удаляются и не считаются невалидным JSON.', '',
              '## Смысловые расхождения', '',
              '| Пара | Разных ответов | Доля [95% интервал], % |', '|---|---:|---:|']
    for name, pair in pairs.items():
        c, d = name.split('_vs_')
        valid = [q for q in questions if by_id[q][c]['valid'] and by_id[q][d]['valid']]
        count = sum(by_id[q][c]['answer_canonical'] != by_id[q][d]['answer_canonical'] for q in valid)
        metric = pair['semantic_disagreement']
        lines.append(f'| {c} / {d} | {count}/{len(valid)} | {interval(metric)} |')
    lines += ['', 'Это парные наблюдения на тех же вопросах: 1200 запросов не являются 1200 независимыми вопросами.', '',
              '## Предусмотренные поднаборы', '',
              '| Поднабор | O | S | C1 | C2 | A − B, п.п. [95% интервал] | Первая − вторая, п.п. [95% интервал] |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for key, label in [('legacy_100', 'Старые 100'), ('additional_200', 'Дополнительные 200')]:
        d = summary['cohorts'][key]
        values = [str(d['conditions'][c]['raw_correct_count']) + '/' + str(d['n']) for c in conditions]
        lines.append('| ' + label + ' | ' + ' | '.join(values) + ' | ' + interval(d['factorial']['label_A_minus_B']) +
                     ' | ' + interval(d['factorial']['first_minus_second']) + ' |')
    lines += ['', '## Дополнительное консервативное правило', '',
              'По заранее описанному правилу при противоречивом или невалидном ответе сохраняется исходный кандидат. '
              'Это не правило согласия двух проверок из будущего EXP-006.', '',
              '| Условие | Правильных после консервативного правила |', '|---|---:|']
    for c in conditions:
        d = cs[c]['conservative_pipeline']
        lines.append(f'| {c} | {d["correct"]}/{d["n"]} |')
    lines += ['', '## Сравнение с EXP-004 и условия выполнения', '',
              f'O против L+ из EXP-004: изменение точности {interval(across["accuracy_difference_matched_valid"])} п.п.; '
              f'смысловое расхождение {interval(across["semantic_disagreement"])}%. '
              'Тексты запросов и кандидаты совпадают, но это описательное сравнение разных запусков.', '',
              'Между сериями ядро изменилось с 7.0.0-42 на 7.0.0-43 по заранее оформленной поправке. '
              'После сбора данных также обнаружено различие снимков размещения модели:', '',
              '| Снимок после завершения | size, байт | size_vram, байт |', '|---|---:|---:|']
    for label, data in [('EXP-004', prior), ('EXP-005', completion)]:
        model = next(m for m in data['model_placement_after']['models'] if m['digest'] == run.DIGEST)
        lines.append(f'| {label} | {model["size"]} | {model["size_vram"]} |')
    lines += ['', 'Эти значения сообщает Ollama. В новом снимке size_vram совпадает с size, в предыдущем — меньше. '
              'Это снимки после завершения, а не измерение размещения на каждом запросе или журнал распределения слоёв. '
              'Нельзя считать смену ядра единственным возможным источником межсерийных различий. '
              'Расхождение O/L+ не является оценкой шума при неизменной среде и не вычитается из контрастов представления. '
              'Старые архивы и текст предварительной поправки сохранены без изменений.', '',
              '## Время', '',
              '| Условие | Медиана запроса, с | Среднее запроса, с |', '|---|---:|---:|']
    for c in conditions:
        lines.append(f'| {c} | {cs[c]["median_seconds"]:.3f} | {cs[c]["mean_seconds"]:.3f} |')
    lines += ['', f'Сумма времени оцениваемых API-запросов: {summary["timing"]["scored"]["seconds_total"]:.3f} с; '
              f'трёх прогревов: {summary["timing"]["warmup"]["seconds_total"]:.3f} с. '
              'Это время проверок с уже сохранёнными кандидатами, а не полная стоимость метода. '
              'Межсерийное сравнение времени не изолирует эффект метода; оценки энергии и CO2e не делаются.', '',
              '## Вывод и следующий этап', '',
              'Выбор ответа зависит от оформления вариантов. Диагностика даёт основание учитывать эту чувствительность '
              'при разработке проверяющего. Она не показывает, что выбор лучшего расположения или согласие двух проверок '
              'уже обеспечивают надёжное улучшение.', '',
              'EXP-005 завершён. Следующий этап — заранее описать EXP-006: ограниченный набор конфигураций проверяющего, '
              'точные правила принятия исправления и обработки противоречий, критерий выбора и бюджет. '
              'Повторное использование ответов допустимо только при совпадении кандидатов, запросов и условий; '
              'EXP-004 и EXP-005 нельзя автоматически объединить как одну неизменную среду. '
              'Новые модельные вызовы в рамках этого анализа не выполнялись.', '',
              '## Файлы', '',
              '- [Машинная сводка](summary.json), [данные по вопросам](per_question.csv), [проверка запуска](run_validation.json).',
              '- [Точность](../figures/accuracy_comparison.png), [исправления и ухудшения](../figures/transition_counts.png).',
              '- [Буквы и позиции](../figures/displayed_choices.png), [основные контрасты](../figures/layout_contrasts.png), '
              '[смысловые расхождения](../figures/semantic_disagreement.png).',
              '- Все графики доступны также в PDF; подписи на английском для диплома.', '']
    (out / 'analysis.md').write_text('\n'.join(lines), encoding='utf-8')
    (root / 'README.md').write_text(
        '# EXP-005 — буквы и порядок вариантов\n\n'
        'Завершён 17 ноября 2026 года: `dev_v1_002_kernel43`.\n\n'
        '- [Отчёт](processed/analysis.md)\n- [Описание эксперимента](../../experiments/EXP-005.md)\n'
        '- `raw/` — ссылка на неизменённый архив.\n- `processed/` — отчёт и ссылки на таблицы анализа.\n'
        '- `figures/` — пять графиков в PNG и PDF.\n\n'
        'Воспроизвести оформление без модели: `.venv/bin/python src/present_exp005.py`.\n'
        'Исходный машинный анализ находится в `dev_v1_002_kernel43/analysis_v1`.\n', encoding='utf-8')
    manifest = {'source_sha256': run.sha(__file__), 'analysis_sha256': run.sha(source / 'summary.json'),
                'outputs_sha256': {str(p.relative_to(root)): run.sha(p)
                                   for p in outputs + [out / 'analysis.md', out / 'run_validation.json']}}
    (out / 'presentation_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    # Rendering must not mutate the sealed experiment or its validated analysis inputs.
    analysis.load_run(archive, 'exp005')
    print('Report and figures saved: ' + str(root))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    build(parser.parse_args().project)
