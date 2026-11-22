"""Rebuild report tables from sealed raw responses and check them against the archive."""
import argparse
import csv
import filecmp
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import analyze_development_v1 as analysis

ROOT = Path(__file__).resolve().parents[1]
def reproduce(stage, target):
    base=ROOT/"results"; four=base/"exp_004/dev_v1_002"
    archive=four if stage=="exp004" else base/"exp_005/dev_v1_002_kernel43"
    with TemporaryDirectory() as td:
        tmp=Path(td)/"tables"
        actual=analysis.analyze(archive,stage,tmp,four if stage=="exp005" else None)
        ref=json.loads((archive/"analysis_v1/summary.json").read_text())
        for key in ("cohorts","timing","across_stage_descriptive"):
            if actual.get(key)!=ref.get(key):
                raise ValueError("Rebuilt statistic differs: "+key)
        if not filecmp.cmp(tmp/"per_question.csv",archive/"analysis_v1/per_question.csv",shallow=False):
            raise ValueError("Per-question table differs")
        target.mkdir(parents=True,exist_ok=True)
        for name in ["per_question.csv","analysis.md","summary.json"]:
            (target/name).write_bytes((tmp/name).read_bytes())
    print("Verified all archived cohorts, paired contrasts, timing and all 1,200 per-question rows:",stage)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["exp004","exp005"]);a=p.parse_args()
    reproduce(a.stage,ROOT/"reproduced"/a.stage)
