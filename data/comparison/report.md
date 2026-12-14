# Experiment 1 vs Experiment 2

Experiment 1 uses equal worker capacities and weights. Experiment 2 models worker delay factors 0.6, 1.0, and 1.5 with weights 5:3:2. Only the uniform and non-uniform workloads are compared; each experiment uses 300 measured requests per algorithm/workload/concurrency/repetition and three repetitions.

Raw observations: Experiment 1 = 21,600 rows (21,600 successful); Experiment 2 = 14,400 rows (14,400 successful). Matched algorithm/workload/concurrency conditions: 16.

## Average changes across matched conditions

Changes below are the unweighted mean of condition-level percentage changes. Negative latency change means lower latency in Experiment 2; positive throughput change means higher throughput. These are descriptive only.

- mean_ms: -1.54%
- median_ms: +5.23%
- p95_ms: +14.54%
- p99_ms: +42.98%
- throughput_rps: +0.31%
- request_count_imbalance_cv: +547.80%
- simulated_processing_imbalance_cv: +181.99%

## Interpretation limits

- Experiment 2 changes both worker processing delay and the weighted-round-robin weights. Differences cannot be attributed to either factor independently.
- Experiment 1 used equal weights; its Weighted Round Robin behaved like Round Robin. Experiment 2's Weighted Round Robin is the only algorithm directly using the 5:3:2 weight ratio.
- Request-count imbalance is not a fair capacity-normalized metric for Experiment 2: a fast worker should receive more requests. The simulated-processing imbalance uses each observed request's configured delay multiplied by the worker factor; it is a model-based proxy, not CPU utilization.
- Only three repetitions are used. The report contains descriptive means and standard deviations, not significance tests or confidence intervals.
- P2C uses a configurable seed and request sequence, but concurrent request execution can still change reservation retries and timing.
- The workloads are generated with different seeded request-cost sequences between repetitions; within each repetition, algorithms receive identical delays and request sequence identifiers.
- The workers model capacity by multiplying configured sleep delay. This is a controlled service-time model, not a measurement of production CPU or I/O capacity.

CSV and graph files in this directory were generated from the two raw request CSVs by this script.
