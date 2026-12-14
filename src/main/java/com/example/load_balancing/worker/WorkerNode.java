package com.example.load_balancing.worker;

import java.net.URI;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.LongAdder;

public class WorkerNode {
    private final String id;
    private final URI baseUri;
    private final int weight;
    private final AtomicInteger active = new AtomicInteger();
    private final LongAdder completed = new LongAdder();
    private final LongAdder totalNanos = new LongAdder();
    private volatile boolean healthy = true;

    public WorkerNode(String id, URI baseUri, int weight) { this.id=id; this.baseUri=baseUri; this.weight=Math.max(1,weight); }
    public String id(){return id;} public URI baseUri(){return baseUri;} public int weight(){return weight;}
    public int active(){return active.get();} public long completed(){return completed.sum();}
    public double averageMillis(){long n=completed(); return n==0?0:totalNanos.sum()/1_000_000.0/n;}
    public boolean healthy(){return healthy;} public void healthy(boolean value){healthy=value;}
    public int begin(){return active.incrementAndGet();}
    public void finish(long nanos){active.decrementAndGet(); completed.increment(); totalNanos.add(nanos);}
}
