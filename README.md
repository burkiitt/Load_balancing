# Load Balancing Benchmark

Research prototype for **Evaluating Load-Balancing Algorithms Under Non-Uniform Workloads in Distributed Systems**. It forwards real HTTP requests to three separate worker processes/containers, measures request observations, persists experiment definitions in PostgreSQL, and exports raw data for analysis. No performance conclusion is embedded in the code.

## Architecture

`load-balancer` exposes the API and proxies each `/api/v1/route?delayMs=...` call to one of three independently running worker containers. Worker `/work` requests sleep for their configured cost and return the worker ID. The router tracks active requests atomically, checks worker health periodically, and marks request-failing workers unhealthy. Round Robin, Least Connections, Power of Two Choices, and Weighted Round Robin are selectable through the API. PostgreSQL/Flyway stores experiment configurations and aggregated results; Redis caches expiring worker health state. Prometheus scrapes Actuator and Grafana is provided for dashboards.

## Stack and structure

Java 21, Spring Boot 4.2.0, Maven, Spring MVC/Security/Actuator/Data JPA/Data Redis, PostgreSQL, Flyway, Docker Compose, Python 3, pandas, NumPy, matplotlib, requests, JUnit 5, Testcontainers.

- `src/main/java/.../api`: routing, algorithm selection, worker metrics endpoints
- `src/main/java/.../algorithm`: strategy interface and four implementations
- `src/main/java/.../worker`: backend endpoint, registry, health checks and counters
- `src/main/java/.../experiment`: experiment definition persistence/API
- `src/main/resources/db/migration`: Flyway schema
- `python`: reproducible workload runner and analysis
- `experiments`: baseline experiment parameters
- `monitoring`: Prometheus and Grafana provisioning

## Start the distributed system

Copy `.env.example` to `.env`, change passwords for a shared environment, then run:

```powershell
docker compose up --build -d
docker compose ps
```

The API is at `http://localhost:8080`, Swagger UI at `/swagger-ui.html`, Prometheus at `http://localhost:9090`, and Grafana at `http://localhost:3000` (default local admin password `admin`, configurable). Check `/actuator/health` and `/api/v1/workers`; allow a few seconds for health checks. Stop with `docker compose down`; add `-v` only when intentionally removing database and Redis data.

## API

- `GET /api/v1/algorithms`; `PUT /api/v1/algorithms/active` with `{"algorithm":"LEAST_CONNECTIONS"}`
- `GET /api/v1/route?delayMs=200` sends a real request to a worker
- `GET /api/v1/workers`; `GET /api/v1/workers/{id}/metrics`; `GET /api/v1/metrics/summary`
- `POST /api/v1/experiments` with `{"name":"baseline","configuration":{"seed":410}}`; list/get via `/api/v1/experiments` and `/{id}`
- `POST /api/v1/experiments/{id}/start` marks a saved definition READY. Run the Python driver separately to execute measured requests; its raw observations are authoritative.
- `POST /api/v1/experiments/{id}/results` persists aggregate rows; `GET /api/v1/experiments/{id}/results` retrieves them
- `GET /actuator/health`; `GET /actuator/prometheus`

OpenAPI JSON is at `/v3/api-docs`. The demo API permits unauthenticated access and should remain isolated to a trusted research network.

## Algorithms

- **Round Robin** advances a shared atomic sequence over currently healthy workers.
- **Least Connections** selects the worker with the smallest current active count.
- **Power of Two Choices** samples two healthy workers and chooses the one with fewer active requests.
- **Weighted Round Robin** assigns each worker a positive integer weight, provided as `BENCHMARK_WORKERS=id=url;weight,...`.

All strategies skip workers considered unhealthy by health checks. Worker counts and algorithm state are process local; the central router is a single instance in this experiment.

Workers expose `GET /internal/health`, `GET /internal/stats`, and `GET /work?delayMs=N`. Costs are capped at 30 seconds to prevent unbounded sleeps. Change `WORKER_1_DELAY_FACTOR`, `WORKER_2_DELAY_FACTOR` and `WORKER_3_DELAY_FACTOR` to model relative worker capacities; a factor of 2 applies twice the configured request delay. Change the semicolon weight for each entry in `BENCHMARK_WORKERS` to evaluate weighted round robin. For example `worker-1=http://worker-1:8080;3,...` gives worker 1 three times the selection weight. Keep these settings identical between algorithm runs.

## Experiment 2: heterogeneous worker capacities

`experiments/heterogeneous_workers.json` defines the second experiment: worker delay factors are 0.6 (fast), 1.0 (medium), and 1.5 (slow), with weights 5:3:2. These factors multiply each requested service delay, so they model relative processing speed using controlled sleep time; they do not represent measured CPU capacity. The experiment covers uniform and non-uniform work, concurrency 8 and 24, four algorithms, three repetitions, 300 measured requests per run, and 30 excluded warm-up requests. Each measured request gets a stable sequence number and each algorithm in a matched condition receives the same delay sequence. Algorithm execution order is shuffled deterministically. Power of Two Choices accepts a seed in `PUT /api/v1/algorithms/active`, and the runner sets it before each algorithm run.

