# Speaker Script — CSS 410 Load Balancing Benchmark

**Target length:** about 8 minutes 45 seconds at a clear speaking pace.  
**Presentation note:** Introduce yourself aloud on slide 1. The script is a guide; explain the figures in your own voice rather than reading every word.

## Slide 1 — Title (0:00–0:35)

Hello, my name is [your name]. My project studies how a load balancer should distribute incoming requests across several servers. The question is simple: when requests take different amounts of time, and servers have different speeds, does the choice of load-balancing algorithm affect performance? I built a small distributed system, ran controlled experiments against it, and measured the requests that actually passed through the system.

## Slide 2 — Why the algorithm matters (0:35–1:20)

A load balancer is like a dispatcher. It receives requests and chooses which worker server should handle each one. The challenge is that counting requests is not the same as measuring work. A request that takes 50 milliseconds and one that takes 500 milliseconds each count as one request, but they keep a server busy for very different lengths of time. Server capacity matters too: a fast server can finish more work in the same time than a slow one. This motivates the research question shown here: how does workload distribution affect the performance of different algorithms?

## Slide 3 — Workload types (1:20–2:05)

I tested two types of workload. In a uniform workload, requests have approximately the same processing cost. In a non-uniform workload, request costs vary. I used light, medium, and heavy request classes with configured delays of 50, 200, and 500 milliseconds. The generator selected these classes according to fixed proportions and a reproducible random seed. That means the comparison can use the same sequence of request costs for each algorithm. The purpose is to see whether an algorithm behaves differently when the work is uneven.

## Slide 4 — The four algorithms (2:05–3:15)

I compared four strategies. Round Robin sends requests to each healthy worker in turn. It is simple, but it does not consider how busy or fast a worker is. Least Connections chooses the worker with the fewest active requests. To make that useful under concurrent traffic, worker selection and reserving an active request need to happen atomically; otherwise two arriving requests might both see the same worker as least busy. Power of Two Choices samples two workers and chooses the one with fewer active requests. The random seed is configurable so its choices can be reproduced. Weighted Round Robin sends requests in proportion to configured weights. In the second experiment, the weights were five, three, and two. These strategies make different decisions, so we must measure them under matched conditions rather than assume one is best.

## Slide 5 — Study design (3:15–3:55)

The project contains two experiments. Experiment 1 used workers configured alike. Experiment 2 introduced heterogeneous capacities: worker 1 was fast, worker 2 medium, and worker 3 slow, with weights of five, three, and two for Weighted Round Robin. Both experiments compared all four algorithms and included uniform and non-uniform workloads. Each configuration was repeated three times. The second experiment therefore tests a more realistic case where both the request costs and worker speeds can differ.

## Slide 6 — Working system (3:55–4:35)

This was a running distributed environment, not just a mathematical simulation. A Spring Boot load balancer received HTTP requests and forwarded them to three separate worker containers. The workers simulated their configured processing times and reported their health and request statistics. PostgreSQL stored experiment records, while Redis supported temporary monitoring state. Docker Compose ran the services together. The measurements in the report came from HTTP requests to this system. The worker “capacity” is represented by configurable delay factors, so it models relative processing speed rather than benchmarking different physical machines.

## Slide 7 — How comparisons were kept fair (4:35–5:25)

For each comparison, the algorithms used the same request count, concurrency level, workload settings, and seeded request sequence. Warm-up requests were kept separate from measured requests. Each algorithm and condition was run three times. Experiment 1 recorded 21,600 successful measured requests over 72 runs. Experiment 2 recorded 14,400 successful measured requests over 48 runs. We saved the raw measurements separately and generated summaries and figures from those files. Three repetitions give an initial view of variability, but they are not enough to establish small performance differences with strong statistical confidence.

## Slide 8 — Experiment 2 latency and throughput (5:25–6:35)

This figure shows Experiment 2 mean latency for each workload and concurrency level. The error bars show variation across repetitions. There is no single algorithm that is best in every cell. For the uniform workload at concurrency eight, Least Connections had the lowest mean latency, about 118 milliseconds, and the highest throughput, about 66 requests per second. At concurrency 24 under the uniform workload, Weighted Round Robin had a mean latency of about 121 milliseconds and throughput near 179 requests per second. Under non-uniform traffic at concurrency eight, Least Connections had a median near 89 milliseconds, but its 99th percentile was about 844 milliseconds. That gap shows why an average or median alone can hide long waits. At non-uniform concurrency 24, Weighted Round Robin had a mean around 159 milliseconds and a P95 around 495 milliseconds. Power of Two Choices and Weighted Round Robin throughput were nearly tied there, around 117 requests per second. These are observed results for this configuration, not a prediction for every system.

## Slide 9 — Distribution and experiment comparison (6:35–7:35)

The left chart compares each algorithm’s share of requests with its share of modeled work in Experiment 2. Round Robin gave each worker about one third of requests, but the slow worker received about 49 percent of modeled work. Equal request counts did not mean equal work. Weighted Round Robin gave request shares close to 50, 30, and 20 percent, and modeled work was close to one third per worker. That suggests the chosen weights aligned reasonably with the configured capacity factors in this experiment. The right side compares aggregate summaries between Experiment 1 and Experiment 2. Mean latency was about 1.5 percent lower, while P95 was 14.5 percent higher and P99 was 43 percent higher; throughput changed by about 0.3 percent. These are descriptive aggregate differences. Experiment 2 changed both worker capacity factors and the Weighted Round Robin weights, so the comparison cannot tell us which change caused the differences.

## Slide 10 — Conclusion and limitations (7:35–8:45)

The main conclusion is that workload distribution and worker capacity both matter. Round Robin is straightforward and spreads request counts evenly, but it can give a disproportionate share of work to a slow worker. Weighted Round Robin aligned request shares with configured worker capacity in this setup. Least Connections performed well in some measured conditions, while its high P99 in one non-uniform condition shows that tail latency still needs attention. The best choice therefore depends on the workload, capacity information, and metric that matters to the service.

There are important limitations. The experiment used three containerized workers on one Docker host, and capacity was modeled with delays rather than measured on distinct physical servers. There were three repetitions per condition, and I did not run inferential statistical tests. The results do not establish a universal winner or prove that one algorithm caused every observed difference. A stronger next step would use more repetitions, independent hosts, more capacity levels, and confidence intervals or suitable statistical tests. Overall, this project provides a reproducible working benchmark and evidence that equal request distribution is not necessarily equal work distribution. Thank you.

## Likely questions to prepare for

**Why include both uniform and non-uniform workloads?**  
Uniform traffic gives a baseline where each request costs roughly the same. Non-uniform traffic tests whether different request costs change the algorithms’ observed behavior.

**What does “load imbalance” mean here?**  
It summarizes how far worker shares of modeled processing work are from an even one-third share. Equal shares mean a coefficient of zero; larger values mean the work is more uneven. Because worker work is estimated from configured delay factors, it is not a direct CPU-utilization measure.

**Can you say Weighted Round Robin is the winner?**  
No. It distributed modeled work close to evenly with these chosen weights and had strong results in some conditions, but other algorithms led on selected metrics and conditions. The small number of repetitions and simulated capacity limit broad claims.

**Why are Experiment 1 and Experiment 2 not a clean causal comparison?**  
Experiment 2 changed worker capacity factors and introduced weights. The comparison is descriptive and cannot separate the effect of worker heterogeneity from the effect of the new weights.
