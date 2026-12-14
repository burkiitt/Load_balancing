# Evaluating Load-Balancing Algorithms Under Non-Uniform Workloads in a Distributed System

**CSS 410 — Research Methodology | Empirical study (Option A)**  
**Author:** [Student name]  
**Affiliation:** [University / department]  
**Style:** IEEE conference-paper style; no specific venue selected

## Abstract

**Problem:** Load-balancing algorithms can distribute request counts evenly while still overloading slower workers, particularly when request service costs vary. **Method:** This empirical study implemented a Docker-based HTTP system with a Spring Boot load balancer and three independent Java workers. It compared Round Robin (RR), Least Connections (LC), Power of Two Choices (P2C), and Weighted Round Robin (WRR). Experiment 1 used equal worker weights and processing factors. Experiment 2 used worker delay factors of 0.6, 1.0, and 1.5 and weights of 5:3:2. Both tested uniform and non-uniform request costs; Experiment 2 used concurrency levels 8 and 24, three repetitions, and 300 measured requests per algorithm and condition. **Results:** Experiment 2 produced 14,400 successful requests. In uniform traffic at concurrency 24, WRR had the lowest mean latency (120.8 ms) and highest throughput (178.8 requests/s). In non-uniform traffic at concurrency 8, LC led on mean latency (152.5 ms) and throughput (49.7 requests/s). WRR most closely matched modeled worker capacities, producing approximate processing shares of 32.9%, 33.2%, and 33.9%. **Conclusion:** No algorithm led across all conditions. Capacity-aware weighting balanced modeled work, while adaptive connection-based routing performed well in one variable-cost condition. Findings are descriptive and limited by three repetitions and a sleep-based capacity model.

**Keywords:** load balancing, heterogeneous servers, non-uniform workload, response time, Power of Two Choices, Weighted Round Robin

## 1. Introduction

Distributed services use multiple backend instances to process incoming requests. A load balancer assigns each request to a worker, and its policy influences waiting time, throughput, worker utilization, and whether requests accumulate behind one busy server. In web and cloud environments, these effects are shaped by both demand and supply: request processing costs vary, while server instances may have different processing capacities. A policy that distributes equal request counts may therefore distribute unequal work.

This study examines four routing policies. Round Robin (RR) cycles through available workers without considering their current load. Weighted Round Robin (WRR) assigns requests in configured proportions. Least Connections (LC) chooses the worker with the fewest active requests, using the active count as a simple signal of current load. Power of Two Choices (P2C) samples two workers and chooses the one with fewer active requests. These policies represent static equal allocation, static capacity-aware allocation, and two dynamic load-aware approaches. Their effectiveness depends on how well each policy’s information corresponds to actual processing demand.

The research problem is that an equal request distribution is often treated as evidence of balanced load even when request costs and worker speeds differ. Conversely, an uneven request distribution may be appropriate if faster workers receive more work. Prior analytical work on randomized allocation and queueing gives reasons to expect multiple-choice routing to reduce queue buildup [6]–[8], while heterogeneous-system research cautions that methods designed for identical servers may perform poorly when service rates differ [10], [11]. These findings motivate measuring latency distributions and a capacity-aware work proxy alongside request counts.

The project implements a working distributed HTTP system rather than a purely theoretical simulation. One Spring Boot application receives and forwards actual HTTP requests to three worker containers. Workers simulate service time through configurable delays and report health and request statistics. PostgreSQL stores experiment definitions and aggregate results; Redis caches worker health; Prometheus and Grafana support monitoring. A Python workload runner sends requests and saves request-level observations. Python analysis calculates latency and throughput summaries, worker shares, processing-model shares, and load-imbalance coefficients.

The topic is relevant to both systems design and research methodology. A routing policy changes not only how many requests each server receives, but also the queueing conditions experienced by later requests. By holding the request sequence constant while changing the algorithm, the benchmark reduces one source of experimental variation. Repeating each condition and retaining request-level records also makes the analysis inspectable and allows later researchers to compute additional summaries without rerunning the service.

The study addresses three research questions:

- **RQ1:** Under equal worker capacities, how do the four algorithms compare for uniform and non-uniform request costs?
- **RQ2:** Under heterogeneous worker capacities, how do workload type and concurrency relate to latency, throughput, request distribution, and modeled processing imbalance?
- **RQ3:** When comparing the homogeneous baseline with the heterogeneous configuration, what differences are observed, and what conclusions are supported by the experiment?

