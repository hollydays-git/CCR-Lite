from pathlib import Path
import json
import time
import streamlit as st
import pandas as pd
import run_development_v1 as archive
from ccr_lite.demo import (
    ARCHIVES, GATE_REASONS, ROSTER, SELECTED, decisions, examples, live, model_for, questions, replay,
)
from ccr_lite.method import score

ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title="CCR-Lite | Verification lab",layout="wide")
st.title("CCR-Lite verification lab")
st.caption("Compare a model’s first answer with independent checks on the same binary question.")
qs=questions(ROOT)
mode=st.sidebar.radio("Response source",["Archived replay","Live Ollama"])
archived = mode == "Archived replay"
name = st.sidebar.selectbox("Model", list(ARCHIVES if archived else ROSTER))
client=archive.Ollama("http://127.0.0.1:11434")
data = replay(ROOT, name) if archived else {}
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
if archived:
    st.caption(f"{name} · {ARCHIVES[name]} · {q['id']}")
stem, texts = archive.split_question(q["question"])
st.subheader(stem)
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
def label(answer):
    return {"X": "A", "Y": "B", None: "Invalid"}[answer]


def layout_table(checks, layouts):
    rows = []
    for layout in layouts:
        first, second = archive.LAYOUTS[layout]
        parsed = checks[layout]["parsed"]
        rows.append({
            "Layout": layout,
            "First option": f"{first[0]}) {texts[first[1]]}",
            "Second option": f"{second[0]}) {texts[second[1]]}",
            "Chosen label": parsed.get("answer_displayed", "Invalid"),
            "Chosen text": texts.get(parsed.get("answer_canonical"), "Invalid"),
        })
    st.table(rows)


def batch_comparison(n):
    series = []
    by_method = {}
    table = st.empty()
    chart = st.empty()
    for j, qid in enumerate(sorted(qs)[:n], 1):
        if archived:
            batch = {model: replay(ROOT, model)[qid] for model in ARCHIVES}
        else:
            result = live(client, qs[qid], model_for(client, name))
            logged(result, "batch")
            batch = {name: result}
        gold = {"A": "X", "B": "Y"}[qs[qid]["reference"]]
        for model, calls in batch.items():
            answers = decisions(calls)
            base = answers["Baseline"][0]
            methods = ("Baseline", "Legacy · O", SELECTED) if archived else answers.keys()
            for method in methods:
                key = f"{model} · {method}" if archived else method
                by_method.setdefault(key, []).append((base, answers[method][0], gold))
                stats = score(by_method[key])
                series.append(dict(question=j, method=key, accuracy=stats["correct"] / j))
        if archived and j < n:
            continue
        rows = []
        for method, samples in by_method.items():
            stats = score(samples)
            rows.append({"Method": method, "Correct": f"{stats['correct']}/{j}",
                         "Accuracy": f"{stats['correct']/j:.1%}", "Gain (pp)": f"{stats['net_pp']:+.2f}",
                         "Repairs": stats["repairs"], "Damages": stats["damages"],
                         "Final B": f"{stats['final_B_rate']:.1%}"})
        table.dataframe(pd.DataFrame(rows), hide_index=True)
        chart.line_chart(pd.DataFrame(series).pivot(index="question", columns="method", values="accuracy"))


if records:
    answers = decisions(records)
    final, reason = answers[SELECTED]
    top = st.columns(4)
    top[0].metric("Baseline", label(answers["Baseline"][0]))
    top[1].metric("Final choice", label(final))
    top[2].metric("Gate decision", reason.replace("_", " ").capitalize())
    if "reference" in q:
        correct = label(final) == q["reference"]
        top[3].metric("Reference", f"{q['reference']} · " + ("correct" if correct else "incorrect"))
    st.write(GATE_REASONS[reason])
    if final is None:
        st.code(json.loads(records["baseline"]["raw"])["message"]["content"])
    else:
        st.write(texts[final])
    labels = {"baseline": "Baseline", "O": "Legacy · original", "S": "Legacy · swapped",
              "N+": "Neutral · original", "NS": "Neutral · swapped"}
    elapsed = sum(call["seconds"] for call in records.values())
    st.caption(f"{len(records)} calls · {elapsed:.2f} s total model-call time · Energy unmeasured")
    tab1, tab2, tab3 = st.tabs(["Decision trace", "Label and position bias", "Batch comparison"])
    with tab1:
        for stage, title in labels.items():
            if stage not in records:
                continue
            call = records[stage]
            parsed = call["parsed"]
            choice = parsed.get("answer_displayed", "Invalid")
            meaning = texts.get(parsed.get("answer_canonical"), "")
            with st.expander(f"{title} · {choice} · {call['seconds']:.3f} s"):
                st.write(meaning)
                st.caption(call["source"])
                st.caption("Exact request")
                st.json(call["request"])
                st.caption("Raw response")
                st.code(call["raw"], language="json", wrap_lines=True)
                st.caption("Parsed answer")
                st.json(parsed)
    with tab2:
        if archived:
            if "O" in records:
                st.caption("O uses the original order. S swaps the two option texts.")
                layout_table(records, ("O", "S"))
            else:
                st.info(GATE_REASONS[reason])
        else:
            if st.button("Compare all four layouts"):
                try:
                    checks = live(client, q, model_for(client, name), bias=True)
                    logged(checks, "bias")
                    st.session_state["bias"] = checks
                except Exception as error:
                    st.error(str(error))
            if "bias" in st.session_state:
                layout_table(st.session_state["bias"], archive.LAYOUTS)
    with tab3:
        n = st.number_input("Development questions", 1, len(qs), len(qs) if archived else 5, key=mode)
        if archived:
            st.caption("Both models use the same questions in ID order. Invalid baselines count as incorrect. Final B uses all questions.")
        if archived or st.button("Run batch comparison"):
            try:
                batch_comparison(n)
            except Exception as error:
                st.error(str(error))
else:
    st.info("Run the question to see the answers and decision trace.")
