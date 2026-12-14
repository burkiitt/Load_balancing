CREATE TABLE experiment_results (
    id UUID PRIMARY KEY,
    experiment_id UUID NOT NULL REFERENCES experiment_runs(id) ON DELETE CASCADE,
    algorithm VARCHAR(64) NOT NULL,
    workload VARCHAR(64) NOT NULL,
    concurrency INTEGER NOT NULL CHECK (concurrency > 0),
    repetition INTEGER NOT NULL CHECK (repetition >= 0),
    metrics_json TEXT NOT NULL,
    CONSTRAINT uq_experiment_result_run UNIQUE (experiment_id, algorithm, workload, concurrency, repetition)
);
