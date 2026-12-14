package com.example.load_balancing.algorithm;

import com.example.load_balancing.worker.WorkerNode;
import java.util.List;

public interface BalancingStrategy {
    String name();
    /** Selects a worker and reserves one active-request slot before returning it. */
    WorkerNode chooseAndReserve(List<WorkerNode> workers,long requestSequence);
}
