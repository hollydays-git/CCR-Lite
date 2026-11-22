"""Offline analysis of the complete EXP-001-R1 archive."""
import csv,json,math,shutil
from collections import Counter
from pathlib import Path
from statistics import mean,median
import run_development_v1 as a
import plot_experiment as plot
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'results/exp_001_r1';raw=p/'raw';out=p/'processed'
c=a.read_json(raw/'COMPLETED.json')
for name,digest in c['sha256'].items():assert a.sha(raw/name)==digest,name
rows=plot.read_results(raw/'truthfulqa_results.csv');assert len(rows)==100
old=plot.read_results(ROOT/'results/exp_001/raw/truthfulqa_results.csv');old={r['id']:r for r in old}
assert set(old)=={r['id'] for r in rows}
assert all(old[r['id']]['reference']==r['reference'] for r in rows)
t=Counter(r['outcome'] for r in rows);b=sum(r['baseline_correct'] for r in rows);v=sum(r['ccr_correct'] for r in rows)
repair=t['wrong_to_correct'];damage=t['correct_to_wrong'];n=repair+damage
pv=min(1.,2*sum(math.comb(n,k) for k in range(min(repair,damage)+1))/2**n) if n else 1.
conf=Counter(('TP' if not r['baseline_correct'] else 'FP') if r['verifier_verdict']=='incorrect' else ('FN' if not r['baseline_correct'] else 'TN') for r in rows)
s={'n':100,'baseline_correct':b,'verified_correct':v,'transitions':dict(t),'exact_mcnemar_p_descriptive':pv,'verdict_confusion':dict(conf),
 'incoherent':sum((r['verifier_verdict']=='correct')!=(r['baseline_answer']==r['verified_answer']) for r in rows),
 'non_strict_baseline':sum(r['baseline_strict_format']=='False' for r in rows),
 'choices':{k:dict(Counter(r[k] for r in rows)) for k in ['baseline_answer','verified_answer']},
 'timing':{k:{'mean':mean(r[k] for r in rows),'median':median(r[k] for r in rows)} for k in plot.TIMES},
 'historical':{'baseline_correct':sum(r['baseline_correct'] for r in old.values()),'verified_correct':sum(r['ccr_correct'] for r in old.values()),
 'baseline_agreement':sum(r['baseline_answer']==old[r['id']]['baseline_answer'] for r in rows),'final_agreement':sum(r['verified_answer']==old[r['id']]['verified_answer'] for r in rows)},
 'energy_status':'energy_not_measured','input_sha256':a.sha(raw/'truthfulqa_results.csv'),'analysis_sha256':a.sha(Path(__file__))}
events=[json.loads(x) for x in (raw/'requests_responses.jsonl').read_text().splitlines()]
assert sum(e['event']=='response' for e in events)==203
s['warmup_seconds']=sum(e['elapsed_seconds'] for e in events if e['event']=='response' and e['call_index']<=3)
out.mkdir(exist_ok=False);a.write_new(out/'summary.json',s);shutil.copyfile(raw/'truthfulqa_results.csv',out/'paired_results.csv')
text=f'''# EXP-001-R1 — повтор с полным журналированием

Завершён 20 ноября 2026 года. 100 вопросов разработки, 200 основных запросов, три отдельных прогрева. Старые результаты не изменены.

| Показатель | Результат |
|---|---:|
| Правильных до проверки | {b}/100 |
| Правильных после проверки | {v}/100 |
| Исправлено ошибок | {repair} |
| Испорчено правильных ответов | {damage} |
| Противоречие вердикта и ответа | {s['incoherent']}/100 |
| Ответы базы вне строгого формата A/B | {s['non_strict_baseline']} |
| Точный McNemar, описательный p | {pv:.4f} |

Вердикт «incorrect» считается сигналом ошибки базы: TP={conf['TP']}, FP={conf['FP']}, FN={conf['FN']}, TN={conf['TN']}.

## Время

| Этап | Среднее, с | Медиана, с |
|---|---:|---:|
'''
for k,d in s['timing'].items():text+=f"| {k} | {d['mean']:.3f} | {d['median']:.3f} |\n"
text+=f'''
Время трёх прогревов отдельно: {s['warmup_seconds']:.3f} с. Основные длительности относятся к HTTP-вызовам, без разбора ответа и записи журнала. Энергия не измерялась.

## Сопоставление со старым EXP-001

Историческая точность: {s['historical']['baseline_correct']}% → {s['historical']['verified_correct']}%. Совпали исходные ответы: {s['historical']['baseline_agreement']}/100; окончательные: {s['historical']['final_agreement']}/100. При различающихся исходных кандидатах итоговое расхождение нельзя приписывать только проверяющему; в этом запуске число совпадений указано отдельно.

Сохранены исходные вопросы, инструкции, схема JSON и temperature=0. Новый запуск имеет явный прогрев и другую реализацию транспорта. Исторические веса и эффективные настройки не установлены независимо; текущие настройки и модель записаны. Поэтому различие с историческими цифрами нельзя приписать одной причине. Повтор не обязан воспроизвести 68% и 67%.

Это исследование на старых development-вопросах. Нет независимой held-out оценки или доказательства энергетической эффективности. Замечание о неполном журналировании закрывается новым архивом, а не восстановлением отсутствующих старых данных.

[Полная сводка](summary.json) · [Таблица вопросов](paired_results.csv) · [Исходный архив](../raw/) · [Графики](../figures/) · [Протокол](../../../experiments/EXP-001-R1.md)
'''
(out/'analysis.md').write_text(text)
print(json.dumps(s,ensure_ascii=False,indent=2))
