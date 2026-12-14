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

def post_algorithm(base, algo, seed):
    r=requests.put(base+"/api/v1/algorithms/active", json={"algorithm":algo,"seed":seed}, timeout=10); r.raise_for_status()

def verify_worker_configuration(base, cfg):
    expected=cfg.get("workers")
    if not expected: return {}
    deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        response=requests.get(base+"/api/v1/workers",timeout=10);response.raise_for_status()
        actual={w["id"]:w for w in response.json()}
        if all(w in actual and actual[w]["healthy"] and actual[w]["reportedCapacityDelayFactor"]>0 for w in expected):
            errors=[]
            for wid,meta in expected.items():
                node=actual[wid]
                if int(node["weight"])!=int(meta["weight"]):errors.append(f"{wid} weight expected={meta['weight']} actual={node['weight']}")
                if abs(float(node["capacityDelayFactor"])-float(meta["capacity_delay_factor"]))>1e-9:errors.append(f"{wid} configured factor mismatch")
                if abs(float(node["reportedCapacityDelayFactor"])-float(meta["capacity_delay_factor"]))>1e-9:errors.append(f"{wid} running worker factor expected={meta['capacity_delay_factor']} actual={node['reportedCapacityDelayFactor']}")
            if errors:raise RuntimeError("Worker configuration does not match experiment JSON: "+"; ".join(errors))
            return expected
        time.sleep(2)
    raise RuntimeError("Workers did not all become healthy and report their configured capacities within 60 seconds")

def verify_paired_workloads(rows,cfg):
    expected_runs=len(cfg["algorithms"])*len(cfg.get("workloads",[cfg["workload"]]))*len(cfg.get("concurrencies",[cfg["concurrency"]]))*cfg["repetitions"]
    runs={}
    paired={}
    for row in rows:
        key=(row["algorithm"],row["workload"],row["concurrency"],row["repetition"])
        runs.setdefault(key,[]).append(row)
        workload_key=(row["workload"],row["concurrency"],row["repetition"],row["sequence"])
        paired.setdefault(workload_key,[]).append((row["algorithm"],row["delay_ms"],row["seed"]))
    if len(runs)!=expected_runs or any(len(v)!=cfg["requests"] for v in runs.values()):
        raise RuntimeError(f"Request matrix validation failed: expected {expected_runs} runs of {cfg['requests']} requests")
    invalid_sequences=[]
    expected_algorithms=set(cfg["algorithms"])
    for key,observations in paired.items():
        algorithms={item[0] for item in observations}
        delays_and_seeds={(item[1],item[2]) for item in observations}
        if algorithms!=expected_algorithms or len(observations)!=len(expected_algorithms) or len(delays_and_seeds)!=1:
            invalid_sequences.append(key)
    invalid_run_sequences=[key for key,observations in runs.items() if {int(row["sequence"]) for row in observations}!=set(range(cfg["requests"]))]
    mismatches=invalid_sequences+invalid_run_sequences
    if mismatches: raise RuntimeError(f"Matched workload sequence validation failed for {len(mismatches)} request positions")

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

def one_request(base, algo, workload, concurrency, rep, seed, seq, delay, due_offset, started_at, worker_metadata):
    if due_offset > 0:
        due=started_at+due_offset
        pause=due-time.perf_counter()
        if pause > 0: time.sleep(pause)
    t=time.perf_counter_ns(); ok=False; worker=""; code=0; error=""
    try:
        r=requests.get(base+"/api/v1/route", params={"delayMs":delay,"requestSequence":seq}, timeout=40)
        code=r.status_code; worker=r.headers.get("X-Worker-Id",""); ok=r.ok
        if not ok: error=r.text[:200]
    except requests.RequestException as e: error=str(e)
    elapsed=(time.perf_counter_ns()-t)/1e6
    meta=worker_metadata.get(worker,{})
    return {"algorithm":algo,"workload":workload,"concurrency":concurrency,"repetition":rep,"seed":seed,"sequence":seq,"delay_ms":delay,"worker_id":worker,"worker_weight":meta.get("weight",""),"worker_capacity_delay_factor":meta.get("capacity_delay_factor",""),"status_code":code,"success":ok,"latency_ms":elapsed,"completed_epoch":time.time(),"run_elapsed_seconds":0,"error":error}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--config",default="experiments/baseline.json"); ap.add_argument("--output"); ap.add_argument("--base-url"); ap.add_argument("--overwrite",action="store_true"); a=ap.parse_args()
    cfg=json.loads(Path(a.config).read_text(encoding="utf-8")); base=(a.base_url or cfg["base_url"]).rstrip("/")
    output=a.output or cfg.get("output_file","data/raw_requests.csv")
    if Path(output).exists() and not a.overwrite: raise FileExistsError(f"Refusing to overwrite existing measurements: {output}; choose another --output path or pass --overwrite intentionally")
    Path(output).parent.mkdir(parents=True,exist_ok=True)
    worker_metadata=verify_worker_configuration(base,cfg)
    fields=["algorithm","workload","concurrency","repetition","seed","sequence","delay_ms","worker_id","worker_weight","worker_capacity_delay_factor","status_code","success","latency_ms","completed_epoch","run_elapsed_seconds","error"]
    rows=[]; algorithms=cfg["algorithms"]
    scenarios=[(w,c) for w in cfg.get("workloads",[cfg["workload"]]) for c in cfg.get("concurrencies",[cfg["concurrency"]])]
    for rep in range(cfg["repetitions"]):
      for scenario_index,(workload,concurrency) in enumerate(scenarios):
        scenario_cfg={**cfg,"workload":workload,"concurrency":concurrency}
        seed=cfg["seed"]+rep+scenario_index*10000; delays=build_delays(scenario_cfg,seed); offsets=schedule(scenario_cfg)
        order=list(algorithms); random.Random(seed+100000).shuffle(order)
        for algo in order:
            post_algorithm(base,algo,seed)
            # Warm-up uses the same configured workload distribution but is deliberately excluded from data.
            for d in delays[:cfg.get("warmup_requests",0)]: requests.get(base+"/api/v1/route",params={"delayMs":d},timeout=40).raise_for_status()
            # Start with no previous in-flight warmup traffic.
            time.sleep(1)
            epoch=time.perf_counter()+1
            with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                futs=[pool.submit(one_request,base,algo,workload,concurrency,rep,seed,i,d,offsets[i],epoch,worker_metadata) for i,d in enumerate(delays)]
                run_rows=[f.result() for f in concurrent.futures.as_completed(futs)]
            duration=max(time.perf_counter()-(epoch-1),.000001)
            for row in run_rows: row["run_elapsed_seconds"]=duration
            rows.extend(run_rows)
            print(f"completed workload={workload} concurrency={concurrency} algorithm={algo} repetition={rep+1}/{cfg['repetitions']} requests={len(delays)}",flush=True)
    verify_paired_workloads(rows,cfg)
    with open(output,"w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    failures=sum(not row["success"] for row in rows)
    print(f"raw observations: {len(rows)}; successful={len(rows)-failures}; failed={failures}; paired workloads verified -> {output}")
if __name__=="__main__": main()
