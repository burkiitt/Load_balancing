package com.example.load_balancing.experiment;
import java.util.UUID; import org.springframework.data.jpa.repository.JpaRepository;
public interface ExperimentRepository extends JpaRepository<ExperimentRun,UUID> {}
