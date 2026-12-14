# Final Research Report: Load Balancing Under Non-Uniform Workloads

## Research question

This project tested how workload distribution and worker capacity affect four load-balancing strategies in a small distributed HTTP system. The benchmark used a Spring Boot load balancer forwarding real HTTP requests to three separate worker containers. PostgreSQL persisted experiment metadata and aggregate results, Redis cached worker health, and Actuator/Micrometer, Prometheus, and Grafana provided operational monitoring.

The two completed experiments are preserved separately. Experiment 1 is the homogeneous baseline. Experiment 2 introduces heterogeneous worker service rates and weighted routing.

## What changed for Experiment 2

The second configuration gives Worker 1 a delay factor of 0.6 and weight 5, Worker 2 a factor of 1.0 and weight 3, and Worker 3 a factor of 1.5 and weight 2. A worker's simulated service delay is the requested delay multiplied by its factor. A smaller factor therefore models a faster worker. The weights match the modeled relative capacities.

The workload matrix compares uniform requests (100 ms requested work) and non-uniform requests (light 50 ms, medium 200 ms, heavy 500 ms, selected at 60%, 30%, and 10%). Both concurrency levels (8 and 24) were tested with four algorithms and three repetitions. There were 300 measured requests per algorithm/workload/concurrency/repetition run; 30 warm-up requests per run were excluded from the measured CSV.

The Java changes make selection reserve a worker's active-request slot atomically. This fixes the Least Connections race where concurrent requests could previously make a choice from the same stale active counts. Power of Two Choices now accepts a seed and request sequence to reproduce candidate pairs. Worker weights and delay factors are configurable and checked against the running worker health responses before measurements start.

The experiment runner shuffles algorithm order deterministically and reuses each request's delay and sequence identifier across algorithms in a matched condition. The original Experiment 1 raw file was not changed.

## Data verification

- Experiment 1: 21,600 successful request observations, 72 runs, 300 requests per run.
- Experiment 2: 14,400 successful observations, 48 runs, 300 requests per run, and zero request failures.
- Experiment 2 has three repetitions for each of its 16 algorithm/workload/concurrency conditions.
- Its 3,600 matched request positions have the same delay and seed across all four algorithms; no pairing mismatches were found.
- Experiment 2 observed the configured worker metadata: weights 5:3:2 and delay factors 0.6:1.0:1.5.

## How to interpret the metrics

Latency is measured end-to-end at the load balancer, so it includes routing and HTTP overhead as well as worker delay. Throughput is successful requests divided by the measured run's wall-clock duration. Average, median, P95, and P99 are calculated over successful requests.

Request-count imbalance is the coefficient of variation (CV) of the three workers' request shares: population standard deviation divided by the mean share. A lower value means more equal request counts. Equal counts are not necessarily desirable when worker capacities differ.

The capacity-aware processing imbalance reported for Experiment 2 estimates each worker's work as the sum of `requested_delay_ms × worker_delay_factor`, then computes CV across worker shares. This is derived from the configured sleep model; it is not CPU utilization or an independent hardware measurement.

## Experiment 2 results

Values below are means over the three repetitions for each condition. These are descriptive point estimates, not statistically significant winners.

| Workload / concurrency | Lowest mean latency | Lowest P95/P99 latency | Highest throughput | Capacity-aware imbalance |
|---|---|---|---|---|
| Uniform / 8 | Least Connections, 117.5 ms | Weighted RR, P95 192.3 ms and P99 197.9 ms | Least Connections, 66.5 req/s | Weighted RR, CV 0.000 |
| Uniform / 24 | Weighted RR, 120.8 ms | Round Robin, P95 188.4 ms and P99 197.0 ms | Weighted RR, 178.8 req/s | Weighted RR, CV 0.000 |
| Non-uniform / 8 | Least Connections, 152.5 ms | Least Connections, P95 377.0 ms and P99 844.3 ms | Least Connections, 49.7 req/s | Weighted RR, CV 0.061 |
| Non-uniform / 24 | Weighted RR, 158.5 ms | Weighted RR, P95 494.9 ms; Least Connections had the lowest median (92.2 ms) | Power of Two Choices, 117.4 req/s; Weighted RR was 117.3 req/s | Least Connections, CV 0.045 |

Several differences are small compared with repetition-to-repetition variation. For example, at non-uniform concurrency 24, Power of Two Choices and Weighted RR throughput differ by about 0.07 requests/s. Do not treat that difference as evidence of a meaningful advantage. Tail latency was also variable in some conditions; for example, Least Connections at uniform concurrency 24 had a P95 standard deviation of about 128 ms across only three repetitions.

### Worker allocation

Averaged across Experiment 2 conditions, the observed request shares and modeled processing shares were:

