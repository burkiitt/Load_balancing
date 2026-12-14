package com.example.load_balancing.experiment;
import tools.jackson.core.JacksonException; import tools.jackson.databind.ObjectMapper;
import jakarta.validation.Valid; import jakarta.validation.constraints.*; import java.util.*;
import org.springframework.http.HttpStatus; import org.springframework.web.bind.annotation.*; import org.springframework.web.server.ResponseStatusException;
@RestController @RequestMapping("/api/v1/experiments") public class ExperimentController {
 public record CreateRequest(@NotBlank @Size(max=200) String name, Map<String,Object> configuration) {}
 public record ResultInput(@NotBlank String algorithm,@NotBlank String workload,@Min(1) int concurrency,@Min(0) int repetition,Map<String,Object> metrics) {}
 private final ExperimentRepository repository; private final ExperimentResultRepository resultRepository; private final ObjectMapper mapper; public ExperimentController(ExperimentRepository repository,ExperimentResultRepository resultRepository,ObjectMapper mapper){this.repository=repository;this.resultRepository=resultRepository;this.mapper=mapper;}
 @PostMapping @ResponseStatus(HttpStatus.CREATED) Map<String,Object> create(@Valid @RequestBody CreateRequest r) throws JacksonException {var x=repository.save(new ExperimentRun(r.name(),mapper.writeValueAsString(r.configuration()==null?Map.of():r.configuration())));return view(x);}
 @GetMapping List<Map<String,Object>> list(){return repository.findAll().stream().map(this::view).toList();}
 @GetMapping("/{id}") Map<String,Object> get(@PathVariable UUID id){return view(repository.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND)));}
 @PostMapping("/{id}/start") Map<String,Object> start(@PathVariable UUID id){var x=repository.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));x.setStatus("READY");return view(repository.save(x));}
 @PostMapping("/{id}/results") @ResponseStatus(HttpStatus.CREATED) Map<String,Object> saveResults(@PathVariable UUID id,@Valid @RequestBody List<@Valid ResultInput> inputs) throws JacksonException {
  var experiment=repository.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));
  var saved=inputs.stream().map(r->{try{return resultRepository.save(new ExperimentResult(experiment,r.algorithm(),r.workload(),r.concurrency(),r.repetition(),mapper.writeValueAsString(r.metrics()==null?Map.of():r.metrics())));}catch(JacksonException e){throw new IllegalArgumentException("Metrics are not JSON serializable",e);}}).toList();
  experiment.setStatus("COMPLETED");repository.save(experiment);return Map.of("experimentId",id,"persistedRows",saved.size());
 }
 @GetMapping("/{id}/results") Map<String,Object> results(@PathVariable UUID id){var x=repository.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));return Map.of("id",id,"status",x.getStatus(),"results",resultRepository.findByExperimentIdOrderByWorkloadAscConcurrencyAscAlgorithmAscRepetitionAsc(id).stream().map(r->Map.of("algorithm",r.getAlgorithm(),"workload",r.getWorkload(),"concurrency",r.getConcurrency(),"repetition",r.getRepetition(),"metrics",r.getMetricsJson())).toList());}
 private Map<String,Object> view(ExperimentRun x){return Map.of("id",x.getId(),"name",x.getName(),"configuration",x.getConfiguration(),"status",x.getStatus(),"createdAt",x.getCreatedAt());}
}
