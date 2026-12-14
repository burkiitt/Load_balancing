CREATE TABLE experiment_runs (
    id UUID PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    configuration TEXT NOT NULL,
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);