The contribution is a reproducible, request-level benchmark and a two-experiment comparison. Claims are limited to this three-worker testbed and its controlled sleep-time model. They do not establish a universal best algorithm or predict performance in CPU-bound production systems. The experiments provide an empirical example of why request-count balance and capacity-aware balance should be reported separately.

## 2. Related Studies

Load-balancing research spans web-server architecture, queueing theory, randomized allocation, cloud systems, and heterogeneous clusters. Early web-server studies treated the dispatcher and backend pool as a system whose performance depends on request-routing choices. Cardellini, Colajanni, and Yu reviewed distributed web-server architectures and discussed routing approaches in terms of scalability, availability, and dispatcher information [1], [2]. Their work provides the systems context for this project’s central load balancer and independent workers.

A second theme compares policies through analytical and experimental models. Zhang and Fan developed queueing models for web-server load balancing and compared random routing, RR, and shortest-queue approaches, including finite-buffer effects [3]. Teo and Ayani combined a sixteen-PC testbed with trace-driven simulation to study RR, least-connected, and least-loaded scheduling [4]. Bryhni, Klovning, and Kure compared HTTP load-balancing techniques using ISP traces and analyzed practical routing overhead [5]. These studies show the value of measuring multiple outcomes using implementations or trace-driven models. Their hardware, network, and traffic models differ from the present container experiment, so numerical outcomes are not directly comparable.

A third theme is the analysis of randomized and queue-aware dispatch. Azar et al. established a balanced-allocation result: choosing the less-loaded of two random bins can sharply reduce maximum allocation compared with choosing one bin [6]. Vvedenskaya, Dobrushin, and Karpelevich analyzed the shortest-of-two-queues policy in an asymptotic queueing setting [7]. Mitzenmacher’s supermarket-model analysis studied how two choices affect expected time in a large collection of servers [8]. These works motivate P2C, but their assumptions include asymptotic systems, probabilistic arrivals, or queueing models that differ from this benchmark’s three workers and finite request batches.

A fourth theme concerns applying homogeneous-server policies to unequal servers. Colajanni, Cardellini, and Yu proposed adaptive TTL policies for geographically distributed heterogeneous web servers [9]. Gardner et al. designed speed-aware variants of power-of-d policies and showed that server speed is relevant to performance in heterogeneous systems [10]. Van der Boor et al. survey scalable load-balancing methods and the trade-off between information overhead and delay performance [11]. These studies support treating worker capacity as an explicit factor. This project uses a simpler centralized design and tests configured weights and active-request policies; it does not implement the more advanced speed-aware algorithms in [10].

Finally, service variability and cloud load-balancing studies inform workload design and interpretation. Bramson, Lu, and Prabhakar analyze randomized load balancing with general service-time distributions [12]. Gupta et al. study join-the-shortest-queue behavior for web-server farms with processor sharing and general job sizes [13]. Lu et al. propose Join-Idle-Queue for scalable web services and discuss communication costs of centralized queue-state policies [14]. Surveys by Thakur and Goraya and by Afzal and Kavitha organize cloud load-balancing approaches and metrics, illustrating objectives beyond request count alone [15], [16]. Randles et al. compare distributed cloud load-balancing algorithms, though their algorithms and cloud model differ from this HTTP benchmark [17].

### Table 1. Selected studies and their relevance

