package com.example.load_balancing.experiment;

import jakarta.persistence.*;
import java.util.UUID;

@Entity @Table(name="experiment_results")
public class ExperimentResult {
    @Id private UUID id;
    @ManyToOne(fetch=FetchType.LAZY,optional=false) @JoinColumn(name="experiment_id",nullable=false) private ExperimentRun experiment;
    @Column(nullable=false) private String algorithm;
    @Column(nullable=false) private String workload;
    @Column(nullable=false) private int concurrency;
    @Column(nullable=false) private int repetition;
    @Column(name="metrics_json",nullable=false,columnDefinition="TEXT") private String metricsJson;
    protected ExperimentResult(){}
    public ExperimentResult(ExperimentRun experiment,String algorithm,String workload,int concurrency,int repetition,String metricsJson){this.id=UUID.randomUUID();this.experiment=experiment;this.algorithm=algorithm;this.workload=workload;this.concurrency=concurrency;this.repetition=repetition;this.metricsJson=metricsJson;}
    public UUID getId(){return id;} public String getAlgorithm(){return algorithm;} public String getWorkload(){return workload;} public int getConcurrency(){return concurrency;} public int getRepetition(){return repetition;} public String getMetricsJson(){return metricsJson;}
}
