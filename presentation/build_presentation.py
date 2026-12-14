"""Build the CSS 410 defense slides (PDF and image-based PowerPoint) from saved results."""
from pathlib import Path
import textwrap
from zipfile import ZipFile, ZIP_DEFLATED
import xml.sax.saxutils as xml

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation"
E2 = pd.read_csv(ROOT / "data/comparison/experiment2_summary.csv")
E1 = pd.read_csv(ROOT / "data/comparison/experiment1_summary.csv")
DIST = pd.read_csv(ROOT / "data/comparison/worker_distribution_comparison.csv")
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#14213D"
BLUE = "#3568C0"
TEAL = "#168C8C"
GOLD = "#E0A52B"
CORAL = "#D66B55"
GREEN = "#4A8B63"
INK = "#263449"
MUTED = "#66758A"
PALE = "#F4F7FB"
PALETTE = [BLUE, TEAL, GOLD, CORAL]
ALGORITHMS = ["ROUND_ROBIN", "LEAST_CONNECTIONS", "POWER_OF_TWO", "WEIGHTED_ROUND_ROBIN"]
SHORT = {"ROUND_ROBIN": "Round Robin", "LEAST_CONNECTIONS": "Least Connections",
         "POWER_OF_TWO": "Power of Two", "WEIGHTED_ROUND_ROBIN": "Weighted RR"}
SHORT_ABBR = {"ROUND_ROBIN": "RR", "LEAST_CONNECTIONS": "LC", "POWER_OF_TWO": "P2C", "WEIGHTED_ROUND_ROBIN": "WRR"}
WORKERS = ["worker-1", "worker-2", "worker-3"]
WORKER_COLORS = [BLUE, TEAL, GOLD]
SLIDE_SIZE = (13.333, 7.5)
SLIDE_PX = (1920, 1080)


def new_slide(title=None, section="CSS 410 · RESEARCH METHODOLOGY"):
    fig = plt.figure(figsize=SLIDE_SIZE, dpi=144, facecolor=PALE)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    if title:
        fig.text(.055, .955, section.upper(), color=TEAL, fontsize=11, weight="bold", va="center")
        fig.text(.055, .895, title, color=NAVY, fontsize=27, weight="bold", va="center")
        ax.plot([.055, .945], [.80, .80], color="#D8E1EC", lw=1.2, transform=ax.transAxes)
    return fig, ax


def footer(fig, n, source=""):
    fig.text(.055, .025, source, color=MUTED, fontsize=8, va="bottom")
    fig.text(.945, .025, f"LOAD BALANCING BENCHMARK  ·  {n:02d}", color=MUTED,
             fontsize=8, ha="right", va="bottom")


def card(ax, x, y, w, h, title, body, color=BLUE, title_size=15, body_size=12):
    patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.018",
                           transform=ax.transAxes, facecolor="white", edgecolor="#E0E7F0", lw=1.1)
    ax.add_patch(patch)
    ax.add_patch(FancyBboxPatch((x, y+h-.012), w, .012, boxstyle="round,pad=0,rounding_size=0.006",
                                transform=ax.transAxes, facecolor=color, edgecolor=color))
    ax.text(x+.025, y+h-.055, title, transform=ax.transAxes, color=NAVY,
            fontsize=title_size, weight="bold", va="top")
    wrap_width=max(24, int(w*1700/max(body_size, 1)))
    body="\n".join(textwrap.fill(line, width=wrap_width) if line.strip() else "" for line in body.split("\n"))
    ax.text(x+.025, y+h-.115, body, transform=ax.transAxes, color=INK,
            fontsize=body_size, va="top", linespacing=1.4)


