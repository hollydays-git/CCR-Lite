"""Rebuild Report 004 in a disposable directory; retain tables and figures separately."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as d:
    tmp=Path(d)
    shutil.copytree(root/"src",tmp/"src")
    for path in ["results/exp_001_r1/raw","results/exp_001/raw"]:
        shutil.copytree(root/path,tmp/path)
    subprocess.run([sys.executable,str(tmp/"src/analyze_exp001_r1.py")],cwd=tmp,check=True)
    raw=tmp/"results/exp_001_r1/raw/truthfulqa_results.csv"
    subprocess.run([sys.executable,str(tmp/"src/plot_experiment.py"),"--results",str(raw),"--output-dir",str(tmp/"results/exp_001_r1/figures"),"--experiment","EXP-001-R1","--dataset","TruthfulQA binary, 100 development questions"],cwd=tmp,check=True)
    out=root/"reproduced/report004"
    for folder in ("processed","figures"):
        shutil.copytree(tmp/"results/exp_001_r1"/folder,out/folder,dirs_exist_ok=True)
