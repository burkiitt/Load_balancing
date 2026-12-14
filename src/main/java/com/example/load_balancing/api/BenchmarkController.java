package com.example.load_balancing.api;
import com.example.load_balancing.algorithm.*; import com.example.load_balancing.worker.*;
import java.net.URI; import java.net.http.*; import java.time.Duration; import java.util.*; import java.util.concurrent.atomic.LongAdder;
import org.springframework.http.*; import org.springframework.web.bind.annotation.*; import org.springframework.web.server.ResponseStatusException;
@RestController @RequestMapping("/api/v1") public class BenchmarkController {
 private final WorkerRegistry registry; private final Strategies strategies; private final HttpClient client=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
 private volatile String activeAlgorithm="ROUND_ROBIN"; private final LongAdder successes=new LongAdder(),failures=new LongAdder(),latencyNanos=new LongAdder();
 public BenchmarkController(WorkerRegistry r,Strategies s){registry=r;strategies=s;}
 @GetMapping("/algorithms") Map<String,Object> algorithms(){return Map.of("algorithms",List.of("ROUND_ROBIN","LEAST_CONNECTIONS","POWER_OF_TWO","WEIGHTED_ROUND_ROBIN"),"active",activeAlgorithm);}
 @PutMapping("/algorithms/active") Map<String,String> select(@RequestBody Map<String,String> body){String requested=body.getOrDefault("algorithm","").toUpperCase(Locale.ROOT);strategies.get(requested);activeAlgorithm=requested;return Map.of("active",activeAlgorithm);}
 @GetMapping("/workers") List<Map<String,Object>> workers(){return registry.all().stream().map(w->Map.<String,Object>of("id",w.id(),"url",w.baseUri().toString(),"healthy",w.healthy(),"active",w.active(),"completed",w.completed(),"averageMillis",w.averageMillis(),"weight",w.weight())).toList();}
 @GetMapping("/workers/{id}/metrics") Map<String,Object> workerMetrics(@PathVariable String id){return registry.all().stream().filter(w->w.id().equals(id)).findFirst().map(w->Map.<String,Object>of("workerId",id,"healthy",w.healthy(),"active",w.active(),"completed",w.completed(),"averageMillis",w.averageMillis())).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));}
 @GetMapping("/route") ResponseEntity<String> route(@RequestParam(defaultValue="0") long delayMs){long start=System.nanoTime();WorkerNode selected=null;boolean begun=false;try{
   List<WorkerNode> available=registry.available();if(available.isEmpty())throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"No healthy workers");selected=strategies.get(activeAlgorithm).choose(available);selected.begin();begun=true;
   URI uri=selected.baseUri().resolve("/work?delayMs="+Math.max(0,Math.min(30000,delayMs)));HttpResponse<String> response=client.send(java.net.http.HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(35)).GET().build(),HttpResponse.BodyHandlers.ofString());
   if(response.statusCode()>=500){selected.healthy(false);throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"Worker failed");}successes.increment();return ResponseEntity.status(response.statusCode()).header("X-Worker-Id",selected.id()).body(response.body());
  }catch(ResponseStatusException e){failures.increment();throw e;}catch(Exception e){failures.increment();if(selected!=null)selected.healthy(false);throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"Worker request failed",e);}finally{long elapsed=System.nanoTime()-start;latencyNanos.add(elapsed);if(begun)selected.finish(elapsed);}}
 @GetMapping("/metrics/summary") Map<String,Object> summary(){long ok=successes.sum(),bad=failures.sum(),n=ok+bad;double mean=n==0?0:latencyNanos.sum()/1_000_000.0/n;return Map.of("algorithm",activeAlgorithm,"successfulRequests",ok,"failedRequests",bad,"meanLatencyMillis",mean,"workers",workers());}
}