def slide1():
    fig, ax = new_slide(None)
    ax.set_facecolor(PALE)
    ax.text(.075, .83, "CSS 410  ·  RESEARCH METHODOLOGY", transform=ax.transAxes,
            color=TEAL, fontsize=14, weight="bold")
    ax.text(.075, .68, "How should a load balancer\ndistribute different work\nto different workers?",
            transform=ax.transAxes, color=NAVY, fontsize=34, weight="bold", va="top", linespacing=1.2)
    ax.text(.078, .30, "Evaluating four algorithms under uniform and non-uniform workloads",
            transform=ax.transAxes, color=INK, fontsize=17, va="center")
    ax.text(.078, .23, "A real HTTP benchmark with three independent backend workers",
            transform=ax.transAxes, color=MUTED, fontsize=13, va="center")
    # Simple three-worker motif
    for i, (lab, col) in enumerate(zip(["FAST", "MEDIUM", "SLOW"], [TEAL, BLUE, GOLD])):
        x=.70 + i*.085
        ax.add_patch(FancyBboxPatch((x,.38),.068,.16,boxstyle="round,pad=.012,rounding_size=.02",
                                    transform=ax.transAxes,facecolor="white",edgecolor=col,lw=2))
        ax.text(x+.034,.46,lab,transform=ax.transAxes,ha="center",va="center",fontsize=9,color=col,weight="bold")
    ax.text(.875,.585,"One load\nbalancer",transform=ax.transAxes,ha="center",fontsize=11,color=NAVY,weight="bold")
    ax.add_patch(FancyArrowPatch((.87,.55),(.75,.53),arrowstyle="->",mutation_scale=15,color=MUTED,transform=ax.transAxes))
    return fig


def slide2():
    fig, ax = new_slide("Why does the algorithm matter?", "01 · THE RESEARCH IDEA")
    card(ax,.06,.53,.42,.20,"Same number of requests ≠ same work",
         "A 50 ms request and a 500 ms request each count as one request.",BLUE,16,13)
    card(ax,.52,.53,.42,.20,"Same work ≠ same effort for every server",
         "A fast worker can finish sooner than a slow worker.",TEAL,16,13)
    ax.text(.08,.40,"The load balancer chooses who receives each request.",transform=ax.transAxes,
            fontsize=18,color=NAVY,weight="bold")
    ax.text(.08,.30,"If it sees only request order, it can miss both request cost and worker capacity.",
            transform=ax.transAxes,fontsize=14,color=INK)
    ax.text(.08,.24,"Research question",transform=ax.transAxes,color=TEAL,fontsize=12,weight="bold")
    ax.text(.08,.14,"How does workload distribution affect the performance\nof different load-balancing algorithms?",
            transform=ax.transAxes,color=NAVY,fontsize=15,weight="bold")
    return fig


def slide3():
    fig, ax = new_slide("What do we mean by workload?", "02 · WORKLOADS")
    card(ax,.06,.50,.40,.23,"Uniform workload","Every request asks for about 100 ms of worker time.\n\nLike a queue of similar-sized jobs.",BLUE,17,13)
    card(ax,.54,.50,.40,.23,"Non-uniform workload","Light 50 ms · 60%\nMedium 200 ms · 30%\nHeavy 500 ms · 10%",TEAL,17,13)
    # proportional colored request samples
    ax.text(.075,.40,"One illustrative batch",transform=ax.transAxes,fontsize=12,weight="bold",color=MUTED)
    left=.075; y=.30; total=.85
    segments=[(.60,BLUE,"Light  ·  6 requests"),(.30,GOLD,"Medium  ·  3"),(.10,CORAL,"Heavy  ·  1")]
    for fraction,color,label in segments:
        width=total*fraction
        ax.add_patch(FancyBboxPatch((left,y),width,.09,boxstyle="round,pad=.004,rounding_size=.008",
                                    transform=ax.transAxes,facecolor=color,edgecolor="white"))
        if width>.17: ax.text(left+width/2,y+.045,label,transform=ax.transAxes,ha="center",va="center",color="white",fontsize=10,weight="bold")
        left += width
    ax.text(.08,.17,"Bursty traffic (Experiment 1 only): request arrivals alternate between busy and quiet periods.",
            transform=ax.transAxes,color=INK,fontsize=12)
    ax.text(.08,.105,"Why it matters: active requests can hide the fact that one job costs much more than another.",
            transform=ax.transAxes,color=NAVY,fontsize=14,weight="bold")
    return fig


