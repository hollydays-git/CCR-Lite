"""Capture five minutes of simultaneous package energy and discrete-GPU power."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
import time

def collect(out):
    pkg = Path("/sys/class/powercap/intel-rapl:0")
    if pkg.joinpath("name").read_text().strip()!="package-0": raise ValueError("Unexpected RAPL domain")
    counter=pkg/"energy_uj"; previous=int(counter.read_text())
    wrap=int((pkg/"max_energy_range_uj").read_text())
    def gpu():
        value=float(subprocess.check_output(["nvidia-smi","-i","0","--query-gpu=power.draw","--format=csv,noheader,nounits"],text=True,timeout=2))
        if not math.isfinite(value) or value<0:raise ValueError("Unavailable GPU watts")
        return value
    gpu()
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",newline="") as f:
        w=csv.writer(f);w.writerow(["monotonic_s","cpu_energy_uj","cpu_delta_uj","gpu_w","sample_read_s"])
        start=time.monotonic();times=[]
        for i in range(601):
            time.sleep(max(0,start+i*0.5-time.monotonic()))
            t=time.monotonic();current=int(counter.read_text());watts=gpu();end=time.monotonic()
            w.writerow([round(t-start,6),current,(current-previous)%wrap,watts,round(end-t,6)])
            f.flush();previous=current;times.append(t)
        gaps=[b-a for a,b in zip(times,times[1:])]
        if max(gaps)>1 or times[-1]-times[0]<299.9:raise ValueError("Sampling coverage failed; preserve log as incomplete")
        print("Complete, 601 valid paired readings. Maximum gap (s):",max(gaps))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);collect(p.parse_args().output)
