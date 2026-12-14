package com.example.load_balancing.algorithm;

import static org.junit.jupiter.api.Assertions.*;
import com.example.load_balancing.worker.WorkerNode;
import java.net.URI; import java.util.List;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;

class StrategiesTest {
 private List<WorkerNode> nodes(){return List.of(new WorkerNode("a",URI.create("http://a"),1),new WorkerNode("b",URI.create("http://b"),2),new WorkerNode("c",URI.create("http://c"),3));}
 @Test void roundRobinRotatesAcrossWorkers(){var s=new Strategies().get("ROUND_ROBIN");var w=nodes();assertEquals(List.of("a","b","c","a"),java.util.stream.IntStream.range(0,4).mapToObj(i->s.chooseAndReserve(w,i).id()).toList());}
 @Test void leastConnectionsChoosesAndReservesTheSmallestActiveCount(){var w=nodes();w.get(0).tryReserve(0);w.get(1).tryReserve(0);w.get(1).tryReserve(1);assertEquals("c",new Strategies().get("LEAST_CONNECTIONS").chooseAndReserve(w,0).id());}
 @Test void algorithmsSkipUnhealthyWorkersAndFailWhenAllAreUnavailable(){var w=nodes();w.get(1).healthy(false);for(var name:List.of("ROUND_ROBIN","LEAST_CONNECTIONS","POWER_OF_TWO","WEIGHTED_ROUND_ROBIN")){var selected=new Strategies().get(name).chooseAndReserve(w,3);assertNotEquals("b",selected.id());selected.finish(1);}w.forEach(n->n.healthy(false));for(var name:List.of("ROUND_ROBIN","LEAST_CONNECTIONS","POWER_OF_TWO","WEIGHTED_ROUND_ROBIN"))assertThrows(java.util.NoSuchElementException.class,()->new Strategies().get(name).chooseAndReserve(w,3));}
 @Test void powerOfTwoAlwaysReturnsAnAvailableCandidate(){var w=nodes();var strategies=new Strategies();strategies.setPowerOfTwoSeed(410);var s=strategies.get("POWER_OF_TWO");for(int i=0;i<100;i++)assertTrue(w.contains(s.chooseAndReserve(w,i)));}
 @Test void powerOfTwoProducesRepeatableChoicesForSameSeedAndSequence(){var first=new Strategies();var second=new Strategies();first.setPowerOfTwoSeed(99);second.setPowerOfTwoSeed(99);var a=nodes();var b=nodes();for(int i=0;i<30;i++){var left=first.get("POWER_OF_TWO").chooseAndReserve(a,i);var right=second.get("POWER_OF_TWO").chooseAndReserve(b,i);assertEquals(left.id(),right.id());left.finish(1);right.finish(1);}}
 @Test void weightedRoundRobinRespectsIntegerWeights(){var w=nodes();var s=new Strategies().get("WEIGHTED_ROUND_ROBIN");var counts=new java.util.HashMap<String,Integer>();for(int i=0;i<60;i++)counts.merge(s.chooseAndReserve(w,i).id(),1,Integer::sum);assertEquals(10,counts.get("a"));assertEquals(20,counts.get("b"));assertEquals(30,counts.get("c"));}
 @Test void concurrentLeastConnectionsReservationsSpreadEvenly() throws Exception {var w=nodes();var s=new Strategies().get("LEAST_CONNECTIONS");var gate=new CountDownLatch(1);var pool=Executors.newFixedThreadPool(12);try{var futures=java.util.stream.IntStream.range(0,12).mapToObj(i->pool.submit(()->{gate.await();return s.chooseAndReserve(w,i);})).toList();gate.countDown();var held=new java.util.ArrayList<WorkerNode>();for(var f:futures)held.add(f.get(5,TimeUnit.SECONDS));assertEquals(List.of(4,4,4),w.stream().map(WorkerNode::active).toList());held.forEach(n->n.finish(1));}finally{pool.shutdownNow();}}
 @Test void activeCountReturnsToZeroAfterCompletion(){var n=nodes().getFirst();assertTrue(n.tryReserve(0));n.finish(1_000_000);assertEquals(0,n.active());assertEquals(1,n.completed());assertEquals(1,n.averageMillis());}
 @Test void unknownAlgorithmFailsFast(){assertThrows(IllegalArgumentException.class,()->new Strategies().get("MAGIC"));}
}