| Study | Method/focus | Relevance and difference |
|---|---|---|
| Cardellini et al. [1] | Distributed web-server architecture and routing review | Dispatcher and routing trade-offs; broad review, not this four-policy experiment. |
| Cardellini et al. [2] | Survey of locally distributed web-server systems | Taxonomy of architectures and routing; predates container deployments. |
| Zhang and Fan [3] | Queueing analysis of RR, random, and shortest-queue routing | Shows queue/buffer assumptions matter; analytical two-server model. |
| Teo and Ayani [4] | Testbed plus trace-driven simulation | Empirical comparison precedent; different hardware and policies. |
| Bryhni et al. [5] | Trace-driven scalable web-server comparison | Considers routing overhead and traffic locality. |
| Azar et al. [6] | Balanced-allocation theory | Theoretical basis for two choices; not a direct HTTP experiment. |
| Vvedenskaya et al. [7] | Asymptotic shortest-of-two-queues analysis | Queueing basis for P2C; assumptions differ from this finite testbed. |
| Mitzenmacher [8] | Supermarket model of randomized load balancing | Analyzes two-choice behavior as system size grows. |
| Colajanni et al. [9] | Adaptive routing in heterogeneous web servers | Establishes heterogeneity as a routing factor; uses DNS TTL adaptation. |
| Gardner et al. [10] | Speed-aware power-of-d policies | Directly motivates capacity awareness; this project uses basic P2C/WRR. |
| van der Boor et al. [11] | Survey of scalable load balancing | Frames performance versus state/communication overhead. |
| Bramson et al. [12] | Randomized routing with general service times | Motivates variable request costs; theoretical model. |
| Gupta et al. [13] | JSQ analysis for web-server farms | Connects queue length and job size to web response time. |
| Lu et al. [14] | Join-Idle-Queue for web services | Highlights scaling and dispatcher communication costs. |
| Thakur and Goraya [15] | Cloud load-balancing taxonomy survey | Helps classify static/dynamic policies and metrics. |
| Afzal and Kavitha [16] | Hierarchical cloud load-balancing taxonomy | Reinforces multiple dimensions of load balance. |
| Randles et al. [17] | Distributed cloud algorithm comparison | Comparative-study precedent; different algorithms and workload model. |

The gap addressed here is narrow and practical. Foundational work explains why dynamic or capacity-aware routing may help, but empirical comparisons can use different workloads for different policies or report only request counts. This project reuses each generated request-cost sequence across algorithms within each condition, reports latency percentiles and throughput, and adds a service-time-model proxy for processing distribution. It is an implementation-level comparison, not a new queueing-theory result.

## 3. Methodology

### 3.1 Design and system

This quantitative study uses a controlled, repeated-measures benchmark with actual HTTP requests. Independent variables are algorithm, workload type, concurrency, repetition, and worker configuration. Dependent measures are end-to-end request latency, successful throughput, per-worker request allocation, and imbalance. Algorithms run sequentially through one load balancer, with one active strategy per run. Three backend workers run independently in Docker containers. PostgreSQL stores experiment definitions and aggregates; Redis caches temporary health state. Actuator endpoints expose health and metrics; Prometheus scrapes application metrics and Grafana supports visualization.

The load balancer proxies a request to the selected worker’s `/work` endpoint. Workers sleep for the requested delay multiplied by their capacity-delay factor, return their identity, and update request counters. The benchmark measures actual request/response execution, not latency inferred from an algorithm formula. It therefore captures HTTP routing, concurrency, and worker selection under controlled service-time costs. It does not model CPU instructions, memory pressure, storage, external network latency, multiple load balancers, or production application logic.

### 3.2 Algorithms

RR selects each healthy worker in sequence. It requires little state and aims for equal request counts. LC selects the healthy worker with the fewest active requests. It snapshots counts and atomically reserves the selected worker; if a concurrent request changes that count first, it retries. P2C derives two distinct candidates from a configured seed and request sequence, compares active counts, and atomically reserves the less-active worker; after reservation conflicts it tries the other candidate or another pair. WRR cycles through worker entries in proportion to positive integer weights. All strategies skip workers marked unhealthy, and active counts are released after completion or failure.

### 3.3 Workloads and procedure

Experiment 1 is the homogeneous baseline with equal worker factors and weights. It includes uniform, non-uniform, and bursty workloads at concurrency 8 and 24. Experiment 2 uses worker factors 0.6, 1.0, and 1.5 and weights 5, 3, and 2. It includes uniform and non-uniform workloads at the same concurrency levels. Uniform requests request 100 ms of work. Non-uniform requests draw from light (50 ms), medium (200 ms), and heavy (500 ms) classes with configured probabilities 0.6, 0.3, and 0.1; the realized mix varies by seed.

Each experiment uses four algorithms and three repetitions. Each run contains 300 measured requests, preceded by 30 warm-up requests excluded from the CSV. For every workload, concurrency, and repetition, the Python driver creates a seeded delay sequence and sends the same delays and request sequence identifiers to each algorithm. Algorithm order is shuffled deterministically to reduce systematic ordering bias. Experiment 2 therefore contains 4 algorithms × 2 workloads × 2 concurrency levels × 3 repetitions × 300 requests = 14,400 measured requests. Experiment 1 contains 21,600 measured requests because it includes the additional bursty workload. Raw CSVs are retained separately.

### 3.4 Measures and analysis

Latency is measured by the Python client with a monotonic clock and includes client, load-balancer, network, and worker response time. Mean, median, P95, P99, minimum, and maximum use successful observations. Throughput is successful requests divided by measured run wall time. Worker counts and shares use the worker ID returned with each successful response.

