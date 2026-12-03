"""Render Report 006 from summary.json and its two PNG plots. Requires ReportLab and DejaVu fonts."""
import argparse
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak

def report(folder,filename):
    m=json.loads((folder/"summary.json").read_text());q=m["qwen"]
    for alias,font in [("Body","DejaVuSans"),("Bold","DejaVuSans-Bold"),("Head","DejaVuSerif-Bold")]:
        pdfmetrics.registerFont(TTFont(alias,"/usr/share/fonts/truetype/dejavu/"+font+".ttf"))
    pdfmetrics.registerFontFamily("Body",normal="Body",bold="Bold")
    ink=colors.HexColor("#18353A");accent=colors.HexColor("#17645F");muted=colors.HexColor("#456068")
    page=SimpleDocTemplate(str(filename),pagesize=A4,leftMargin=19*mm,rightMargin=19*mm,topMargin=18*mm,bottomMargin=18*mm,
        title="CCR-Lite Report 006 | Llama transfer check",author="Daniil Istomin")
    styles={k:ParagraphStyle(k,fontName=f,fontSize=s,leading=l,textColor=c,spaceAfter=a) for k,f,s,l,c,a in [
        ("eyebrow","Bold",9,13,accent,7),("title","Head",22,27,ink,10),("h","Bold",12,16,ink,5),
        ("body","Body",10,14.4,ink,8),("small","Body",8.5,12,muted,7)]}
    flow=[]
    def p(k,s):flow.append(Paragraph(s,styles[k]))
    def add_table(rows, widths):
        t=Table(rows,colWidths=[x*mm for x in widths],hAlign="LEFT");t.setStyle(TableStyle([
            ("FONTNAME",(0,0),(-1,-1),"Body"),("FONTNAME",(0,0),(-1,0),"Bold"),
            ("FONTSIZE",(0,0),(-1,-1),9),("TEXTCOLOR",(0,0),(-1,-1),ink),("ALIGN",(1,0),(-1,-1),"RIGHT"),
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#DFEBE8")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F2F6F5")]),
            ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
        flow.extend([t,Spacer(1,8)])
    def chart(name,h,caption):
        flow.append(Image(str(folder/name),width=160*mm,height=h*mm));p("small",caption)
    def pct(a,b):return f"{100*a/b:.1f}%" if b else "undefined"
    def prec(a):return "undefined" if a["precision"] is None else f"{100*a['precision']:.1f}%"
    net=m["correct"]-m["baseline"];n=m["n"];valid=m["baseline_valid"];changes=m["repairs"]+m["damages"]
    p("eyebrow","CCR-Lite   /   Progress Report 006   /   T3.1   /   2 December 2026")
    p("title","Does two-check verification transfer to Llama 3.2?")
    p("small","Daniil Istomin    ·    Supervisor Róbert Lakatos")
    p("body",f"Llama answered <b>{m['baseline']}/{n}</b> development questions correctly before verification and <b>{m['correct']}/{n}</b> afterwards. The frozen method repaired {m['repairs']} wrong answers and damaged {m['damages']} correct ones, a net change of <b>{net:+d} questions ({m['net_pp']:+.2f} percentage points)</b>.")
    p("h","Paired comparison on the same development questions")
    add_table([["Model","Baseline","After checks","Repairs","Damages","Change precision"]]+
        [[label,f"{z['baseline']}/300",f"{z['correct']}/300",z["repairs"],z["damages"],prec(z)] for label,z in [("Qwen 2.5 3B",q),("Llama 3.2 3B",m)]],[28,24,29,21,24,39])
    chart("paired_gain.png",47.3,"Figure 1. Net change in accuracy within each model. Bars show paired 95% group-bootstrap intervals. The dashed line marks the development gain benchmark of +3 percentage points.")
    lo,hi=m["ci"]
    interval_text = "The interval includes zero." if lo <= 0 <= hi else "The interval lies entirely above zero." if lo > 0 else "The interval lies entirely below zero."
    p("h","Interpretation")
    p("body",f"Llama’s accuracy changed from {pct(m['baseline'],n)} to {pct(m['correct'],n)}. Its paired 95% interval for the gain was {lo:+.2f} to {hi:+.2f} pp. {interval_text} Of {changes} changed answers, {m['repairs']} were repairs ({prec(m)}). Llama {'met' if m['screen_pass'] else 'did not meet'} the original descriptive screen of ≥3 pp gain and strictly greater than 60% change precision.")
    p("body",f"Qwen met that screen at +4.67 pp and 75.0% change precision. The Qwen rule was selected on these development items. Both models finished at 210/300. Their gains are relative to their own baselines. The remaining T3.1 step is the same development test on a third model, provisionally Gemma 2 2B. All 490 independent evaluation items remain reserved.")
    flow.append(PageBreak())
    p("eyebrow","T3.1   /   Presentation and decision behaviour")
    p("title","What happened when the options swapped?")
    counts=m["layout_counts"]
    def num(l):return counts.get(l,{}).get("B",0)
    def denom(l):return sum(counts.get(l,{}).get(k,0) for k in ("A","B"))
    p("body",f"With the original order, Llama’s verifier chose the displayed B label on {num('O')}/{denom('O')} valid responses ({pct(num('O'),denom('O'))}). In the swapped order it chose B on {num('S')}/{denom('S')} ({pct(num('S'),denom('S'))}). Swapping attaches B to the other option text.")
    if all(2*num(l)>denom(l)>0 for l in ("O","S")):
        preference = "also chose B more often than A in both layouts"
    elif all(2*num(l)<denom(l) for l in ("O","S")):
        preference = "chose A more often than B in both layouts"
    else:
        preference = "showed no consistent majority label across layouts"
    p("body",f"Qwen chose B on 72.3% of original-layout and 69.3% of swapped-layout checks. Llama {preference}. Its original-layout baseline chose B on {m['baseline_B']}/{valid} valid choices. After verification, {m['final_B']}/{valid} answers selected the option originally labelled B.")
    chart("displayed_B.png",57.5,"Figure 2. Displayed B choices among valid verifier replies. The dashed line marks 50%. Qwen frequencies come from the frozen EXP-006 legacy arm.")
    pairs=m["displayed_pairs"];both=sum(pairs.values());agree=pairs.get("AB",0)+pairs.get("BA",0)
    p("h","Same letter or same meaning")
    p("body",f"Among {both} pairs with two valid checks, {pairs.get('BB',0)} selected B twice and {pairs.get('AA',0)} selected A twice. Picking the same letter twice in these layouts selects different meanings. The two checks selected the same meaning on {agree}/{both} pairs. These frequencies describe label use in this task and do not isolate its cause.")
    decisions=m["decisions"]
    add_table([["Decision on original candidate","Questions"],
        ["Replaced with agreed alternative",decisions.get("accepted",0)],["Both checks retained the candidate",decisions.get("unchanged",0)],
        ["Checks disagreed on meaning",decisions.get("disagreement",0)],["Incoherent verdict or choice",decisions.get("incoherent",0)],
        ["Invalid required verifier response",decisions.get("invalid",0)],["Invalid baseline",decisions.get("invalid_baseline",0)]],[122,41])
    p("small","Exclusive decision categories use the frozen gate’s precedence. Invalid baseline is handled first, followed by invalid checks, incoherence, disagreement and agreement. Reported verifier letter frequencies include valid choices even if a legacy verdict was incoherent.")
    flow.append(PageBreak())
    p("eyebrow","T3.1   /   Protocol and evidence")
    p("title","Execution, scoring and limits")
    p("h","One model generated and checked its own candidates")
    p("body","For each of 300 development IDs, Llama produced an original-layout A/B response. Each valid candidate entered two fresh legacy-prompt checks in fixed order O then S. Both received the same candidate meaning; the swapped layout remapped its letter. The frozen gate replaces a candidate only when both coherent checks select the same alternative. Each model call received a new message history. References entered only the subsequent scoring step.")
    p("body",f"{valid}/300 original replies met the unchanged strict A/B format. The {300-valid} invalid original answers scored incorrect before and after ({m['invalid_punctuation_only']} consisted of one letter plus a period or closing parenthesis); they account for {2*(300-valid)} skipped verifier calls. Within the {valid} valid-baseline cases, accuracy went from {pct(m['baseline'],valid)} to {pct(m['correct'],valid)}. The primary percentages on page 1 retain all 300 questions.")
    p("h","Measured model-call time")
    times=m["time_s"]
    add_table([["Request type","Completed calls","Total seconds"],["Unscored warm-up",1,f"{m['warmup_s']:.1f}"],
        ["Baseline",300,f"{times['baseline_s']:.1f}"],["Legacy, original layout",valid,f"{times['O_s']:.1f}"],
        ["Legacy, swapped layout",valid,f"{times['S_s']:.1f}"],["Scored calls combined",m['calls'],f"{times['total_s']:.1f}"]],[82,44,37])
    p("body",f"Median total call time per development item was {m['median_item_s']:.2f} s, including cases with skipped checks. Timing excludes bookkeeping and warm-up. Energy consumption was not measured.")
    p("h","Runtime and uncertainty")
    p("body",f"The run used Llama 3.2 3B Instruct, Q4_K_M, Ollama 0.34.4, context 4096, seed 42, temperature 0 and num_gpu 99. The model was fully resident on the {m['gpu'].split(',')[0]} at every recorded question boundary. Question order was shuffled with seed 6006. Confidence intervals resample all {m['groups']} question groups with replacement 10,000 times (seed 6006).")
    p("small","Model digest: "+m["digest"][:32]+" "+m["digest"][32:]+". Source archive: results/t3_1_llama/run_001. The processed table contains both choices and verdicts, decision reasons and call latencies. Qwen’s historical runs used archived candidates and a different within-item schedule; cross-model timing and causal model comparisons require further controls.")
    def footer(canvas,doc):
        canvas.setFont("Body",8);canvas.setFillColor(muted);canvas.drawRightString(A4[0]-19*mm,11*mm,f"CCR-Lite  /  Llama transfer   ·   {doc.page}")
    page.build(flow,onFirstPage=footer,onLaterPages=footer)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);p.add_argument("pdf",type=Path)
    a=p.parse_args()
    a.pdf.parent.mkdir(parents=True, exist_ok=True)
    report(a.folder,a.pdf)