| Algorithm | Worker request shares (W1 / W2 / W3) | Modeled processing shares (W1 / W2 / W3) |
|---|---:|---:|
| Round Robin | 33.3% / 33.3% / 33.3% | 19.5% / 31.3% / 49.3% |
| Least Connections | 50.7% / 30.9% / 18.4% | 33.7% / 34.9% / 31.4% |
| Power of Two Choices | 44.1% / 32.1% / 23.8% | 28.5% / 34.1% / 37.4% |
| Weighted Round Robin | 50.0% / 30.0% / 20.0% | 32.9% / 33.2% / 33.9% |

Round Robin delivered equal request counts but sent a third of requests to the slowest worker. Its estimated work share on that worker was nearly half of total modeled processing. Weighted Round Robin matched request allocation to the configured capacities and produced the most even modeled processing shares overall. Least Connections also shifted requests toward faster workers based on current active work and performed well on the non-uniform workload.

## Experiment 1 compared with Experiment 2

The comparison uses only the shared uniform and non-uniform workloads; Experiment 1's bursty workload has no corresponding Experiment 2 condition. There are 16 matched algorithm/workload/concurrency conditions, each with three repetitions.

The generated comparison reports an unweighted average across those condition-level percentage changes: mean latency was 1.54% lower in Experiment 2, median latency 5.23% higher, P95 14.54% higher, P99 42.98% higher, and throughput 0.31% higher. These results show why the mean alone is insufficient: under heterogeneous service rates and the selected workload mix, tail latencies increased even though the mean and throughput averages changed little. Experiment 2 also changed both worker delay factors and Weighted Round Robin weights, so this comparison cannot isolate the effect of capacity heterogeneity from the effect of changing weights.

The comparison CSV includes percent changes for imbalance metrics too. Those percentages should not be used as the primary fairness comparison when Experiment 1's baseline CV is zero; percentage change from zero is undefined or unstable. Compare the absolute CVs and worker-share charts instead.

## Which algorithm fits which case?

- **Known, stable heterogeneous capacities:** Weighted Round Robin is the clearest fit in this experiment. Its 5:3:2 allocation closely matched the modeled capacity ratio and balanced modeled processing shares. It also had the best mean and throughput point estimates for uniform concurrency 24 and the best mean/P95 point estimates for non-uniform concurrency 24.
- **Non-uniform request costs at moderate concurrency:** Least Connections was strongest in the concurrency-8 non-uniform condition, leading on mean, median, P95, P99, and throughput. It also adapted its request shares toward faster workers without preconfigured weights.
- **Higher concurrency with mixed workloads:** Results were mixed. Weighted RR led on mean latency and P95 for non-uniform concurrency 24; Least Connections had slightly lower modeled processing CV and median; Power of Two Choices had the top throughput point estimate by a negligible margin. The repetitions do not establish a single winner for this condition.
- **Homogeneous workers and a need for simple equal distribution:** Round Robin is a reasonable simple baseline. In the heterogeneous experiment, however, it balanced counts rather than capacity and had the worst modeled processing imbalance.
- **Power of Two Choices:** It reduced request-count imbalance relative to Least Connections in several heterogeneous conditions while requiring only two active-count comparisons. In these results it did not consistently lead latency or throughput. Its seeded candidate selection is reproducible, although concurrent completion timing can still affect observed choices and response times.

No algorithm is the overall winner. For this setup, the useful choice depends on whether the goal is equal request counts, capacity-aware distribution, or best observed response metrics under a particular workload and concurrency.

## Limitations and next research steps

The workers model capacity by scaling sleep duration; they do not represent CPU, memory, disk, or network saturation. The processing-share metric is consequently a model-based proxy. Only three repetitions were run per condition, and no confidence intervals or significance tests were computed. Host scheduling, JVM behavior, and container noise can affect latency, particularly P95/P99. The algorithms are evaluated through one load-balancer instance, and the system does not coordinate active counts across multiple routers. Experiment 2 does not include bursty traffic, so no conclusion about burst behavior under heterogeneous capacities can be drawn.

A stronger follow-up would increase repetitions, report confidence intervals or paired statistical tests, capture per-worker CPU and service-time telemetry, repeat heterogeneous tests with bursty traffic, and vary worker weights independently from worker capacities. That would separate the effects of algorithm choice, weight calibration, and workload heterogeneity.

## Output files

- Experiment 1 raw data: `data/raw_requests.csv`
- Experiment 2 raw data: `data/experiment2/raw_requests.csv`
- Experiment 2 per-repetition and descriptive CSVs: `data/experiment2/analysis/`
- Experiment 2 graphs: `data/experiment2/analysis/*.png`
- Matched summaries, worker-share comparisons, graphs, and the generated comparison report: `data/comparison/`
