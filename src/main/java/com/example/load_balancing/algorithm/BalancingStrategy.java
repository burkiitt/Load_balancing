package com.example.load_balancing.algorithm;

import com.example.load_balancing.worker.WorkerNode;
import java.util.List;

public interface BalancingStrategy {
    String name();
    WorkerNode choose(List<WorkerNode> workers);
}