Let pᵢ be worker i’s share of successful requests. The request-count imbalance coefficient is `CV_requests = population_sd(p₁,p₂,p₃) / mean(p₁,p₂,p₃)`. A CV of zero means equal request shares. Because capacity differs in Experiment 2, a second, explicitly model-based metric sums each request’s requested delay multiplied by the selected worker’s capacity-delay factor, converts worker totals to shares, then computes their CV. Neither request share nor this proxy is a direct CPU-utilization measure.

Analysis groups data by algorithm, workload, concurrency, and repetition, calculates one metric record per run, then reports descriptive means and standard deviations across repetitions. Cross-experiment summaries use only uniform and non-uniform conditions common to both experiments. These are condition-level descriptive comparisons: the two experiments do not share request-by-request paired traces. No inferential test or confidence interval was computed.

### 3.5 Ethics and reproducibility

No human participants were recruited, and the benchmark collected no names, personal data, or user-generated traffic. Workloads were generated programmatically and sent to the project’s own backend containers. Raw observations, configuration, analysis CSVs, and graphs are stored in the project. **Ethics determination:** this system-only study contains no human-subject data; confirm with the CSS 410 instructor or institutional policy whether a formal exemption or determination is required, and insert it here. No approval number is claimed in this draft.

The experiment JSON and environment file are included with the project. Reproduction also depends on Docker/Compose, Java 21, Spring Boot 4.x, Python dependencies, and host scheduling. AI assistance helped organize and draft this manuscript and locate bibliographic records. Before submission, the student should verify the original sources, revise the wording, check data against the project files, and disclose AI use according to course policy.

## 4. Results

### 4.1 RQ1: homogeneous baseline

Experiment 1 contains 21,600 successful requests: four algorithms, three workload types, two concurrency levels, three repetitions, and 300 measured requests per run. No request failures were observed. In its equal-capacity configuration, RR and WRR had equal weights and therefore targeted the same request ratio. Under uniform workload, policies produced broadly similar latency and throughput compared with differences across workload types. On non-uniform workload, mean latency point estimates were close at each concurrency, and the leading policy varied by metric rather than producing a consistent winner. P2C and LC lowered request-count imbalance relative to fixed equal routing in some baseline conditions, while RR maintained equal request counts by construction.

The baseline also included bursty traffic. Because Experiment 2 did not include a bursty condition, this workload is excluded from direct cross-experiment comparisons. The baseline therefore provides a broader homogeneous reference, while only uniform and non-uniform results are comparable with Experiment 2.

### 4.2 RQ2: heterogeneous worker capacity

Experiment 2 contains 14,400 successful observations, representing 48 runs of 300 requests and three repetitions per condition. Table 2 reports mean values across repetitions and selected point-estimate leaders. Results vary by workload and concurrency.

**Table 2. Experiment 2 mean results across three repetitions**

| Workload | Concurrency | Lowest mean latency | Lowest P95 | Highest throughput |
|---|---:|---|---|---|
| Uniform | 8 | LC: 117.5 ms | WRR: 192.3 ms | LC: 66.5 req/s |
| Uniform | 24 | WRR: 120.8 ms | RR: 188.4 ms | WRR: 178.8 req/s |
| Non-uniform | 8 | LC: 152.5 ms | LC: 377.0 ms | LC: 49.7 req/s |
| Non-uniform | 24 | WRR: 158.5 ms | WRR: 494.9 ms | P2C: 117.4 req/s; WRR: 117.3 req/s |

For uniform concurrency 8, LC had the lowest mean and highest throughput, while WRR had the best tail percentiles. At concurrency 24, WRR had the lowest mean and median and highest throughput, while RR produced the lowest P95 and P99. For non-uniform concurrency 8, LC led on mean, median, P95, P99, and throughput. At non-uniform concurrency 24, WRR led on mean and P95; LC had the lowest median and modeled processing imbalance; P2C throughput exceeded WRR by only about 0.07 requests/s.

Worker allocation helps explain the fairness differences. Across Experiment 2 conditions, RR assigned approximately 33.3% of requests to each worker. Its modeled work shares were 19.5%, 31.3%, and 49.3% for Workers 1–3. WRR sent approximately 50%, 30%, and 20% of requests; its modeled work shares were 32.9%, 33.2%, and 33.9%. LC request shares were 50.7%, 30.9%, and 18.4%, with modeled shares of 33.7%, 34.9%, and 31.4%. P2C request shares were 44.1%, 32.1%, and 23.8%, with modeled shares of 28.5%, 34.1%, and 37.4%.