def slide4():
    fig, ax = new_slide("Four algorithms, four decision rules", "03 · ALGORITHMS")
    card(ax,.06,.51,.42,.23,"1 · Round Robin","Take the next healthy worker in turn.\n\nSimple; balances request counts, not capacity or active work.",BLUE,15,11.5)
    card(ax,.52,.51,.42,.23,"2 · Least Connections","Choose the worker with fewest active requests.\n\nAdapts to current activity; active count is only a proxy for remaining work.",TEAL,15,11.5)
    card(ax,.06,.22,.42,.23,"3 · Power of Two Choices","Sample two workers; choose the less active one.\n\nUses a small sample; candidate pairs use a configured seed.",GOLD,15,11.5)
    card(ax,.52,.22,.42,.23,"4 · Weighted Round Robin","Send requests in a configured ratio.\n\nFor Experiment 2: 5 : 3 : 2 to match modeled worker speeds.",CORAL,15,11.5)
    ax.text(.06,.12,"Every algorithm skips unhealthy workers and reserves active capacity before forwarding.",
            transform=ax.transAxes,color=NAVY,fontsize=12,weight="bold")
    return fig


def slide5():
    fig, ax = new_slide("What did the study test?", "04 · RESEARCH DESIGN")
    card(ax,.06,.49,.42,.25,"Experiment 1 · homogeneous","3 equal workers\n4 algorithms\nUniform, non-uniform, bursty\nConcurrency 8 and 24",BLUE,16,13)
    card(ax,.52,.49,.42,.25,"Experiment 2 · heterogeneous","Fast / medium / slow workers\nDelay factors 0.6 / 1.0 / 1.5\nWeights 5 / 3 / 2\nUniform and non-uniform",TEAL,16,13)
    ax.text(.08,.36,"Three questions",transform=ax.transAxes,color=TEAL,fontsize=12,weight="bold")
    qs=["Do algorithms differ when capacities are equal?",
        "How do request costs and worker speeds change performance?",
        "Which trade-offs appear in latency, throughput, and load distribution?"]
    for i,q in enumerate(qs):
        ax.text(.09,.29-i*.075,f"{i+1}.",transform=ax.transAxes,color=GOLD,fontsize=15,weight="bold")
        ax.text(.125,.29-i*.075,q,transform=ax.transAxes,color=INK,fontsize=14,va="center")
    ax.text(.08,.055,"Related foundations: balanced allocation [Azar et al., 1999]; power of two [Mitzenmacher, 2001]; heterogeneous servers [Gardner et al., 2021].",
            transform=ax.transAxes,color=MUTED,fontsize=9)
    return fig


def slide6():
    fig, ax = new_slide("The system sent real HTTP requests", "05 · IMPLEMENTED SYSTEM")
    # diagram boxes in normalized axes
    boxes=[(.05,.38,.19,.25,"Python workload\ngenerator","fixed seed +\nrequest sequence",BLUE),
           (.34,.38,.23,.25,"Spring Boot\nload balancer","4 strategies · health\nactive-request tracking",TEAL),
           (.72,.68,.21,.17,"Worker 1 · fast","factor 0.6 · weight 5",GREEN),
           (.72,.43,.21,.17,"Worker 2 · medium","factor 1.0 · weight 3",BLUE),
           (.72,.18,.21,.17,"Worker 3 · slow","factor 1.5 · weight 2",GOLD)]
    for x,y,w,h,title,body,col in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.012,rounding_size=.02",transform=ax.transAxes,
                                    facecolor="white",edgecolor=col,lw=2))
        ax.text(x+w/2,y+h*.68,title,transform=ax.transAxes,ha="center",va="center",fontsize=13,color=NAVY,weight="bold")
        ax.text(x+w/2,y+h*.32,body,transform=ax.transAxes,ha="center",va="center",fontsize=10,color=MUTED)
    ax.add_patch(FancyArrowPatch((.24,.505),(.34,.505),arrowstyle="->",mutation_scale=18,lw=2,color=MUTED,transform=ax.transAxes))
    for yy in [.765,.515,.265]:
        ax.add_patch(FancyArrowPatch((.57,.505),(.72,yy),arrowstyle="->",mutation_scale=17,lw=1.8,color=MUTED,transform=ax.transAxes))
    ax.text(.34,.28,"PostgreSQL · experiment metadata\nRedis · temporary health cache\nPrometheus / Grafana · monitoring",
            transform=ax.transAxes,color=INK,fontsize=12,linespacing=1.6)
    ax.text(.06,.105,"Each worker is a separate container; the router measures actual request latency and worker identity.",
            transform=ax.transAxes,color=NAVY,fontsize=12,weight="bold")
    return fig


