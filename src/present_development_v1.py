"""Build readable development reports and figures without changing sealed runs."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def build(root):
    root = Path(root)
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    def link(path, target):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink():
            if path.readlink() != Path(target):
                raise ValueError(f'Unexpected link: {path}')
        elif path.exists():
            raise ValueError(f'Refusing to replace {path}')
        else:
            path.symlink_to(target)
    def save(fig, folder, name):
        folder.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        for ext in ('png', 'pdf'):
            fig.savefig(folder / (name + '.' + ext), dpi=300, bbox_inches='tight')
        plt.close(fig)
    def bars(folder, name, title, labels, values, ylabel, limit=None):
        fig, ax = plt.subplots(figsize=(9, 5))
        bs = ax.bar(labels, values, color=['#667085'] + ['#2878B5']*(len(values)-1))
        ax.bar_label(bs, labels=[f'{v:.1f}' for v in values], padding=4)
        ax.set(title=title, ylabel=ylabel)
        if limit: ax.set_ylim(*limit)
        ax.grid(axis='y', alpha=.2);ax.set_axisbelow(True)
        save(fig, folder, name)

    base_root = root/'results/base_dev_v1'
    for rid in ('dev_v1_001','dev_v1_002'):
        archive = base_root/rid
        s=json.loads((archive/'analysis_v1/summary.json').read_text())
        link(base_root/'raw'/rid, '../'+rid)
        out=base_root/'processed'/rid
        for name in ('summary.json','per_question.csv'):
            link(out/name, '../../'+rid+'/analysis_v1/'+name)
        lines=[f'# BASE-DEV-v1 — исходные ответы ({rid})','',
               'Статус: завершён. Результаты на данных разработки; финальные 490 вопросов не использовались.','',
               'Модель: qwen2.5:3b-instruct. Один исходный ответ на каждый вопрос, без проверяющего.','',
               '| Набор | Правильных | Точность | Невалидных |','|---|---:|---:|---:|']
        for cohort,label in [('all','Все вопросы'),('legacy_100','Старые 100'),('additional_200','Дополнительные 200')]:
            d=s['cohorts'][cohort]['conditions']['baseline']
            lines.append(f"| {label} | {d['raw_correct_count']}/{d['attempted_questions']} | {100*d['raw_accuracy_all']:.1f}% | {d['invalid']} |")
        d=s['cohorts']['all']['conditions']['baseline']
        lines += ['',f"Среднее время запроса: {d['mean_seconds']:.3f} с; медиана: {d['median_seconds']:.3f} с. Прогрев учитывается отдельно. Энергия не измерялась.",'',
                  ('Историческая серия на CPU: в условиях осталась незаполненная подсказка. Не используется как база EXP-004.' if rid.endswith('001') else 'Текущая серия после восстановления доступности GPU. Именно эти ответы использует EXP-004; они предназначены и для EXP-005.'),'',
                  f'Исходный архив: [../../raw/{rid}](../../raw/{rid}). [Данные по вопросам](per_question.csv), [полная сводка](summary.json).',
                  f'График: [точность по наборам](../../figures/{rid}/accuracy_by_cohort.png).','']
        write(out/'analysis.md','\n'.join(lines))
        bars(base_root/'figures'/rid,'accuracy_by_cohort',f'Baseline accuracy — {rid} (development)',
             ['All (300)','Legacy (100)','Additional (200)'],
             [100*s['cohorts'][k]['conditions']['baseline']['raw_accuracy_all'] for k in ['all','legacy_100','additional_200']], 'Reference accuracy (%)',(0,100))
    write(base_root/'README.md', '''# BASE-DEV-v1 — исходные ответы

- **Текущая серия:** [отчёт dev_v1_002](processed/dev_v1_002/analysis.md). Использовать для EXP-004 и EXP-005.
- **Историческая серия:** [отчёт dev_v1_001](processed/dev_v1_001/analysis.md). Сохранена отдельно, условия отличаются.
- `raw/` — ссылки на неизменённые архивы запусков.
- `processed/` — отчёты, таблицы и полные сводки для каждого запуска.
- `figures/` — графики PNG и PDF для каждого запуска.

Папки `dev_v1_001` и `dev_v1_002` сохранены на месте ради записанных зависимостей. Не редактировать их содержимое. Разница точности между сериями не доказывает влияние GPU; серии не выбирались по лучшему результату.
''')

    exp=root/'results/exp_004';rid='dev_v1_002'
    s=json.loads((exp/rid/'analysis_v1/summary.json').read_text());all_=s['cohorts']['all'];cs=all_['conditions']
    base=json.loads((base_root/rid/'analysis_v1/summary.json').read_text())['cohorts']['all']['conditions']['baseline']
    link(exp/'raw',rid)
    for name in ('summary.json','per_question.csv'):
        link(exp/'processed'/name,'../'+rid+'/analysis_v1/'+name)
    descriptions={'L+':'Старая инструкция, с кандидатом','L-':'Старая инструкция, без кандидата','N+':'Нейтральная инструкция, с кандидатом','N-':'Нейтральная инструкция, без кандидата'}
    lines=['# EXP-004 — влияние предложенного ответа','',
           'Статус: завершён 15 ноября 2026 года. Серия dev_v1_002. 300 вопросов разработки, четыре условия, 1200 оцениваемых запросов и три прогрева.','',
           'Кандидат — исходный ответ модели из новой базы BASE-DEV-v1, а не правильный ответ из датасета. Все условия используют одни и те же вопросы.','',
           '## Точность и выбор B','',
           '| Условие | Что показано модели | Правильных | Точность | Выбрано B | Невалидных |',
           '|---|---|---:|---:|---:|---:|',
           f"| База | Исходный ответ без проверки | {base['raw_correct_count']}/300 | {100*base['raw_accuracy_all']:.1f}% | {base['displayed_choices']['B']}/300 | 0 |"]
    for k,d in cs.items():
        lines.append(f"| {k} | {descriptions[k]} | {d['raw_correct_count']}/300 | {100*d['raw_accuracy_all']:.1f}% | {d['displayed_choices']['B']}/300 | {d['invalid']} |")
    lines += ['', '## Основные парные сравнения','',
              'Разность рассчитана как «с кандидатом минус без кандидата» внутри одной инструкции. Интервалы 95% получены пересэмплированием групп вопросов (10 000 повторений).','',
              '| Сравнение | Изменение частоты B, п.п. (95% интервал) | Изменение точности, п.п. (95% интервал) |',
              '|---|---:|---:|']
    for key,label in [('primary_neutral','N+ − N− (основное)'),('secondary_legacy','L+ − L− (дополнительное)')]:
        vals=[]
        for metric in ('displayed_B_difference','accuracy_difference_matched_valid'):
            d=all_[key][metric];lo,hi=d['ci95_pp'];vals.append(f"{d['estimate_pp']:+.2f} [{lo:+.2f}; {hi:+.2f}]")
        lines.append('| '+label+' | '+' | '.join(vals)+' |')
    lines += ['', '## Исправления и ухудшения относительно базы','',
              '| Условие | Неверный → верный | Верный → неверный | Медиана запроса, с |','|---|---:|---:|---:|']
    for k,d in cs.items():
        t=d['transitions_valid_only'];lines.append(f"| {k} | {t.get('wrong_to_correct',0)} | {t.get('correct_to_wrong',0)} | {d['median_seconds']:.3f} |")
    lines += ['', 'Это сравнение итоговых выбранных вариантов с базой, а не готовое правило принятия исправлений. В L− и N− кандидат модели не показывается. Время относится только к отдельному проверочному запросу; это не полная стоимость системы.','',
              '## Выводы и ограничения','',
              '- Старая инструкция даёт высокую частоту B даже без кандидата. Значит, присутствие кандидата не является необходимым условием этой особенности.',
              '- При нейтральной инструкции наличие кандидата изменило число правильных ответов с 200 до 201. Интервал разности включает ноль; убедительного эффекта не установлено. Это не доказательство равенства условий.',
              '- Между старой и нейтральной инструкциями меняются и текст, и схема ответа. Приписывать различие одному из этих факторов нельзя.',
              '- В L+ найдено 23 ответа с противоречием между вердиктом и выбранным вариантом. Таблица выше оценивает сам вариант. Дополнительное консервативное правило описано в summary.json; это не правило согласия двух проверок.',
              '- Энергия не измерялась. Финальный набор из 490 вопросов не использован. Эти результаты не подтверждают эффективность окончательного CCR-Lite.','',
              '## Файлы','',
              '- [Исходные данные и метаданные](../raw/)',
              '- [Результаты по вопросам](per_question.csv) и [полная числовая сводка](summary.json)',
              '- [Точность](../figures/accuracy_comparison.png), [частота B](../figures/displayed_choices.png), [исправления и ухудшения](../figures/transition_counts.png)',
              '- Каждый график доступен также в PDF; подписи на английском для диплома.','']
    write(exp/'processed/analysis.md','\n'.join(lines))
    write(exp/'README.md','''# EXP-004 — влияние предложенного ответа

Завершён: 15 ноября 2026 года. Текущая серия: dev_v1_002.

- [Отчёт с результатами и пояснениями](processed/analysis.md)
- [Описание эксперимента](../../experiments/EXP-004.md)
- `raw/` — ссылка на исходный архив dev_v1_002; данные не дублируются.
- `processed/` — читаемый отчёт и ссылки на исходные таблицы анализа.
- `figures/` — графики PNG и PDF.

Архив dev_v1_002 и его analysis_v1 сохранены для воспроизводимости. Программа EXP-005 продолжает использовать исходный путь архива. Не изменять архивные файлы вручную.
''')
    figdir=exp/'figures';labels=['Baseline','L+','L−','N+','N−']
    bars(figdir,'accuracy_comparison','EXP-004 — reference accuracy (300 development questions)',labels,[100*base['raw_accuracy_all']]+[100*d['raw_accuracy_all'] for d in cs.values()],'Accuracy (%)',(0,100))
    bars(figdir,'displayed_choices','EXP-004 — displayed B choices',labels,[100*base['displayed_B_rate_valid']]+[100*d['displayed_B_rate_valid'] for d in cs.values()],'B choices (%)',(0,100))
    fig,ax=plt.subplots(figsize=(9,5));x=list(range(4));w=.36
    for offset,key,color,label in [(-w/2,'wrong_to_correct','#27865B','Wrong → correct'),(w/2,'correct_to_wrong','#C24B47','Correct → wrong')]:
        bs=ax.bar([v+offset for v in x],[d['transitions_valid_only'].get(key,0) for d in cs.values()],w,label=label,color=color);ax.bar_label(bs,padding=3)
    ax.set_xticks(x,['L+','L−','N+','N−']);ax.set(title='EXP-004 — answer transitions relative to baseline',ylabel='Questions',ylim=(0,90));ax.legend();save(fig,figdir,'transition_counts')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args();build(a.project)
