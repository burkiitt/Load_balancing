package com.example.load_balancing.experiment;
import java.util.*; import org.springframework.data.jpa.repository.JpaRepository;
public interface ExperimentResultRepository extends JpaRepository<ExperimentResult,UUID> { List<ExperimentResult> findByExperimentIdOrderByWorkloadAscConcurrencyAscAlgorithmAscRepetitionAsc(UUID experimentId); }
