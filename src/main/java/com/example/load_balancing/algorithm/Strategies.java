package com.example.load_balancing.algorithm;

import com.example.load_balancing.worker.WorkerNode;
import java.util.*;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.stereotype.Component;

@Component
public class Strategies {
    private final AtomicLong rr=new AtomicLong(); private final Random random=new Random();
    public BalancingStrategy get(String key) {
        String name=key==null?"ROUND_ROBIN":key.toUpperCase(Locale.ROOT);
        return switch(name) {
            case "LEAST_CONNECTIONS" -> new BalancingStrategy(){public String name(){return name;} public WorkerNode choose(List<WorkerNode>w){return w.stream().min(Comparator.comparingInt(WorkerNode::active)).orElseThrow();}};
            case "POWER_OF_TWO" -> new BalancingStrategy(){public String name(){return name;} public WorkerNode choose(List<WorkerNode>w){if(w.size()<2)return w.getFirst(); int a=random.nextInt(w.size()),b; do{b=random.nextInt(w.size());}while(b==a); return w.get(a).active()<=w.get(b).active()?w.get(a):w.get(b);}};
            case "WEIGHTED_ROUND_ROBIN" -> new BalancingStrategy(){public String name(){return name;} public WorkerNode choose(List<WorkerNode>w){int total=w.stream().mapToInt(WorkerNode::weight).sum(); int ticket=(int)Math.floorMod(rr.getAndIncrement(),total); for(WorkerNode n:w){ticket-=n.weight();if(ticket<0)return n;}return w.getLast();}};
            case "ROUND_ROBIN" -> new BalancingStrategy(){public String name(){return name;} public WorkerNode choose(List<WorkerNode>w){return w.get((int)Math.floorMod(rr.getAndIncrement(),w.size()));}};
            default -> throw new IllegalArgumentException("Unknown algorithm: "+name);
        };
    }
}
