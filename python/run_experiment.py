"""Reproducible HTTP workload runner. Writes one CSV row per measured request."""
import argparse, concurrent.futures, csv, json, random, threading, time
from pathlib import Path
import requests

LOCK = threading.Lock()

def build_delays(cfg, seed):
    rng = random.Random(seed)
    if cfg["workload"] == "uniform": return [int(cfg.get("uniform_delay_ms", 100))] * cfg["requests"]
    probs = cfg.get("proportions", {"light": .6, "medium": .3, "heavy": .1})
    keys = list(probs); weights = [probs[k] for k in keys]
    classes = cfg.get("classes_ms", {"light": 50, "medium": 200, "heavy": 500})
    if cfg["workload"] == "bursty":
        delays=[]
        for i in range(cfg["requests"]):
            phase = (i // max(1, cfg.get("burst_size", 50))) % 2
            delays.append(int(classes["heavy"] if phase == 0 and rng.random() < .6 else classes[rng.choices(keys, weights)[0]]))
        return delays
    return [int(classes[rng.choices(keys, weights)[0]]) for _ in range(cfg["requests"])]

def post_algorithm(base, algo):
    r=requests.put(base+"/api/v1/algorithms/active", json={"algorithm":algo}, timeout=10); r.raise_for_status()

def schedule(cfg):
    n=cfg["requests"]
    if cfg["workload"] == "bursty":
        burst=max(1,cfg.get("burst_size",50)); high=max(.001,cfg.get("burst_rate",40)); low=max(.001,cfg.get("quiet_rate",5)); offsets=[]; elapsed=0.0
        for i in range(n):
            offsets.append(elapsed); elapsed += 1/(high if (i//burst)%2==0 else low)
        return offsets
    if cfg.get("duration_seconds",0)>0: return [i*cfg["duration_seconds"]/n for i in range(n)]
    rate=cfg.get("request_rate",0)
    return [i/rate for i in range(n)] if rate>0 else [0.0]*n

def one_request(base, algo, workload, concurrency, rep, seq, delay, due_offset, started_at):
    if due_offset > 0:
        due=started_at+due_offset
        pause=due-time.perf_counter()
        if pause > 0: time.sleep(pause)
    t=time.perf_counter_ns(); ok=False; worker=""; code=0; error=""
    try:
        r=requests.get(base+"/api/v1/route", params={"delayMs":delay}, timeout=40)
        code=r.status_code; worker=r.headers.get("X-Worker-Id",""); ok=r.ok
        if not ok: error=r.text[:200]
    except requests.RequestException as e: error=str(e)
    elapsed=(time.perf_counter_ns()-t)/1e6
    return {"algorithm":algo,"workload":workload,"concurrency":concurrency,"repetition":rep,"sequence":seq,"delay_ms":delay,"worker_id":worker,"status_code":code,"success":ok,"latency_ms":elapsed,"completed_epoch":time.time(),"run_elapsed_seconds":0,"error":error}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--config",default="experiments/baseline.json"); ap.add_argument("--output",default="data/raw_requests.csv"); ap.add_argument("--base-url"); a=ap.parse_args()
    cfg=json.loads(Path(a.config).read_text(encoding="utf-8")); base=(a.base_url or cfg["base_url"]).rstrip("/")
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    fields=["algorithm","workload","concurrency","repetition","sequence","delay_ms","worker_id","status_code","success","latency_ms","completed_epoch","run_elapsed_seconds","error"]
    rows=[]; algorithms=cfg["algorithms"]
    scenarios=[(w,c) for w in cfg.get("workloads",[cfg["workload"]]) for c in cfg.get("concurrencies",[cfg["concurrency"]])]
    for rep in range(cfg["repetitions"]):
      for scenario_index,(workload,concurrency) in enumerate(scenarios):
        scenario_cfg={**cfg,"workload":workload,"concurrency":concurrency}
        seed=cfg["seed"]+rep+scenario_index*10000; delays=build_delays(scenario_cfg,seed); offsets=schedule(scenario_cfg)
        order=list(algorithms); random.Random(seed+100000).shuffle(order)
        for algo in order:
            post_algorithm(base,algo)
            # Warm-up uses the same configured workload distribution but is deliberately excluded from data.
            for d in delays[:cfg.get("warmup_requests",0)]: requests.get(base+"/api/v1/route",params={"delayMs":d},timeout=40).raise_for_status()
            # Start with no previous in-flight warmup traffic.
            time.sleep(1)
            epoch=time.perf_counter()+1
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                futs=[pool.submit(one_request,base,algo,workload,concurrency,rep,i,d,offsets[i],epoch) for i,d in enumerate(delays)]
                run_rows=[f.result() for f in concurrent.futures.as_completed(futs)]
            duration=max(time.perf_counter()-(epoch-1),.000001)
            for row in run_rows: row["run_elapsed_seconds"]=duration
            rows.extend(run_rows)
            print(f"completed workload={workload} concurrency={concurrency} algorithm={algo} repetition={rep+1}/{cfg['repetitions']} requests={len(delays)}",flush=True)
    with open(a.output,"w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    print(f"raw observations: {len(rows)} -> {a.output}")
if __name__=="__main__": main()
