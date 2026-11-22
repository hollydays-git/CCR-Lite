"""Build a self-contained offline replay using exactly the shared gates and archive validation."""
import json
from pathlib import Path
from ccr_lite.demo import decisions, examples, questions, replay
from ccr_lite.method import archive

root=Path(__file__).resolve().parents[1]
qs=questions(root); data=replay(root);cases={}
for qid in sorted(qs):
    stem,opts=archive.split_question(qs[qid]["question"]); rec=data[qid]
    cases[qid]=dict(stem=stem,opts=opts,ref=qs[qid]["reference"],decisions=decisions(rec),
                    records={k:dict(request=v["request"],content=json.loads(v["raw"]),parsed=v["parsed"],seconds=v["seconds"],source=v["source"]) for k,v in rec.items()})
assets=dict(examples=examples(data,qs), cases=cases, layouts=archive.LAYOUTS)
template=(root/"app/replay_template.html").read_text()
out=root/"app/offline";out.mkdir(exist_ok=True)
(out/"index.html").write_text(template.replace("/*__ARCHIVE__*/",json.dumps(assets,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")))
print("Exported",len(cases),"questions;",assets["examples"])
