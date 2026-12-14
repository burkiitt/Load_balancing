"""Compare the existing Experiment 1 observations with Experiment 2 observations."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORKERS = ["worker-1", "worker-2", "worker-3"]
KEYS = ["algorithm", "workload", "concurrency", "repetition"]
METRICS = ["mean_ms", "median_ms", "p95_ms", "p99_ms", "throughput_rps", "request_count_imbalance_cv", "simulated_processing_imbalance_cv"]

def verify_pairing(df, label):
    if "sequence" not in df or "delay_ms" not in df:
        raise ValueError(f"{label}: raw CSV lacks request sequence or delay fields")
    paired = df.groupby(["workload", "concurrency", "repetition", "sequence"]).agg(
        delays=("delay_ms", "nunique"), algorithms=("algorithm", "nunique"), rows=("algorithm", "size"))
    bad = paired[(paired.delays != 1) | (paired.algorithms != df.algorithm.nunique()) | (paired.rows != df.algorithm.nunique())]
    if not bad.empty:
        raise ValueError(f"{label}: {len(bad)} request positions are not paired identically across algorithms")
    expected_algorithms = {"ROUND_ROBIN", "LEAST_CONNECTIONS", "POWER_OF_TWO", "WEIGHTED_ROUND_ROBIN"}
    if set(df.algorithm.unique()) != expected_algorithms:
        raise ValueError(f"{label}: expected the four benchmark algorithms, found {sorted(df.algorithm.unique())}")
    run_sizes = df.groupby(KEYS).size()
    if run_sizes.empty or not run_sizes.eq(300).all():
        raise ValueError(f"{label}: every algorithm/workload/concurrency/repetition run must have 300 rows")
    repetitions = df.groupby(["workload", "concurrency"]).repetition.nunique()
    if repetitions.empty or not repetitions.ge(3).all():
        raise ValueError(f"{label}: each workload/concurrency condition needs at least three repetitions")

def summarize(raw, label):
    df = pd.read_csv(raw)
    df["success"] = df["success"].astype(str).str.lower().eq("true")
    if "worker_capacity_delay_factor" not in df:
        df["worker_capacity_delay_factor"] = 1.0
    df["worker_capacity_delay_factor"] = pd.to_numeric(df["worker_capacity_delay_factor"], errors="coerce").fillna(1.0)
    if "worker_weight" not in df:
        df["worker_weight"] = 1
    verify_pairing(df, label)
    rows=[]
    for key, group in df.groupby(KEYS):
        algo, workload, concurrency, repetition = key
        good=group[group.success]
        wall=float(group.run_elapsed_seconds.iloc[0]) if "run_elapsed_seconds" in group else 0.0
        counts=good.worker_id.value_counts().reindex(WORKERS,fill_value=0).astype(float)
        request_shares=counts/counts.sum() if counts.sum() else counts
        processing=(good.assign(sim_ms=good.delay_ms*good.worker_capacity_delay_factor)
                    .groupby("worker_id").sim_ms.sum().reindex(WORKERS,fill_value=0).astype(float))
        processing_shares=processing/processing.sum() if processing.sum() else processing
        request_cv=float(request_shares.std(ddof=0)/request_shares.mean()) if request_shares.mean() else np.nan
        processing_cv=float(processing_shares.std(ddof=0)/processing_shares.mean()) if processing_shares.mean() else np.nan
        row={"experiment":label,"algorithm":algo,"workload":workload,"concurrency":int(concurrency),"repetition":int(repetition),"requests":len(group),"successes":len(good),"failures":len(group)-len(good),"mean_ms":good.latency_ms.mean(),"median_ms":good.latency_ms.median(),"p95_ms":good.latency_ms.quantile(.95),"p99_ms":good.latency_ms.quantile(.99),"throughput_rps":len(good)/wall if wall>0 else np.nan,"request_count_imbalance_cv":request_cv,"simulated_processing_imbalance_cv":processing_cv}
        rows.append(row)
    return df,pd.DataFrame(rows)

def main():
    p=argparse.ArgumentParser();p.add_argument("--experiment1",default="data/raw_requests.csv");p.add_argument("--experiment2",default="data/experiment2/raw_requests.csv");p.add_argument("--out",default="data/comparison");a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    raw1,s1=summarize(a.experiment1,"Experiment 1 (homogeneous)");raw2,s2=summarize(a.experiment2,"Experiment 2 (heterogeneous)")
    s1.to_csv(out/"experiment1_summary.csv",index=False);s2.to_csv(out/"experiment2_summary.csv",index=False)
    aggregate=[]
    idcols=["algorithm","workload","concurrency"]
    for label,s in [("experiment1",s1),("experiment2",s2)]:
        agg=s.groupby(idcols)[METRICS].agg(["mean","std"])
        agg.columns=[f"{label}_{metric}_{stat}" for metric,stat in agg.columns]
        aggregate.append(agg)
    comparison=aggregate[0].join(aggregate[1],how="inner").reset_index()
    for metric in METRICS:
        a_col=f"experiment1_{metric}_mean";b_col=f"experiment2_{metric}_mean"
        comparison[f"{metric}_change_e2_minus_e1"]=comparison[b_col]-comparison[a_col]
        comparison[f"{metric}_change_percent"]=(comparison[b_col]-comparison[a_col])/comparison[a_col]*100
    comparison.to_csv(out/"comparison_by_condition.csv",index=False)

    distributions=[]
    for label,df in [("Experiment 1 (homogeneous)",raw1),("Experiment 2 (heterogeneous)",raw2)]:
        df=df[df.success].copy();df["worker_capacity_delay_factor"]=pd.to_numeric(df["worker_capacity_delay_factor"],errors="coerce").fillna(1.0)
        groups=["algorithm","workload","concurrency","worker_id"]
        d=df.assign(simulated_processing_ms=df.delay_ms*df.worker_capacity_delay_factor).groupby(groups).agg(
            requests=("worker_id","size"),simulated_processing_ms=("simulated_processing_ms","sum"),
            worker_weight=("worker_weight","first"),
            capacity_delay_factor=("worker_capacity_delay_factor","first")).reset_index()
        d.insert(0,"experiment",label)
        total=d.groupby(["experiment","algorithm","workload","concurrency"])
        d["request_share"]=d.requests/total.requests.transform("sum")
        d["simulated_processing_share"]=d.simulated_processing_ms/total.simulated_processing_ms.transform("sum")
        distributions.append(d)
    distribution_comparison=pd.concat(distributions,ignore_index=True)
    distribution_comparison.to_csv(out/"worker_distribution_comparison.csv",index=False)
    for workload in sorted(set(s1.workload)&set(s2.workload)):
        for concurrency in sorted(set(s1.concurrency)&set(s2.concurrency)):
            subset=distribution_comparison[(distribution_comparison.workload==workload)&(distribution_comparison.concurrency==concurrency)]
            for share,title,suffix in [("request_share","Worker request share","request_share"),("simulated_processing_share","Modeled processing share","processing_share")]:
                chart=subset.pivot_table(index=["algorithm","worker_id"],columns="experiment",values=share,aggfunc="mean").fillna(0)
                chart=chart.reindex(pd.MultiIndex.from_product([sorted(subset.algorithm.unique()),WORKERS],names=["algorithm","worker_id"]),fill_value=0)
                ax=chart.plot(kind="bar",figsize=(13,6),ylabel=title)
                ax.set_title(f"{title}: {workload}, concurrency {concurrency}")
                ax.set_xlabel("Algorithm and worker")
                ax.figure.tight_layout()
                ax.figure.savefig(out/f"{workload}_{concurrency}_{suffix}_comparison.png",dpi=160)
                plt.close(ax.figure)

    graph_metrics=[("mean_ms","Mean latency (ms)"),("median_ms","Median latency (ms)"),("p95_ms","P95 latency (ms)"),("p99_ms","P99 latency (ms)"),("throughput_rps","Throughput (requests/s)"),("request_count_imbalance_cv","Request-count imbalance CV"),("simulated_processing_imbalance_cv","Simulated-processing imbalance CV")]
    for workload in sorted(set(s1.workload)&set(s2.workload)):
        for metric,title in graph_metrics:
            fig,axes=plt.subplots(1,2,figsize=(13,5),sharey=False)
            for ax,concurrency in zip(axes,[8,24]):
                subset=comparison[(comparison.workload==workload)&(comparison.concurrency==concurrency)]
                x=np.arange(len(subset));width=.36
                ax.bar(x-width/2,subset[f"experiment1_{metric}_mean"],width,label="Experiment 1")
                ax.bar(x+width/2,subset[f"experiment2_{metric}_mean"],width,label="Experiment 2")
                ax.set_xticks(x,subset.algorithm,rotation=25,ha="right");ax.set_title(f"Concurrency {concurrency}");ax.set_ylabel(title);ax.grid(axis="y",alpha=.25)
            axes[0].legend();fig.suptitle(f"{title}: {workload} workload");fig.tight_layout();fig.savefig(out/f"{workload}_{metric}.png",dpi=160);plt.close(fig)

    matched=len(comparison);lines=["# Experiment 1 vs Experiment 2", "",
      "Experiment 1 uses equal worker capacities and weights. Experiment 2 models worker delay factors 0.6, 1.0, and 1.5 with weights 5:3:2. Only the uniform and non-uniform workloads are compared; each experiment uses 300 measured requests per algorithm/workload/concurrency/repetition and three repetitions.",
      "",f"Raw observations: Experiment 1 = {len(raw1):,} rows ({int(raw1.success.astype(str).str.lower().eq('true').sum()):,} successful); Experiment 2 = {len(raw2):,} rows ({int(raw2.success.astype(str).str.lower().eq('true').sum()):,} successful). Matched algorithm/workload/concurrency conditions: {matched}.",
      "","## Average changes across matched conditions","",
      "Changes below are the unweighted mean of condition-level percentage changes. Negative latency change means lower latency in Experiment 2; positive throughput change means higher throughput. These are descriptive only.",""]
    for metric in ["mean_ms","median_ms","p95_ms","p99_ms","throughput_rps","request_count_imbalance_cv","simulated_processing_imbalance_cv"]:
        col=f"{metric}_change_percent";value=comparison[col].replace([np.inf,-np.inf],np.nan).dropna().mean();lines.append(f"- {metric}: {value:+.2f}%")
    lines += ["","## Interpretation limits","",
      "- Experiment 2 changes both worker processing delay and the weighted-round-robin weights. Differences cannot be attributed to either factor independently.",
      "- Experiment 1 used equal weights; its Weighted Round Robin behaved like Round Robin. Experiment 2's Weighted Round Robin is the only algorithm directly using the 5:3:2 weight ratio.",
      "- Request-count imbalance is not a fair capacity-normalized metric for Experiment 2: a fast worker should receive more requests. The simulated-processing imbalance uses each observed request's configured delay multiplied by the worker factor; it is a model-based proxy, not CPU utilization.",
      "- Only three repetitions are used. The report contains descriptive means and standard deviations, not significance tests or confidence intervals.",
      "- P2C uses a configurable seed and request sequence, but concurrent request execution can still change reservation retries and timing.",
      "- The workloads are generated with different seeded request-cost sequences between repetitions; within each repetition, algorithms receive identical delays and request sequence identifiers.",
      "- The workers model capacity by multiplying configured sleep delay. This is a controlled service-time model, not a measurement of production CPU or I/O capacity.",
      "","CSV and graph files in this directory were generated from the two raw request CSVs by this script.",""]
    (out/"report.md").write_text("\n".join(lines),encoding="utf-8")
    print(f"comparison written to {out}; matched conditions={matched}")

if __name__=="__main__":main()
