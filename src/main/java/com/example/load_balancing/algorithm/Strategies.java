package com.example.load_balancing.algorithm;

import com.example.load_balancing.worker.WorkerNode;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.stereotype.Component;

@Component
public class Strategies {
    private final AtomicLong rr=new AtomicLong(),weighted=new AtomicLong(),p2cSeed=new AtomicLong(0);
    private final Object rrLock=new Object(),weightedLock=new Object();

    public void setPowerOfTwoSeed(long seed){p2cSeed.set(seed);}

    public BalancingStrategy get(String key) {
        String name=key==null?"ROUND_ROBIN":key.toUpperCase(Locale.ROOT);
        return switch(name) {
            case "LEAST_CONNECTIONS" -> new BalancingStrategy(){
                public String name(){return name;}
                public WorkerNode chooseAndReserve(List<WorkerNode>w,long sequence){
                    while(true){
                        List<Snapshot> ordered=w.stream().filter(WorkerNode::healthy).map(n->new Snapshot(n,n.active())).sorted(Comparator.comparingInt(Snapshot::active)).toList();if(ordered.isEmpty())throw new NoSuchElementException("No healthy workers");
                        for(Snapshot s:ordered)if(s.worker().tryReserve(s.active()))return s.worker();
                        Thread.onSpinWait();
                    }
                }
            };
            case "POWER_OF_TWO" -> new BalancingStrategy(){
                public String name(){return name;}
                public WorkerNode chooseAndReserve(List<WorkerNode>w,long sequence){
                    if(w.isEmpty())throw new NoSuchElementException("No healthy workers");
                    for(int retry=0;;retry++){
                        List<WorkerNode> live=w.stream().filter(WorkerNode::healthy).toList();if(live.isEmpty())throw new NoSuchElementException("No healthy workers");
                        if(live.size()==1){WorkerNode n=live.getFirst();int a=n.active();if(n.tryReserve(a))return n;continue;}
                        int[] pair=pair(live.size(),sequence,retry);WorkerNode a=live.get(pair[0]),b=live.get(pair[1]);int aa=a.active(),ba=b.active();
                        Snapshot first=aa<=ba?new Snapshot(a,aa):new Snapshot(b,ba),second=aa<=ba?new Snapshot(b,ba):new Snapshot(a,aa);
                        if(first.worker().tryReserve(first.active()))return first.worker();if(second.worker().tryReserve(second.active()))return second.worker();Thread.onSpinWait();
                    }
                }
            };
            case "WEIGHTED_ROUND_ROBIN" -> new BalancingStrategy(){
                public String name(){return name;}
                public WorkerNode chooseAndReserve(List<WorkerNode>w,long sequence){synchronized(weightedLock){while(true){List<WorkerNode> live=w.stream().filter(WorkerNode::healthy).toList();if(live.isEmpty())throw new NoSuchElementException("No healthy workers");int total=live.stream().mapToInt(WorkerNode::weight).sum();int ticket=(int)Math.floorMod(weighted.getAndIncrement(),total);for(WorkerNode n:live){ticket-=n.weight();if(ticket<0){int a=n.active();if(n.tryReserve(a))return n;break;}}Thread.onSpinWait();}}}
            };
            case "ROUND_ROBIN" -> new BalancingStrategy(){
                public String name(){return name;}
                public WorkerNode chooseAndReserve(List<WorkerNode>w,long sequence){synchronized(rrLock){while(true){List<WorkerNode> live=w.stream().filter(WorkerNode::healthy).toList();if(live.isEmpty())throw new NoSuchElementException("No healthy workers");WorkerNode n=live.get((int)Math.floorMod(rr.getAndIncrement(),live.size()));int a=n.active();if(n.tryReserve(a))return n;Thread.onSpinWait();}}}
            };
            default -> throw new IllegalArgumentException("Unknown algorithm: "+name);
        };
    }

    private int[] pair(int size,long requestSequence,int retry){
        long state=p2cSeed.get() ^ (requestSequence*0x9E3779B97F4A7C15L) ^ (retry*0xD1B54A32D192ED03L);
        long x=mix64(state);int a=(int)Long.remainderUnsigned(x,size);x=mix64(x);int b=(int)Long.remainderUnsigned(x,size-1);if(b>=a)b++;return new int[]{a,b};
    }
    private long mix64(long z){z=(z^(z>>>30))*0xBF58476D1CE4E5B9L;z=(z^(z>>>27))*0x94D049BB133111EBL;return z^(z>>>31);}
    private record Snapshot(WorkerNode worker,int active){}
}