RR’s request-count CV was zero because it delivered equal counts. That does not mean its work was balanced in the heterogeneous setup. WRR’s modeled processing CV was zero in the uniform conditions and approximately 0.05–0.06 in non-uniform conditions. LC’s modeled processing CV ranged from about 0.04 to 0.13. These estimates suggest configured weights aligned request assignment with the modeled worker speeds; they are not CPU-utilization results.

### 4.3 RQ3: comparison between experiments

The comparison includes 16 shared algorithm/workload/concurrency conditions (four algorithms, two workloads, two concurrency levels). The generated report averages condition-level percentage changes, giving each condition equal weight. Mean latency was 1.54% lower on average in Experiment 2; median latency was 5.23% higher, P95 14.54% higher, P99 42.98% higher, and throughput 0.31% higher. The mixed changes show that average latency alone hides tail behavior.

This is not a request-paired causal estimate. Traces differ between experiments, although delays are paired across algorithms within each experiment. Experiment 2 also changes both worker delay factors and WRR weights. The results describe the combined configuration change and cannot isolate capacity heterogeneity from weight changes.

For completeness, Appendix B reports the full per-algorithm condition means for both experiments, including median, P95, P99, and throughput. Values are averages of the three per-repetition summaries; they are not request-level pooled estimates.

## 5. Discussion

The main question is answered conditionally: workload and worker capacity were associated with different algorithm outcomes in this testbed. With equal worker capacities, equal request allocation is a reasonable baseline. In Experiment 2, RR continued to equalize request counts but sent the slow worker as many requests as the fast worker. Its modeled processing share on the slow worker exceeded its request share. Equal request distribution was not equal modeled work under heterogeneous capacities.

WRR directly accounted for configured capacity. Its 5:3:2 request ratio matched the inverse delay factors and yielded close to equal modeled processing totals. This is consistent with research that treats server speed as relevant routing information [9]–[11]. It does not establish that the same weights are optimal for real servers: factors were configured, not calibrated from CPU service rates. If capacities change or estimates are inaccurate, fixed weights may become stale.

LC uses current active requests rather than configured speed. Its performance in the non-uniform concurrency-8 condition suggests that active-request information can help when requests have unequal durations. Atomic reservation matters: without it, concurrent requests could all observe a stale low count and select the same worker before any increment becomes visible. The repaired implementation makes reservation race-safe with respect to the counter. However, active connections only approximate remaining work; one heavy request may take longer than several light requests, and LC does not explicitly estimate request size or worker speed.

P2C offers a compromise between random distribution and global state inspection. Balanced-allocation theory explains why choosing the less-loaded of two candidates can improve allocation over one random choice [6]–[8]. P2C did not consistently beat LC or WRR on latency here. Its theoretical motivation assumes queueing and large-system conditions different from this finite three-worker experiment. Its practical strengths are limited sampling and active-count awareness. Seeded candidate generation is reproducible, though concurrent completion timing still affects active counts and reservation retries.

The metrics point to different choices. At non-uniform concurrency 24, WRR led in mean and P95; LC had a slightly lower median and modeled processing imbalance; P2C’s throughput point estimate was effectively tied with WRR. “Best” therefore depends on whether the objective is average or tail response, throughput, equal request counts, or capacity-aware allocation. P95/P99 varied between repetitions in some conditions. The rankings should guide follow-up tests, not be treated as statistically established differences.

The observed fit between WRR weights and modeled work is partly by construction: the configured weights were chosen to match the inverse delay factors. The experiment therefore evaluates behavior under a known, calibrated capacity ratio; it does not show that WRR automatically discovers capacity or that arbitrary weights will balance work. LC responds to active load, but its signal does not encode a worker’s configured speed. These distinctions matter when transferring the findings to environments where capacity estimates and request costs are not known in advance.

Limitations include small scale and a sleep-based capacity model. Containers shared a host, so CPU scheduling and JVM behavior could affect results. Sleep scaling does not model CPU-bound work, storage, memory pressure, garbage collection, or realistic network paths. The processing-share metric is derived from the configured delay factors, not independently measured utilization. Three repetitions are insufficient for strong tail-latency inference; no confidence intervals or hypothesis tests were calculated. Only one load balancer was used, so coordination between dispatchers was not tested. Experiment 2 omitted bursty traffic, so no conclusion can be drawn about bursts under heterogeneous capacity.