Use a separate output path and do not remove Docker volumes. In PowerShell:

```powershell
docker compose --env-file experiments/heterogeneous_workers.env up --build -d
docker compose ps
Invoke-RestMethod http://localhost:8080/actuator/health
python python/run_experiment.py --config experiments/heterogeneous_workers.json
python python/analyze.py data/experiment2/raw_requests.csv --out data/experiment2/analysis
python python/compare_experiments.py
```

The runner refuses to overwrite an existing raw data file. It checks that all configured workers are healthy and that their reported delay factors and weights match the JSON configuration before sending traffic. The pairing check runs before writing the raw CSV. Experiment 2 raw observations, summaries, and graphs are stored under `data/experiment2`; the cross-experiment report and graphs are stored under `data/comparison`. The comparison script also validates the existing Experiment 1 CSV, including four algorithms, complete 300-request runs, and at least three repetitions for each condition. It leaves Experiment 1 files untouched.

To return the services to equal capacities and weights after Experiment 2, run `docker compose --env-file .env.example up -d`. This updates container configuration without deleting the PostgreSQL volume or any CSV data. Keep the exact JSON and environment files with the exported observations.

## Experimental protocol

Install Python dependencies with `python -m pip install -r python/requirements.txt`. Create an experiment record with `POST /api/v1/experiments`, then run `python python/run_experiment.py --config experiments/baseline.json`. The baseline sweeps three workload types and two concurrency levels, across four algorithms and three repetitions. The runner derives a fixed request-cost sequence per repetition/scenario, reuses it for every algorithm in that scenario, shuffles algorithm order reproducibly, performs excluded warm-up requests before measured traffic, and executes each measured run at the configured concurrency. Set `request_rate` above zero for open-loop pacing; `duration_seconds` evenly spreads arrivals across a run; zero for both uses concurrency-limited closed-loop traffic. Bursty mode alternates request-rate phases every `burst_size` requests (`burst_rate`, then `quiet_rate`). Raw rows go to `data/raw_requests.csv`. Change request count, `concurrencies`, `workloads`, classes, proportions, repetitions and seed in the JSON config. Uniform costs are controlled by `uniform_delay_ms`; non-uniform and bursty use `classes_ms` and `proportions`.

Each repetition gets a distinct deterministic seed; requests use the same costs across algorithms within that repetition. Keep the full JSON config alongside exported CSVs when reporting results. Repeat on an otherwise idle host and record Docker/host/JVM versions. Container startup is outside the measured workload; each algorithm receives warm-up traffic, excluded from CSV. Use identical configuration and resource limits for comparisons.

Worker selection reserves an active-request slot atomically before forwarding. This prevents concurrent Least Connections calls from all selecting based on the same stale active counts. Power of Two Choices uses a configurable seed and request sequence for reproducible candidate pairs; timing and reservation retries can still vary with concurrent execution.

## Metrics and analysis

`python python/analyze.py data/raw_requests.csv --out data/analysis` exports per-repetition metrics, descriptive means and standard deviations, worker request counts, and PNG comparisons for mean, P95/P99 latency, throughput, worker distribution and imbalance. To persist per-repetition aggregate rows in PostgreSQL, add `--experiment-id <UUID>` (and optionally `--base-url`); raw request-level observations remain in CSV.

Latency percentiles are computed from successful actual HTTP request durations. Throughput is successful requests divided by the measured run's wall duration. Worker distribution uses successful observed responses. Load imbalance is the coefficient of variation of worker request shares: `CV = population_std(p_i) / mean(p_i)`, where `p_i = requests_i / total_successful_requests` across all configured workers, including workers with zero requests. Zero observed traffic is undefined. This is a request-count imbalance measure, not CPU utilization. Experiment 2 additionally reports a model-based processing imbalance: successful requests' configured delays are multiplied by the selected worker's delay factor, summed per worker, and converted to a worker share CV. It is a proxy derived from the service-time model, not an independent utilization measurement. Worker processing duration and active count are exposed by each worker's `/internal/stats`; `/api/v1/workers` exposes router-side active and response-time statistics. The CSV does not currently persist per-worker utilization time series.

## Tests and limitations

Run `./mvnw test` (PowerShell: `./mvnw.cmd test`). Algorithm unit tests cover selection, weighted ratios, active count release, and invalid names. A Testcontainers PostgreSQL integration test checks API routing and experiment configuration persistence; it is skipped if Docker is unavailable. Experiment configurations and aggregated per-repetition metrics persist in PostgreSQL; raw request-level observations remain in CSV. Redis stores expiring worker health snapshots as a cache; local health state remains authoritative. No production authentication, TLS, autoscaling, distributed active-count coordination, or multi-router coordination is implemented. Treat results as a controlled research prototype, and do not interpret differences without repetitions and host/environment metadata.
#   L o a d _ b a l a n c i n g  
 
