"""Regenerate presentation tables and figures of Report 003 in an isolated copy."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import present_development_v1
import present_exp005
import analyze_development_v1 as a

root=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as td:
    tmp=Path(td)
    for name in ("base_dev_v1","exp_004","exp_005"):
        dest=tmp/"results"/name;dest.mkdir(parents=True)
        for source in (root/"results"/name).glob("dev_v1*"):
            shutil.copytree(source,dest/source.name,symlinks=True)
    for name,sub in [("exp004","exp_004/dev_v1_002"),("exp005","exp_005/dev_v1_002_kernel43")]:
        archive=tmp/"results"/sub
        fresh=tmp/"rebuilt"/name
        a.analyze(archive,name,fresh,tmp/"results/exp_004/dev_v1_002" if name=="exp005" else None)
        for file in fresh.iterdir():shutil.copy2(file,archive/"analysis_v1"/file.name)
    present_development_v1.build(tmp);present_exp005.build(tmp)
    for name in ["base_dev_v1","exp_004","exp_005"]:
        for kind in ["processed","figures"]:
            dest=root/"reproduced/report003"/name/kind
            shutil.copytree(tmp/"results"/name/kind,dest,dirs_exist_ok=True)
