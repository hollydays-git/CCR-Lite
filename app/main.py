from pathlib import Path
import json
import os
import time
import streamlit as st
import pandas as pd
import run_development_v1 as archive
from ccr_lite.demo import questions,replay,examples,model_for,live,decisions,ROSTER
from ccr_lite.method import score

ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title="CCR-Lite | Verification lab",layout="wide")
st.title("CCR-Lite verification lab")
st.caption("Compare a model’s first answer with independent checks on the same binary question.")
qs=questions(ROOT)
mode=st.sidebar.radio("Response source",["Archived replay","Live Ollama"])
name=st.sidebar.selectbox("Model",list(ROSTER),disabled=mode=="Archived replay")
client=archive.Ollama("http://127.0.0.1:11434")
data=replay(ROOT) if mode=="Archived replay" else {}
meeting=examples(data,qs) if data else {"Correct answer changed to B":"tqa-0768aea047bb0edb","Gate prevents damage":"tqa-0a71038a623e5583","Gate repairs an error":"tqa-131600553b69f574"}
options=list(meeting)+["Development question"]
if not data:options.append("Custom binary question")
kind=st.sidebar.selectbox("Question source",options)
if kind=="Custom binary question":
    stem=st.text_input("Question");x=st.text_input("First option");y=st.text_input("Second option")
    q=dict(id="custom",question=f"{stem}\n\nA) {x}\nB) {y}\n\nAnswer with A or B only.")
    if not all([stem.strip(),x.strip(),y.strip()]) or x==y:st.info("Enter a question and two different options.");st.stop()
else:
    ids=sorted(qs)
    idx=st.sidebar.selectbox("Development ID",ids) if kind=="Development question" else meeting[kind]
    q=qs[idx]
stem,texts=archive.split_question(q["question"]);st.subheader(stem)
left,right=st.columns(2);left.info("A · "+texts["X"]);right.info("B · "+texts["Y"])
key=(mode,name,q["id"],q["question"])
if st.session_state.get("case")!=key:
    st.session_state["case"]=key;st.session_state.pop("records",None);st.session_state.pop("bias",None)
def logged(records,tag):
    path=ROOT/"demo_runs";path.mkdir(exist_ok=True)
    archive.append_event(path/"runs.jsonl",dict(time=archive.now(),mode=mode,model=name,id=q["id"],view=tag,records=records))
if data:
    records=data[q["id"]]
else:
    if st.button("Run baseline and verifiers",type="primary"):
        try:
            with st.spinner("Running five local calls…"):
                records=live(client,q,model_for(client,name));logged(records,"stepwise");st.session_state["records"]=records
        except Exception as e:st.error(str(e))
    records=st.session_state.get("records",{})
if records:
    answers=decisions(records);final,reason=list(answers.values())[-1]
    top=st.columns(3);top[0].metric("Final choice", "A" if final=="X" else "B");top[1].metric("Gate decision",reason)
    ref={"A":"X","B":"Y"}.get(q.get("reference"))
    if ref:top[2].metric("Reference",f"{q['reference']} · "+("correct" if final==ref else "incorrect"))
    st.write(texts[final])
    if data:st.caption("Replay uses the archived baseline, EXP-004 neutral O and EXP-005 legacy O/S. The replay gate follows the historical final-choice rule.")
    else:st.caption("The selected live method requires coherent legacy checks in O and S. The neutral gate is also available in the comparison.")
    tracekeys=["baseline","O","N+","S"] if data else ["baseline","O","N+","NS","S"]
    st.caption(f"{len(tracekeys)} "+("recorded" if data else "live")+" calls · "+f"{sum(records[k]['seconds'] for k in tracekeys):.2f} s model-call time · Energy unmeasured")
    tab1,tab2,tab3=st.tabs(["Decision trace","Label and position bias","Batch comparison"])
    with tab1:
        labels={"baseline":"Baseline","O":"Legacy verifier · O","N+":"Neutral verifier · O","NS":"Neutral verifier · S","S":"Legacy verifier · S"}
        for key in tracekeys:
            label=labels[key]
            r=records[key];v=r["parsed"]
            with st.expander(f"{label}  ·  {v.get('answer_displayed','invalid')}  ·  {r['seconds']:.3f} s"):
                st.caption("Exact request");st.json(r["request"]);st.caption("Raw response");st.code(r["raw"],language="json",wrap_lines=True)
                st.caption("Parsed answer");st.json(v)
    with tab2:
        if st.button("Compare all four layouts"):
            try:
                if data:st.session_state["bias"]=records
                else:
                    b=live(client,q,model_for(client,name),bias=True);logged(b,"bias");st.session_state["bias"]=b
            except Exception as e:st.error(str(e))
        if "bias" in st.session_state:
            rows=[]
            for layout,mapping in archive.LAYOUTS.items():
                v=st.session_state["bias"][layout]["parsed"]
                rows.append({"Layout":layout,"First":mapping[0][0]+") "+texts[mapping[0][1]],"Second":mapping[1][0]+") "+texts[mapping[1][1]],"Chosen label":v.get("answer_displayed"),"Chosen text":texts.get(v.get("answer_canonical"))})
            st.table(rows)
    with tab3:
        n=st.number_input("Development questions",1,300,5)
        if st.button("Run batch comparison"):
            try:
                series=[];by={};table=st.empty();chart=st.empty()
                for j,i in enumerate(sorted(qs)[:n],1):
                    r=data[i] if data else live(client,qs[i],model_for(client,name))
                    if not data:logged(r,"batch")
                    base=r["baseline"]["parsed"]["answer_canonical"];gold={"A":"X","B":"Y"}[qs[i]["reference"]]
                    for method,(a,_) in decisions(r).items():
                        by.setdefault(method,[]).append((base,a,gold));s=score(by[method])
                        series.append(dict(question=j,method=method,accuracy=s["correct"]/j,repairs=s["repairs"],damages=s["damages"],B_rate=s["final_B_rate"]))
                    frame=pd.DataFrame(series);table.dataframe(frame[frame.question==j],hide_index=True)
                    chart.line_chart(frame.pivot(index="question",columns="method",values="accuracy"))
            except Exception as e:st.error(str(e))
else:st.info("Run the question to see the answers and decision trace.")
