package com.example.load_balancing.worker;
import java.net.URI; import java.net.http.*; import java.time.Duration; import java.util.*;
import java.util.concurrent.TimeUnit;
import org.springframework.data.redis.core.StringRedisTemplate;
import io.micrometer.core.instrument.FunctionCounter;
import io.micrometer.core.instrument.Gauge;
import io.micrometer.core.instrument.MeterRegistry;
import org.springframework.beans.factory.annotation.Value; import org.springframework.scheduling.annotation.Scheduled; import org.springframework.stereotype.Component;
@Component public class WorkerRegistry {
 private final List<WorkerNode> workers; private final StringRedisTemplate redis; private final HttpClient client=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1)).build();
 public WorkerRegistry(@Value("${benchmark.workers:worker-1=http://worker-1:8080;1,worker-2=http://worker-2:8080;1,worker-3=http://worker-3:8080;1}") String config,StringRedisTemplate redis,MeterRegistry meters) { this.redis=redis;
  workers=Arrays.stream(config.split(",")).map(s->{String[] p=s.trim().split("=",2);if(p.length!=2)throw new IllegalArgumentException("Invalid worker entry: "+s);String[] u=p[1].split(";",-1);int weight=u.length>1?Integer.parseInt(u[1]):1;double factor=u.length>2?Double.parseDouble(u[2]):1.0;return new WorkerNode(p[0],URI.create(u[0]),weight,factor);}).toList();
  workers.forEach(w->{Gauge.builder("benchmark.worker.active.requests",w,n->n.active()).tag("worker",w.id()).register(meters);FunctionCounter.builder("benchmark.worker.requests.completed",w,n->n.completed()).tag("worker",w.id()).register(meters);});
 }
 public List<WorkerNode> available(){return workers.stream().filter(WorkerNode::healthy).toList();} public List<WorkerNode> all(){return workers;}
 @Scheduled(fixedDelayString="${benchmark.health-check-ms:5000}") public void check(){ for(WorkerNode w:workers){try{var r=client.send(HttpRequest.newBuilder(w.baseUri().resolve("/internal/health")).timeout(Duration.ofSeconds(2)).GET().build(),HttpResponse.BodyHandlers.discarding());w.healthy(r.statusCode()/100==2);r.headers().firstValue("X-Worker-Capacity-Delay-Factor").ifPresent(v->w.reportedCapacityDelayFactor(Double.parseDouble(v)));}catch(Exception e){w.healthy(false);} try{redis.opsForValue().set("worker:health:"+w.id(),w.healthy()?"HEALTHY":"UNHEALTHY",15,TimeUnit.SECONDS);}catch(Exception ignored){/* Local health state remains authoritative if Redis is unavailable. */}} }
}
