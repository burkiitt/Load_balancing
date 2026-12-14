package com.example.load_balancing.experiment;
import jakarta.persistence.*; import java.time.Instant; import java.util.UUID;
@Entity @Table(name="experiment_runs") public class ExperimentRun {
 @Id private UUID id; @Column(nullable=false) private String name; @Column(nullable=false) private String configuration; @Column(nullable=false) private String status; @Column(name="created_at",nullable=false) private Instant createdAt;
 protected ExperimentRun(){} public ExperimentRun(String name,String configuration){this.id=UUID.randomUUID();this.name=name;this.configuration=configuration;this.status="CREATED";this.createdAt=Instant.now();}
 public UUID getId(){return id;} public String getName(){return name;} public String getConfiguration(){return configuration;} public String getStatus(){return status;} public Instant getCreatedAt(){return createdAt;} public void setStatus(String s){status=s;}
}