Future research should increase repetitions, preserve paired request traces between configurations, and report confidence intervals or paired tests. Worker factors should be calibrated with independent service-time telemetry. Further tests should vary weights separately from capacity factors, add bursty workloads, measure CPU and memory use, and evaluate failures and recovery under traffic. Speed-aware P2C or shortest-expected-delay policies could extend the comparison [10]. These changes would help separate algorithm effects from capacity and weight configuration.

## 6. Conclusion

This project implemented and measured a distributed HTTP benchmark with three worker containers and four algorithms. It preserved the homogeneous baseline and added a heterogeneous experiment with delay factors 0.6, 1.0, and 1.5 and weights 5:3:2. Across 14,400 successful Experiment 2 requests, no algorithm led on every metric. LC performed best on most point estimates for non-uniform traffic at concurrency 8. WRR aligned request shares with configured capacity and produced the most even modeled processing distribution; it led mean latency and throughput for uniform traffic at concurrency 24. RR balanced counts but not modeled work when capacities differed. P2C had mixed results and no consistent overall advantage.

The central conclusion is that performance depends on both request costs and worker capacity, and “balanced” must be defined in relation to the research objective. Weighted allocation is promising for known, stable capacity differences in this testbed; active-load selection may help with variable request costs. Because only three repetitions were run and capacity was modeled with sleep factors, further paired experiments with independent worker-capacity measurements are needed before generalizing.

## References