def slide7():
    fig, ax = new_slide("How was the comparison kept fair?", "06 · EXPERIMENT PROTOCOL")
    rows=[("Algorithms","4: RR · LC · P2C · WRR"),("Conditions","Workload × concurrency × repetition"),
          ("Repetitions","3 per condition"),("Measured requests","300 per algorithm run"),
          ("Warm-up","30 requests, excluded from measurements"),("Pairing","Same delay sequence for all algorithms in a condition"),
          ("Order / randomness","Deterministic shuffle; seeded workload and P2C")]
    for i,(label,value) in enumerate(rows):
        y=.69-i*.075
        ax.add_patch(FancyBboxPatch((.07,y-.025),.24,.055,boxstyle="round,pad=.004,rounding_size=.008",transform=ax.transAxes,facecolor="#E6EDF6",edgecolor="none"))
        ax.text(.09,y,label,transform=ax.transAxes,color=NAVY,fontsize=12,weight="bold",va="center")
        ax.text(.34,y,value,transform=ax.transAxes,color=INK,fontsize=12,va="center")
    card(ax,.07,.105,.40,.13,"Experiment 1","4 × 3 workloads × 2 concurrency × 3 × 300 = 21,600 requests",BLUE,13,10.5)
    card(ax,.53,.105,.40,.13,"Experiment 2","4 × 2 workloads × 2 concurrency × 3 × 300 = 14,400 requests",TEAL,13,10.5)
    return fig


