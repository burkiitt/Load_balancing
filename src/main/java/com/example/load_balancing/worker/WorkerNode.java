package com.example.load_balancing.worker;

import java.net.URI;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.LongAdder;

public class WorkerNode {
    private final String id;
    private final URI baseUri;
    private final int weight;
    private final double capacityDelayFactor;
    private final AtomicInteger active = new AtomicInteger();
    private final LongAdder completed = new LongAdder();
    private final LongAdder totalNanos = new LongAdder();
    private volatile boolean healthy = true;
    private volatile double reportedCapacityDelayFactor = -1.0;

    public WorkerNode(String id, URI baseUri, int weight) { this(id,baseUri,weight,1.0); }
    public WorkerNode(String id, URI baseUri, int weight,double capacityDelayFactor) { this.id=id; this.baseUri=baseUri; if(weight<1)throw new IllegalArgumentException("weight must be positive"); if(!Double.isFinite(capacityDelayFactor)||capacityDelayFactor<=0)throw new IllegalArgumentException("capacity delay factor must be positive"); this.weight=weight;this.capacityDelayFactor=capacityDelayFactor; }
    public String id(){return id;} public URI baseUri(){return baseUri;} public int weight(){return weight;} public double capacityDelayFactor(){return capacityDelayFactor;}
    public int active(){return active.get();} public long completed(){return completed.sum();}
    public double averageMillis(){long n=completed(); return n==0?0:totalNanos.sum()/1_000_000.0/n;}
    public boolean healthy(){return healthy;} public void healthy(boolean value){healthy=value;}
    public double reportedCapacityDelayFactor(){return reportedCapacityDelayFactor;} public void reportedCapacityDelayFactor(double value){reportedCapacityDelayFactor=value;}
    public boolean tryReserve(int expectedActive){return healthy&&active.compareAndSet(expectedActive,expectedActive+1);}
    public void finish(long nanos){active.decrementAndGet(); completed.increment(); totalNanos.add(nanos);}
}
