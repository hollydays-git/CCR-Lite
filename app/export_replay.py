"""Generate the self-contained development replay from validated model calls."""
import json
from pathlib import Path

from ccr_lite.demo import ARCHIVES, GATE_REASONS, SELECTED, decisions, examples, questions, replay
from ccr_lite.method import archive


def build(root):
    qs = questions(root)
    items = {}
    for qid, question in sorted(qs.items()):
        stem, opts = archive.split_question(question["question"])
        items[qid] = dict(stem=stem, opts=opts, ref=question["reference"])

    models = {}
    for name, source in ARCHIVES.items():
        data = replay(root, name)
        cases = {}
        for qid, records in data.items():
            calls = {}
            for key in ("baseline", "O", "S"):
                if key in records:
                    record = records[key]
                    calls[key] = dict(request=record["request"], content=json.loads(record["raw"]),
                                      parsed=record["parsed"], seconds=record["seconds"], source=record["source"])
            cases[qid] = dict(decisions=decisions(records), records=calls)
        models[name] = dict(source=source, examples=examples(data, qs), cases=cases)

    assets = dict(models=models, questions=items, selected=SELECTED, reasons=GATE_REASONS,
                  layouts={key: archive.LAYOUTS[key] for key in ("O", "S")})
    template = (root / "app/replay_template.html").read_text()
    payload = json.dumps(assets, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return template.replace("/*__ARCHIVE__*/", payload.replace("<", "\\u003c"))


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = root / "app/offline/index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(root))
    print("Exported", ", ".join(ARCHIVES), "to", out)
