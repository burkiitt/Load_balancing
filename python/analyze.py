"""Summarize raw request observations and create publication-friendly charts."""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import requests

def main():
    p=argparse.ArgumentParser();p.add_argument("input",nargs="?",default="data/raw_requests.csv");p.add_argument("--out",default="data/analysis");p.add_argument("--workers",default="worker-1,worker-2,worker-3");p.add_argument("--experiment-id");p.add_argument("--base-url",default="http://localhost:8080");a=p.parse_args()
    df=pd.read_csv(a.input); out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    df["success"]=df["success"].astype(str).str.lower().eq("true")
    for column in ["worker_weight","worker_capacity_delay_factor"]:
        if column not in df: df[column]=np.nan
    df["worker_capacity_delay_factor"]=pd.to_numeric(df["worker_capacity_delay_factor"],errors="coerce").fillna(1.0)
    df["worker_weight"]=pd.to_numeric(df["worker_weight"],errors="coerce").fillna(1).astype(int)
    summaries=[]
    grouping=["algorithm","workload"]+( ["concurrency"] if "concurrency" in df else [] )+["repetition"]
    for key,g in df.groupby(grouping):
        parts=key if isinstance(key,tuple) else (key,)
        record=dict(zip(grouping,parts)); algo=record["algorithm"];workload=record["workload"];rep=record["repetition"]
        ok=g[g.success]; wall_seconds=float(g.run_elapsed_seconds.iloc[0]) if "run_elapsed_seconds" in g and len(g) else ((g.completed_epoch.max()-g.completed_epoch.min()) if len(g)>1 else 0)
        worker_ids=a.workers.split(",");counts=ok.worker_id.value_counts().reindex(worker_ids,fill_value=0); shares=(counts/counts.sum()) if counts.sum() else pd.Series(dtype=float)
        imbalance=float(np.sqrt(np.mean((shares-shares.mean())**2))/shares.mean()) if len(shares) and shares.mean() else np.nan
        processing_ms=ok.assign(simulated_ms=ok.delay_ms*ok.worker_capacity_delay_factor).groupby("worker_id").simulated_ms.sum().reindex(worker_ids,fill_value=0);processing_shares=processing_ms/processing_ms.sum() if processing_ms.sum() else pd.Series(dtype=float)
        processing_imbalance=float(np.sqrt(np.mean((processing_shares-processing_shares.mean())**2))/processing_shares.mean()) if len(processing_shares) and processing_shares.mean() else np.nan
        summaries.append({**record,"n":len(g),"successes":len(ok),"failures":len(g)-len(ok),"mean_ms":ok.latency_ms.mean(),"median_ms":ok.latency_ms.median(),"p95_ms":ok.latency_ms.quantile(.95),"p99_ms":ok.latency_ms.quantile(.99),"min_ms":ok.latency_ms.min(),"max_ms":ok.latency_ms.max(),"throughput_rps":len(ok)/wall_seconds if wall_seconds>0 else 0,"imbalance_coefficient_of_variation":imbalance,"simulated_processing_imbalance_cv":processing_imbalance})
    s=pd.DataFrame(summaries);s.to_csv(out/"per_repetition_summary.csv",index=False)
    if a.experiment_id:
        keys={"algorithm","workload","concurrency","repetition"}
        records=[]
        for row in json.loads(s.to_json(orient="records")):
            records.append({**{k:row[k] for k in keys},"metrics":{k:v for k,v in row.items() if k not in keys}})
        response=requests.post(f"{a.base_url.rstrip('/')}/api/v1/experiments/{a.experiment_id}/results",json=records,timeout=30);response.raise_for_status()
        print(f"persisted aggregate rows: {response.json().get('persistedRows')} to experiment {a.experiment_id}")
    result_groups=["algorithm","workload"]+( ["concurrency"] if "concurrency" in s else [] )
    s.groupby(result_groups).agg(["mean","std"]).to_csv(out/"descriptive_statistics.csv")
    chart_metrics=[("mean_ms","Average latency (ms)"),("median_ms","Median latency (ms)"),("p95_ms","P95 latency (ms)"),("p99_ms","P99 latency (ms)"),("throughput_rps","Throughput (successful req/s)"),("imbalance_coefficient_of_variation","Worker request-count imbalance (CV)"),("simulated_processing_imbalance_cv","Simulated processing-time imbalance (CV)")]
    for metric,title in chart_metrics:
        plot_groups=["workload"]+( ["concurrency"] if "concurrency" in s else [] )
        ax=s.groupby(plot_groups+["algorithm"])[metric].mean().unstack().plot(kind="bar",figsize=(12,6),ylabel=title)
        ax.set_title(title);ax.figure.tight_layout();ax.figure.savefig(out/f"{metric}.png",dpi=160);plt.close(ax.figure)
    dist_groups=["algorithm","workload"]+( ["concurrency"] if "concurrency" in df else [] )+["worker_id"]
    dist=df[df.success].assign(simulated_processing_ms=lambda x:x.delay_ms*x.worker_capacity_delay_factor).groupby(dist_groups).agg(requests=("worker_id","size"),worker_weight=("worker_weight","first"),worker_capacity_delay_factor=("worker_capacity_delay_factor","first"),simulated_processing_ms=("simulated_processing_ms","sum")).reset_index()
    total_groups=["algorithm","workload"]+( ["concurrency"] if "concurrency" in df else [] )
    dist["total_requests"]=dist.groupby(total_groups)["requests"].transform("sum");dist["request_share"]=dist["requests"]/dist["total_requests"];dist["total_simulated_processing_ms"]=dist.groupby(total_groups).simulated_processing_ms.transform("sum");dist["simulated_processing_share"]=dist.simulated_processing_ms/dist.total_simulated_processing_ms;dist.to_csv(out/"worker_distribution.csv",index=False)
    if not s.empty:
        distribution_groups=["workload"]+( ["concurrency"] if "concurrency" in df else [] )+["algorithm"]
        dist.pivot_table(index=distribution_groups,columns="worker_id",values="requests",aggfunc="sum",fill_value=0).plot(kind="bar",stacked=True,figsize=(12,6),ylabel="Requests")
        plt.tight_layout();plt.savefig(out/"worker_request_distribution.png",dpi=160);plt.close()
    print(f"analysis written to {out}; rows={len(df)} successful={int(df.success.sum())} failed={int((~df.success).sum())}")
if __name__=="__main__":main()
