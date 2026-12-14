package com.example.load_balancing.worker;
import java.util.Map;
import java.util.concurrent.atomic.LongAdder;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
@RestController public class WorkerController {
 @Value("${worker.id:local-worker}") String id; @Value("${worker.capacity-delay-factor:1.0}") double factor;
 private final LongAdder completed=new LongAdder(), totalNanos=new LongAdder(); private final java.util.concurrent.atomic.AtomicInteger active=new java.util.concurrent.atomic.AtomicInteger();
 @GetMapping("/internal/health") org.springframework.http.ResponseEntity<Map<String,Object>> health(){return org.springframework.http.ResponseEntity.ok().header("X-Worker-Capacity-Delay-Factor",Double.toString(factor)).body(Map.of("status","UP","workerId",id,"capacityDelayFactor",factor));}
 @GetMapping("/internal/stats") Map<String,Object> stats(){long n=completed.sum();return Map.of("workerId",id,"completed",n,"active",active.get(),"capacityDelayFactor",factor,"averageProcessingMillis",n==0?0:totalNanos.sum()/1_000_000.0/n);}
 @GetMapping("/work") Map<String,Object> work(@RequestParam(defaultValue="0") long delayMs) throws InterruptedException {
  active.incrementAndGet(); long start=System.nanoTime(); try { long delay=Math.max(0,Math.min(30000,(long)(delayMs*factor))); if(delay>0)Thread.sleep(delay); completed.increment(); totalNanos.add(System.nanoTime()-start); return Map.of("workerId",id,"delayMs",delay,"completed",completed.sum()); } finally {active.decrementAndGet();}
 }
}
