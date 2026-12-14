package com.example.load_balancing.algorithm;

import static org.junit.jupiter.api.Assertions.*;
import com.example.load_balancing.worker.WorkerNode;
import java.net.URI; import java.util.List;
import org.junit.jupiter.api.Test;

class StrategiesTest {
 private List<WorkerNode> nodes(){return List.of(new WorkerNode("a",URI.create("http://a"),1),new WorkerNode("b",URI.create("http://b"),2),new WorkerNode("c",URI.create("http://c"),3));}
 @Test void roundRobinRotatesAcrossWorkers(){var s=new Strategies().get("ROUND_ROBIN");var w=nodes();assertEquals(List.of("a","b","c","a"),java.util.stream.IntStream.range(0,4).mapToObj(i->s.choose(w).id()).toList());}
 @Test void leastConnectionsChoosesSmallestActiveCount(){var w=nodes();w.get(0).begin();w.get(1).begin();w.get(1).begin();assertEquals("c",new Strategies().get("LEAST_CONNECTIONS").choose(w).id());}
 @Test void powerOfTwoAlwaysReturnsAnAvailableCandidate(){var w=nodes();var s=new Strategies().get("POWER_OF_TWO");for(int i=0;i<100;i++)assertTrue(w.contains(s.choose(w)));}
 @Test void weightedRoundRobinRespectsIntegerWeights(){var w=nodes();var s=new Strategies().get("WEIGHTED_ROUND_ROBIN");var counts=new java.util.HashMap<String,Integer>();for(int i=0;i<60;i++)counts.merge(s.choose(w).id(),1,Integer::sum);assertEquals(10,counts.get("a"));assertEquals(20,counts.get("b"));assertEquals(30,counts.get("c"));}
 @Test void activeCountReturnsToZeroAfterCompletion(){var n=nodes().getFirst();n.begin();n.finish(1_000_000);assertEquals(0,n.active());assertEquals(1,n.completed());assertEquals(1,n.averageMillis());}
 @Test void unknownAlgorithmFailsFast(){assertThrows(IllegalArgumentException.class,()->new Strategies().get("MAGIC"));}
}
