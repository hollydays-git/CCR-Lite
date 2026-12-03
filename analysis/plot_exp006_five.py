"""Plot paired gains and the two types of answer changes in EXP-006."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def plot(folder):
    configs=json.loads((folder/"comparison.json").read_text())["configurations"]
    names=["Legacy · one","Legacy · two","Neutral · one","Neutral · two","P(True)"]
    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"figure.facecolor":"white"})
    fig,ax=plt.subplots(figsize=(7.2,2.85))
    for i,a in enumerate(configs):
        val=a["net_pp"];lo,hi=a["ci"]
        ax.errorbar(val,i,xerr=[[val-lo],[hi-val]],fmt="o",color="#8d4427" if i==4 else "#145c61",capsize=4,lw=2)
    ax.axvline(0,color="#536368",lw=1);ax.axvline(3,color="#7c681e",ls="--",lw=1.2,label="GO gain threshold (+3 pp)")
    ax.set(yticks=list(range(5)),yticklabels=names,xlabel="Change in accuracy versus baseline (percentage points)",ylim=(4.6,-.6))
    ax.legend(fontsize=8,frameon=False,loc="upper center",bbox_to_anchor=(.55,1.19));ax.grid(axis="x",alpha=.15)
    fig.tight_layout();fig.savefig(folder/"paired_gain.png",dpi=200);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.2,2.95));y=np.arange(5)
    for off,key,color,label in [(-.18,"repairs","#277363","Wrong → correct"),(.18,"damages","#a75139","Correct → wrong")]:
        bar=ax.barh(y+off,[a[key] for a in configs],height=.32,color=color,label=label);ax.bar_label(bar,padding=3,fontsize=9)
    ax.set(yticks=y,yticklabels=names,ylim=(4.6,-.6),xlabel="Number of development questions");ax.set_xlim(0,max(max(a["repairs"],a["damages"]) for a in configs)*1.16)
    ax.legend(frameon=False,fontsize=9,loc="upper center",bbox_to_anchor=(.5,1.18),ncol=2);ax.grid(axis="x",alpha=.15);ax.set_axisbelow(True)
    fig.tight_layout();fig.savefig(folder/"repairs_damages.png",dpi=200);plt.close(fig)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);plot(p.parse_args().folder)
