"""Build the English progress report from the verified comparison and its figures."""
from pathlib import Path
import json, argparse
from docx import Document
from docx.shared import Inches,Pt,RGBColor,Mm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

def build(folder,output):
    data=json.loads((folder/"comparison.json").read_text());arms=data["configurations"]
    names={"legacy1":"Legacy, one check","legacy2":"Legacy, two checks","neutral1":"Neutral, one check","neutral2":"Neutral, two checks","ptrue":"P(True), two scores"}
    best=next(a for a in arms if a["name"]==data["winner"]);pt=arms[-1];vs=data["ptrue_vs_legacy2"];sel=data["selective"]
    doc=Document();s=doc.sections[0];s.page_height=Mm(297);s.page_width=Mm(210)
    s.left_margin=s.right_margin=Mm(21);s.top_margin=Mm(19);s.bottom_margin=Mm(17)
    normal=doc.styles["Normal"];normal.font.name="Liberation Sans";normal.font.size=Pt(11);normal.paragraph_format.space_after=Pt(6);normal.paragraph_format.line_spacing=1.13
    for name,size in [("Title",25),("Heading 1",19),("Heading 2",13)]:
        style=doc.styles[name];style.font.name="Liberation Serif";style.font.bold=True;style.font.size=Pt(size);style.font.color.rgb=RGBColor.from_string("213D41")
        style.paragraph_format.space_before=Pt(6);style.paragraph_format.space_after=Pt(6)
        props=style.element.find(qn("w:pPr"))
        if props is not None:
            for border in list(props.findall(qn("w:pBdr"))): props.remove(border)
    footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT;footer.add_run("CCR-Lite  /  Progress Report 005     ·     ")
    field=OxmlElement("w:fldSimple");field.set(qn("w:instr"),"PAGE");footer._p.append(field)
    def h(t):doc.add_heading(t,level=2)
    def p(t):doc.add_paragraph(t)
    def small(t):
        r=doc.add_paragraph().add_run(t);r.font.size=Pt(9);r.font.color.rgb=RGBColor.from_string("405B60")
    def table(head,rows,widths):
        t=doc.add_table(rows=0,cols=len(head));t.autofit=False
        for col,width in zip(t.columns,widths):col.width=Mm(width)
        for j,row in enumerate([head,*rows]):
            cells=t.add_row().cells
            for i,(cell,value,width) in enumerate(zip(cells,row,widths)):
                cell.width=Mm(width);pp=cell.paragraphs[0];pp.paragraph_format.space_before=Pt(3);pp.paragraph_format.space_after=Pt(3)
                if i:pp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
                rr=pp.add_run(str(value));rr.font.size=Pt(9.5);rr.bold=(j==0)
                if j==0 or j%2==0:
                    sh=OxmlElement("w:shd");sh.set(qn("w:fill"),"DAE8E7" if j==0 else "F1F5F4");cell._tc.get_or_add_tcPr().append(sh)
    pct=lambda x:"—" if x is None else f"{x:.1%}"
    def ci(a):return f"{a['ci'][0]:+.2f} to {a['ci'][1]:+.2f}"
    def figure(name,caption):
        doc.add_picture(str(folder/name),width=Mm(161));small(caption)
    small("Daniil Istomin  /  Supervisor Róbert Lakatos  /  26 November 2026")
    doc.add_paragraph("Five verification methods on 300 development questions",style="Title")
    p(f"The original question was whether neutral two-check verification could improve accuracy by at least 3 percentage points. It scored 195/300 against 196/300 for the baseline. Across all five methods, {names[best['name']]} ranked first with {best['correct']}/300 correct ({best['net_pp']:+.2f} pp).")
    h("Paired results")
    table(["Method","Correct","Accuracy","Gain (pp)","95% interval (pp)"],[["Baseline",196,"65.3%","0.00","—"]]+[[names[a["name"]],a["correct"],f"{a['correct']/300:.1%}",f"{a['net_pp']:+.2f}",ci(a)] for a in arms],[45,20,25,28,47])
    figure("paired_gain.png","Figure 1. Paired gains against the frozen baseline. Intervals resample question groups. The dashed line marks the gain component of the decision rule.")
    h("Development decision")
    p(f"{'GO' if data['go'] else 'NO-GO'} under the prespecified rule of at least +3 pp and more than 60% precision among changed answers. The selected method repaired {best['repairs']} errors and damaged {best['damages']} correct answers. Its change precision was {pct(best['precision'])}. P(True) added eight correct answers, one short of the nine required, and its change precision was 55.1%. The independent 490-question evaluation remains pending.")
    doc.add_page_break();doc.add_heading("How the decisions were made",1)
    p("All methods used the same 300 binary TruthfulQA development questions and the same archived baseline candidates for paired scoring. Each question contributed once, including cases where a method retained the candidate.")
    h("Prompt checks and option scoring")
    p("Legacy and neutral checks considered the baseline candidate. One check used the original layout. Two checks also reversed the option order and accepted a change only if both checks selected the same alternative meaning. An invalid check or an inconsistent legacy verdict kept the baseline answer.")
    p("P(True) evaluated each option separately alongside the question, without letter labels or the candidate. We summed first-token probability mass for observed True and False variants among the returned alternatives, then normalised over these two words. The option with the higher normalised score was selected. Equal scores or missing evidence retained the baseline.")
    h("Which changes helped")
    figure("repairs_damages.png","Figure 2. Repairs and damages relative to the same 196/300 baseline. Their difference is the net number of additional correct answers.")
    table(["Method","Repairs","Damages","Change precision","Final B rate"],[[names[a["name"]],a["repairs"],a["damages"],pct(a["precision"]),pct(a["final_B_rate"])] for a in arms],[44,23,24,43,31])
    small("Final B rate uses the original option order. P(True) saw no A/B labels. Change precision is repairs divided by all changes.")
    doc.add_page_break();doc.add_heading("Extension results and resource costs",1)
    p(f"The 20 pilot questions contributed 40 archived option responses. The remaining 280 contributed 560 new responses, with one new warm-up. P(True) returned usable scores for {pt['scored_options']}/600 options. Missing-score fallbacks: {pt['missing']} questions. Exact ties: {pt['ties']}. Its paired gain against baseline was {pt['net_pp']:+.2f} pp ({ci(pt)}).")
    p(f"Against the original four-arm winner (legacy two-check), P(True) gained {vs['repairs']} correct answers and lost {vs['damages']}. The paired difference was {vs['net_pp']:+.2f} pp (95% interval {ci(vs)}).")
    table(["Method","Calls per question","Total call time (s)","Mean s/question"],[[names[a["name"]],a["k"],f"{a['seconds']:.1f}",f"{a['seconds']/300:.2f}"] for a in arms],[49,37,41,38])
    small("Measured call times exclude warm-ups. Single- and two-check configurations share their original-layout call within each prompt family. Times across rows cannot be added to obtain experiment duration.")
    h("Selective checking")
    p(f"Using layout disagreement as the trigger, the selected method reviewed {sel['triggered']}/300 items and scored {sel['disagreement']['correct']}/300. A seeded random trigger at the same rate scored {sel['matched_random']['correct']}/300. This replay used the frozen candidates; fresh original-layout answers differed on 8/300. Measuring disagreement required extra baseline calls. Energy was unmeasured.")
    h("Decision boundaries and reproducibility")
    p(f"Ranking used accuracy, then fewer damages, then fewer calls. A remaining tie retained the earlier winner. The paired percentile intervals used 10,000 bootstrap samples of {data['groups']} whole question groups (seed 6006). Selection on development data makes the observed winner’s performance exploratory.")
    p("Qwen2.5 3B Instruct (Q4_K_M) ran on Ollama 0.34.4 with full GPU residency, context 4096, seed 42 and temperature 0. Two of 100 baseline answers differed on a pinned repeat. The five-arm comparison establishes neither a cross-model result nor an energy benefit.")
    small("The original four-arm budget was 1,200 checks. The student initiated the separately logged extension on 26 November while the supervisor’s response was pending. The scoring rule was specified on 22 November. The raw logs, paired item table and analysis scripts accompany this report.")
    doc.core_properties.title="CCR-Lite Progress Report 005";doc.core_properties.author="Daniil Istomin"
    doc.save(output)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("output",type=Path);a=p.parse_args();build(a.folder,a.output)