def slide8():
    fig, ax = new_slide("Experiment 2: no single latency winner", "07 · MEASURED RESULTS")
    conditions=[("Uniform · 8","uniform",8),("Uniform · 24","uniform",24),
                ("Non-uniform · 8","non_uniform",8),("Non-uniform · 24","non_uniform",24)]
    for idx,(label,work,c) in enumerate(conditions):
        x0=.07+(idx%2)*.46; y0=.50-(idx//2)*.30
        a=fig.add_axes([x0,y0,.39,.22])
        g=E2[(E2.workload==work)&(E2.concurrency==c)].groupby("algorithm").agg(mean=("mean_ms","mean"),sd=("mean_ms","std")).reindex(ALGORITHMS)
        bars=a.bar(range(4),g["mean"],yerr=g["sd"],capsize=3,color=PALETTE,edgecolor="white",linewidth=.7)
        a.set_xticks(range(4),["RR","LC","P2C","WRR"],fontsize=9);a.set_title(label,loc="left",fontsize=12,color=NAVY,weight="bold")
        a.set_ylabel("Mean latency (ms)",fontsize=8);a.tick_params(axis="y",labelsize=8);a.grid(axis="y",alpha=.2);a.set_axisbelow(True)
        a.spines[['top','right']].set_visible(False)
        for bar,val in zip(bars,g["mean"]): a.text(bar.get_x()+bar.get_width()/2,val+2,f"{val:.0f}",ha="center",va="bottom",fontsize=8,color=INK)
    ax.text(.07,.12,"LC led most metrics for non-uniform traffic at concurrency 8. WRR led mean latency at uniform/24 and non-uniform/24.",
            transform=ax.transAxes,fontsize=12,color=NAVY,weight="bold")
    ax.text(.07,.075,"Bars show means; whiskers show standard deviation across 3 runs. Small differences are not statistical proof.",
            transform=ax.transAxes,fontsize=10,color=MUTED)
    return fig


def slide9():
    fig, ax = new_slide("Equal request counts can mean unequal work", "08 · KEY FINDING")
    # Use the Experiment 2 all-condition mean worker shares.
    d=DIST[(DIST.experiment=="Experiment 2 (heterogeneous)")].groupby(["algorithm","worker_id"])[["request_share","simulated_processing_share"]].mean()
    a=fig.add_axes([.075,.22,.53,.50])
    algs=["ROUND_ROBIN","LEAST_CONNECTIONS","POWER_OF_TWO","WEIGHTED_ROUND_ROBIN"]
    values=[]; labels=[]
    for metric,label in [("request_share","Requests"),("simulated_processing_share","Modeled work")]:
        for algo in algs:
            values.append([float(d.loc[(algo,w),metric]) for w in WORKERS]); labels.append(f"{SHORT_ABBR[algo]}\n{'req' if label=='Requests' else 'work'}")
    bottoms=np.zeros(len(values))
    for wi,col in enumerate(WORKER_COLORS):
        vals=[v[wi] for v in values]
        a.bar(range(len(values)),vals,bottom=bottoms,color=col,label=f"Worker {wi+1}",width=.78)
        bottoms+=vals
    a.set_ylim(0,1.05);a.set_yticks([0,.25,.5,.75,1],["0%","25%","50%","75%","100%"]);a.set_xticks(range(len(labels)),labels,fontsize=8)
    a.set_title("Observed allocation across Experiment 2",loc="left",color=NAVY,fontsize=13,weight="bold");a.legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,-.21),frameon=False,fontsize=9)
    a.grid(axis="y",alpha=.15);a.set_axisbelow(True);a.spines[['top','right']].set_visible(False)
    card(ax,.65,.55,.29,.17,"Round Robin","33% of requests each; slow worker gets about 49% of modeled work.",CORAL,13,10.5)
    card(ax,.65,.32,.29,.17,"Weighted RR","50/30/20 requests; modeled work is nearly 33/33/34.",TEAL,13,10.5)
    ax.text(.65,.20,"E1 → E2 comparison",transform=ax.transAxes,color=TEAL,fontsize=12,weight="bold")
    ax.text(.65,.105,"Mean −1.5% · P95 +14.5%\nP99 +43.0% · Throughput +0.3%",
            transform=ax.transAxes,color=NAVY,fontsize=13,weight="bold",linespacing=1.5)
    ax.text(.65,.055,"E2 changes both capacity factors and WRR weights.",transform=ax.transAxes,color=MUTED,fontsize=9)
    return fig


def slide10():
    fig, ax = new_slide("What should we conclude?", "09 · ANSWER AND LIMITS")
    cards=[("Known, stable worker capacities","Weighted RR matched the configured capacity ratio and balanced modeled work.",TEAL),
           ("Variable request costs, concurrency 8","Least Connections led the measured performance point estimates.",BLUE),
           ("Equal-capacity baseline","Round Robin is simple and evenly distributes request counts.",GOLD)]
    for i,(title,body,col) in enumerate(cards): card(ax,.06+i*.30,.52,.27,.22,title,body,col,13,10.5)
    ax.text(.07,.40,"What this experiment does not prove",transform=ax.transAxes,color=CORAL,fontsize=13,weight="bold")
    limitations=["Only three repetitions; no significance tests or confidence intervals.",
                 "Worker capacity was modeled with sleep multipliers, not CPU measurements.",
                 "Only one router; bursty heterogeneous traffic was not tested."]
    for i,t in enumerate(limitations):
        ax.text(.085,.33-i*.065,"•  "+t,transform=ax.transAxes,color=INK,fontsize=12,va="center")
    ax.text(.07,.095,"Final answer: choose for the workload and objective—there is no universal winner in these results.",
            transform=ax.transAxes,color=NAVY,fontsize=15,weight="bold")
    return fig


BUILDERS=[slide1,slide2,slide3,slide4,slide5,slide6,slide7,slide8,slide9,slide10]


def esc(s): return xml.escape(s, {'"':'&quot;'})


