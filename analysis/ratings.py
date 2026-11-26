import argparse
from collections import Counter
import csv
from pathlib import Path

def read(path):
    rows=list(csv.DictReader(path.open()))
    labels={r["id"]:r["independent_label"].strip().upper() for r in rows}
    allowed={"A","B","BOTH","NEITHER","UNCLEAR"}
    if not (len(labels)==len(rows)==12 and set(labels.values())<=allowed and all(r["reason_or_source"].strip() for r in rows)):
        raise ValueError("Twelve independent ratings with reasons are required per reviewer.")
    return labels
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("first",type=Path);p.add_argument("second",type=Path);a=p.parse_args()
    x,y=read(a.first),read(a.second)
    if x.keys()!=y.keys() or a.first.samefile(a.second):raise ValueError("Use two distinct forms covering the same twelve IDs")
    pairs=Counter((x[i],y[i]) for i in x); n=len(x)
    obs=sum(v for (k,l),v in pairs.items() if k==l)/n
    cx,cy=Counter(x.values()),Counter(y.values());exp=sum(cx[k]*cy[k] for k in cx)/(n*n)
    print("n",n,"observed",obs,"expected",exp,"kappa",(obs-exp)/(1-exp) if exp!=1 else "undefined")
    print(dict(pairs))