[1] V. Cardellini, M. Colajanni, and P. S. Yu, “Dynamic load balancing on Web-server systems,” *IEEE Internet Computing*, vol. 3, no. 3, pp. 28–39, May–June 1999. doi: [10.1109/4236.769420](https://doi.org/10.1109/4236.769420).

[2] V. Cardellini, E. Casalicchio, M. Colajanni, and P. S. Yu, “The state of the art in locally distributed Web-server systems,” *ACM Computing Surveys*, vol. 34, no. 2, pp. 263–311, 2002. doi: [10.1145/508352.508355](https://doi.org/10.1145/508352.508355).

[3] Z. Zhang and W. Fan, “Web server load balancing: A queueing analysis,” *European Journal of Operational Research*, vol. 186, no. 2, pp. 681–693, 2008. doi: [10.1016/j.ejor.2007.02.011](https://doi.org/10.1016/j.ejor.2007.02.011).

[4] Y. M. Teo and R. Ayani, “Comparison of load balancing strategies on cluster-based Web servers,” *Simulation*, vol. 77, nos. 5–6, pp. 185–195, 2001. doi: [10.1177/003754970107700504](https://doi.org/10.1177/003754970107700504).

[5] H. Bryhni, E. Klovning, and Ø. Kure, “A comparison of load balancing techniques for scalable Web servers,” *IEEE Network*, vol. 14, no. 4, pp. 58–64, 2000. doi: [10.1109/65.855480](https://doi.org/10.1109/65.855480).

[6] Y. Azar, A. Z. Broder, A. R. Karlin, and E. Upfal, “Balanced allocations,” *SIAM Journal on Computing*, vol. 29, no. 1, pp. 180–200, 1999. doi: [10.1137/S0097539795288490](https://doi.org/10.1137/S0097539795288490).

[7] N. D. Vvedenskaya, R. L. Dobrushin, and F. I. Karpelevich, “Queueing system with selection of the shortest of two queues: An asymptotic approach,” *Problems of Information Transmission*, vol. 32, no. 1, pp. 15–27, 1996. [Publisher record](https://www.mathnet.ru/php/archive.phtml?jrnid=ppi&option_lang=eng&paperid=298&wshow=paper).

[8] M. Mitzenmacher, “The power of two choices in randomized load balancing,” *IEEE Transactions on Parallel and Distributed Systems*, vol. 12, no. 10, pp. 1094–1104, 2001. doi: [10.1109/71.963420](https://doi.org/10.1109/71.963420).

[9] M. Colajanni, V. Cardellini, and P. S. Yu, “Dynamic load balancing in geographically distributed heterogeneous Web servers,” in *Proceedings of the 18th International Conference on Distributed Computing Systems*, 1998, pp. 295–302. doi: [10.1109/ICDCS.1998.679729](https://doi.org/10.1109/ICDCS.1998.679729).

[10] K. Gardner, J. Abdul Jaleel, A. Wickeham, and S. Doroudi, “Scalable load balancing in the presence of heterogeneous servers,” *Performance Evaluation*, vol. 145, Art. no. 102151, 2021. doi: [10.1016/j.peva.2020.102151](https://doi.org/10.1016/j.peva.2020.102151).

[11] M. van der Boor, S. C. Borst, J. S. H. van Leeuwaarden, and D. Mukherjee, “Scalable load balancing in networked systems: A survey of recent advances,” *SIAM Review*, vol. 64, no. 3, pp. 554–622, 2022. doi: [10.1137/20M1323746](https://doi.org/10.1137/20M1323746).

[12] M. Bramson, Y. Lu, and B. Prabhakar, “Randomized load balancing with general service time distributions,” in *Proceedings of the ACM SIGMETRICS International Conference on Measurement and Modeling of Computer Systems*, 2010, pp. 275–286. doi: [10.1145/1811099.1811071](https://doi.org/10.1145/1811099.1811071).

[13] V. Gupta, M. Harchol-Balter, K. Sigman, and W. Whitt, “Analysis of join-the-shortest-queue routing for Web server farms,” *Performance Evaluation*, vol. 64, nos. 9–12, pp. 1062–1081, 2007. doi: [10.1016/j.peva.2007.06.012](https://doi.org/10.1016/j.peva.2007.06.012).

[14] Y. Lu, Q. Xie, G. Kliot, A. Geller, J. R. Larus, and A. Greenberg, “Join-Idle-Queue: A novel load balancing algorithm for dynamically scalable Web services,” *Performance Evaluation*, vol. 68, no. 11, pp. 1056–1071, 2011. doi: [10.1016/j.peva.2011.07.015](https://doi.org/10.1016/j.peva.2011.07.015).

[15] A. Thakur and M. S. Goraya, “A taxonomic survey on load balancing in cloud,” *Journal of Network and Computer Applications*, vol. 98, pp. 43–57, 2017. doi: [10.1016/j.jnca.2017.08.020](https://doi.org/10.1016/j.jnca.2017.08.020).

[16] S. Afzal and G. Kavitha, “Load balancing in cloud computing—A hierarchical taxonomical classification,” *Journal of Cloud Computing*, vol. 8, Art. no. 22, 2019. doi: [10.1186/s13677-019-0146-7](https://doi.org/10.1186/s13677-019-0146-7).

[17] M. Randles, D. Lamb, and A. Taleb-Bendiab, “A comparative study into distributed load balancing algorithms for cloud computing,” in *Proceedings of the 24th IEEE International Conference on Advanced Information Networking and Applications Workshops*, 2010, pp. 551–556. doi: [10.1109/WAINA.2010.85](https://doi.org/10.1109/WAINA.2010.85).

## Appendix A. Data and reproduction record

- Experiment 1 raw observations: `data/raw_requests.csv`.
- Experiment 2 raw observations: `data/experiment2/raw_requests.csv`.
- Experiment 2 configuration: `experiments/heterogeneous_workers.json` and `experiments/heterogeneous_workers.env`.
- Experiment 2 summaries and graphs: `data/experiment2/analysis/`.
- Cross-experiment summaries and graphs: `data/comparison/`.
- Experiment 2 used 300 measured requests per run, concurrency 8 and 24, three repetitions, uniform and non-uniform workloads, 30 warm-up requests, base seed 820, and RR, LC, P2C, and WRR.

**Before submission:** replace the author and affiliation placeholders; confirm the ethics determination with course/institution policy; open and verify each cited source; revise the prose into your own voice; check the course’s AI-use disclosure requirements; and export the approved manuscript as PDF.

## Appendix B. Complete condition-level performance summaries

All values are arithmetic means across the three repetitions for the stated algorithm, workload, and concurrency. Latency is in milliseconds; throughput is successful requests per second.

### Table B1. Experiment 1 homogeneous baseline

| Algorithm | Workload | Concurrency | Mean | Median | P95 | P99 | Req/s |
|---|---|---:|---:|---:|---:|---:|---:|
| LC | Bursty | 8 | 269.2 | 216.0 | 530.1 | 536.3 | 8.6 |
| LC | Bursty | 24 | 266.7 | 214.0 | 530.6 | 535.9 | 8.7 |
| LC | Non-uniform | 8 | 166.9 | 81.9 | 520.2 | 530.7 | 45.4 |
| LC | Non-uniform | 24 | 157.7 | 77.8 | 514.3 | 528.6 | 126.9 |
| LC | Uniform | 8 | 124.5 | 123.5 | 139.6 | 167.4 | 62.8 |
| LC | Uniform | 24 | 142.3 | 140.9 | 179.1 | 199.3 | 157.4 |
| P2C | Bursty | 8 | 269.2 | 214.6 | 530.3 | 536.9 | 8.6 |
| P2C | Bursty | 24 | 266.2 | 214.0 | 529.3 | 535.2 | 8.7 |
| P2C | Non-uniform | 8 | 168.0 | 79.6 | 519.1 | 577.3 | 45.3 |
| P2C | Non-uniform | 24 | 157.0 | 76.1 | 512.6 | 528.8 | 126.9 |
| P2C | Uniform | 8 | 125.8 | 124.6 | 141.9 | 153.6 | 62.0 |
| P2C | Uniform | 24 | 135.1 | 133.4 | 167.5 | 182.1 | 163.4 |
| RR | Bursty | 8 | 269.9 | 214.5 | 530.6 | 537.4 | 8.6 |
| RR | Bursty | 24 | 269.3 | 215.2 | 535.4 | 594.3 | 8.7 |
| RR | Non-uniform | 8 | 169.9 | 83.6 | 524.5 | 535.0 | 44.7 |
| RR | Non-uniform | 24 | 159.4 | 78.5 | 516.0 | 530.6 | 125.7 |
| RR | Uniform | 8 | 123.5 | 123.0 | 139.2 | 144.9 | 63.3 |
| RR | Uniform | 24 | 136.4 | 133.3 | 177.1 | 191.4 | 162.1 |
| WRR | Bursty | 8 | 269.7 | 215.0 | 529.8 | 535.2 | 8.6 |
| WRR | Bursty | 24 | 266.5 | 214.2 | 529.1 | 534.6 | 8.7 |
| WRR | Non-uniform | 8 | 166.4 | 79.3 | 520.5 | 535.6 | 45.7 |
| WRR | Non-uniform | 24 | 158.3 | 78.5 | 515.9 | 530.1 | 125.7 |
| WRR | Uniform | 8 | 122.5 | 120.8 | 140.2 | 147.4 | 63.6 |
| WRR | Uniform | 24 | 135.5 | 135.1 | 160.7 | 177.5 | 166.9 |

### Table B2. Experiment 2 heterogeneous workers

| Algorithm | Workload | Concurrency | Mean | Median | P95 | P99 | Req/s |
|---|---|---:|---:|---:|---:|---:|---:|
| LC | Non-uniform | 8 | 152.5 | 89.0 | 377.0 | 844.3 | 49.7 |
| LC | Non-uniform | 24 | 162.2 | 92.2 | 499.6 | 848.0 | 116.5 |
| LC | Uniform | 8 | 117.5 | 101.1 | 194.0 | 201.3 | 66.5 |
| LC | Uniform | 24 | 130.6 | 121.5 | 261.7 | 323.7 | 173.6 |
| P2C | Non-uniform | 8 | 163.3 | 98.6 | 502.2 | 851.5 | 46.2 |
| P2C | Non-uniform | 24 | 162.8 | 94.4 | 564.8 | 849.3 | 117.4 |
| P2C | Uniform | 8 | 125.4 | 123.1 | 195.6 | 203.1 | 62.4 |
| P2C | Uniform | 24 | 124.0 | 121.3 | 195.5 | 206.7 | 178.5 |
| RR | Non-uniform | 8 | 180.0 | 95.3 | 573.5 | 855.3 | 41.5 |
| RR | Non-uniform | 24 | 177.2 | 99.2 | 508.8 | 852.6 | 110.3 |
| RR | Uniform | 8 | 134.5 | 127.4 | 196.0 | 201.7 | 58.0 |
| RR | Uniform | 24 | 129.2 | 123.0 | 188.4 | 197.0 | 169.1 |
| WRR | Non-uniform | 8 | 158.6 | 91.7 | 567.0 | 853.9 | 47.4 |
| WRR | Non-uniform | 24 | 158.5 | 93.5 | 494.9 | 845.7 | 117.3 |
| WRR | Uniform | 8 | 119.2 | 112.5 | 192.3 | 197.9 | 65.3 |
| WRR | Uniform | 24 | 120.8 | 117.6 | 191.6 | 205.3 | 178.8 |