def pptx_from_pngs(images, output):
    """Create a standards-based 16:9 PPTX with one full-slide image per slide."""
    W,H=12192000,6858000
    files={}
    files['[Content_Types].xml']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>','<Default Extension="png" ContentType="image/png"/>',
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>']
    for i in range(len(images)): files['[Content_Types].xml'].append(f'<Override PartName="/ppt/slides/slide{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
    files['[Content_Types].xml'].append('</Types>')
    files['_rels/.rels']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>']
    sld_ids=''.join(f'<p:sldId id="{255+i}" r:id="rId{i+2}"/>' for i in range(len(images)))
    files['ppt/presentation.xml']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">',
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>',f'<p:sldIdLst>{sld_ids}</p:sldIdLst>',
        f'<p:sldSz cx="{W}" cy="{H}" type="screen16x9"/><p:notesSz cx="6858000" cy="9144000"/><p:defaultTextStyle/></p:presentation>']
    rels=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
          '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>']
    rels += [f'<Relationship Id="rId{i+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i+1}.xml"/>' for i in range(len(images))]
    rels.append('</Relationships>'); files['ppt/_rels/presentation.xml.rels']=rels
    files['ppt/slideMasters/slideMaster1.xml']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="1" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle/><p:bodyStyle/><p:otherStyle/></p:txStyles></p:sldMaster>']
    files['ppt/slideMasters/_rels/slideMaster1.xml.rels']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/></Relationships>']
    files['ppt/slideLayouts/slideLayout1.xml']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>','<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1"><p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>']
    files['ppt/slideLayouts/_rels/slideLayout1.xml.rels']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>']
    files['ppt/theme/theme1.xml']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>','<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Load Balancing"><a:themeElements><a:clrScheme name="Benchmark"><a:dk1><a:srgbClr val="14213D"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="263449"/></a:dk2><a:lt2><a:srgbClr val="F4F7FB"/></a:lt2><a:accent1><a:srgbClr val="3568C0"/></a:accent1><a:accent2><a:srgbClr val="168C8C"/></a:accent2><a:accent3><a:srgbClr val="E0A52B"/></a:accent3><a:accent4><a:srgbClr val="D66B55"/></a:accent4><a:accent5><a:srgbClr val="4A8B63"/></a:accent5><a:accent6><a:srgbClr val="66758A"/></a:accent6><a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink></a:clrScheme><a:fontScheme name="Calibri"><a:majorFont><a:latin typeface="Aptos Display"/></a:majorFont><a:minorFont><a:latin typeface="Aptos"/></a:minorFont></a:fontScheme><a:fmtScheme name="Office"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst><a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst><a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst><a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>']
    for i,img in enumerate(images,1):
        files[f'ppt/slides/slide{i}.xml']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>',
            f'<p:pic><p:nvPicPr><p:cNvPr id="2" name="Slide image {i}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{W}" cy="{H}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>',
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>']
        files[f'ppt/slides/_rels/slide{i}.xml.rels']=['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/slide%d.png"/></Relationships>'%i]
    with ZipFile(output,"w",ZIP_DEFLATED) as z:
        for name,parts in files.items(): z.writestr(name,"".join(parts))
        for i,img in enumerate(images,1): z.write(img,f'ppt/media/slide{i}.png')


def main():
    pngs=[]; pdf=OUT/"CSS410_Load_Balancing_Defense_Slides.pdf"
    with PdfPages(pdf) as book:
        for i,builder in enumerate(BUILDERS,1):
            fig=builder(); footer(fig,i,"Data: saved project experiment CSVs" if i>=7 else "")
            image=OUT/f"slide_{i:02d}.png"; fig.savefig(image,dpi=144,facecolor=fig.get_facecolor()); book.savefig(fig,facecolor=fig.get_facecolor())
            plt.close(fig); pngs.append(image)
    ppt=OUT/"CSS410_Load_Balancing_Defense.pptx"; pptx_from_pngs(pngs,ppt)
    print(f"Created {len(pngs)} slides: {ppt} and {pdf}")


if __name__=="__main__": main()
