-- Projection only: authoritative files/checkpoints/attempt ledgers remain on disk.
CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
CREATE TABLE datasets(id TEXT PRIMARY KEY, manifest_id TEXT NOT NULL UNIQUE, payload TEXT NOT NULL,
 signature TEXT NOT NULL, source_digest TEXT NOT NULL);
CREATE TABLE cases(dataset_id TEXT NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
 case_id TEXT NOT NULL, case_fingerprint TEXT NOT NULL, reference_sha256 TEXT,
 domain TEXT, reasoning TEXT, payload TEXT NOT NULL, PRIMARY KEY(dataset_id,case_id),
 UNIQUE(dataset_id,case_fingerprint));
CREATE INDEX cases_filter ON cases(dataset_id,domain,reasoning,case_id);
CREATE TABLE experiments(id TEXT PRIMARY KEY, dataset_id TEXT REFERENCES datasets(id),
 config_fingerprint TEXT, kind TEXT NOT NULL CHECK(kind IN ('ACTUAL','MOCK','SYNTHETIC','SIMULATED')),
 mode TEXT NOT NULL, canonical INTEGER NOT NULL CHECK(canonical IN (0,1)), read_only INTEGER NOT NULL,
 payload TEXT NOT NULL, signature TEXT NOT NULL, source_digest TEXT NOT NULL,
 UNIQUE(id,kind));
CREATE TABLE candidate_outputs(experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
 request_fingerprint TEXT NOT NULL, dataset_id TEXT NOT NULL, case_id TEXT NOT NULL,
 candidate_model TEXT NOT NULL, response_sha256 TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(experiment_id,request_fingerprint),
 FOREIGN KEY(dataset_id,case_id) REFERENCES cases(dataset_id,case_id));
CREATE TABLE judge_evaluations(experiment_id TEXT NOT NULL, request_fingerprint TEXT NOT NULL,
 candidate_fingerprint TEXT NOT NULL, configuration_id TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(experiment_id,request_fingerprint),
 FOREIGN KEY(experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
 FOREIGN KEY(experiment_id,candidate_fingerprint) REFERENCES candidate_outputs(experiment_id,request_fingerprint));
CREATE TABLE semantic_comparisons(experiment_id TEXT NOT NULL, request_fingerprint TEXT NOT NULL,
 candidate_fingerprint TEXT NOT NULL, configuration_id TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(experiment_id,request_fingerprint),
 FOREIGN KEY(experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
 FOREIGN KEY(experiment_id,candidate_fingerprint) REFERENCES candidate_outputs(experiment_id,request_fingerprint));
CREATE TABLE evaluations(experiment_id TEXT NOT NULL, kind TEXT NOT NULL,
 judge_fingerprint TEXT NOT NULL, similarity_fingerprint TEXT NOT NULL,
 candidate_ref TEXT, judge_ref TEXT, similarity_ref TEXT,
 case_id TEXT NOT NULL, candidate_model TEXT NOT NULL, judge_model TEXT NOT NULL,
 domain TEXT, reasoning TEXT, C REAL NOT NULL CHECK(C BETWEEN -1 AND 1),
 J REAL NOT NULL CHECK(J BETWEEN 0 AND 1), S REAL NOT NULL, absolute_disagreement REAL NOT NULL, signed_disagreement REAL NOT NULL,
 payload TEXT NOT NULL,
 PRIMARY KEY(experiment_id,judge_fingerprint,similarity_fingerprint),
 FOREIGN KEY(experiment_id,kind) REFERENCES experiments(id,kind) ON DELETE CASCADE,
 FOREIGN KEY(experiment_id,candidate_ref) REFERENCES candidate_outputs(experiment_id,request_fingerprint),
 FOREIGN KEY(experiment_id,judge_ref) REFERENCES judge_evaluations(experiment_id,request_fingerprint),
 FOREIGN KEY(experiment_id,similarity_ref) REFERENCES semantic_comparisons(experiment_id,request_fingerprint),
 CHECK(kind!='ACTUAL' OR (candidate_ref IS NOT NULL AND judge_ref IS NOT NULL AND similarity_ref IS NOT NULL)),
 CHECK(abs(S-(C+1)/2)<1e-12 AND abs(signed_disagreement-(J-S))<1e-12 AND abs(absolute_disagreement-abs(signed_disagreement))<1e-12));
CREATE INDEX evaluations_order ON evaluations(experiment_id,case_id,candidate_model,judge_model,judge_fingerprint);
CREATE INDEX evaluations_models ON evaluations(experiment_id,candidate_model,judge_model,case_id);
CREATE INDEX evaluations_domain ON evaluations(experiment_id,domain,reasoning,absolute_disagreement);
CREATE TABLE jobs(experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
 job_id TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('PENDING','READY','RUNNING','SUCCEEDED','RETRYABLE','EXHAUSTED','BLOCKED_DEPENDENCY','UNKNOWN_OUTCOME')),
 spec_fingerprint TEXT, payload TEXT NOT NULL, PRIMARY KEY(experiment_id,job_id));
CREATE INDEX jobs_state ON jobs(experiment_id,state);
CREATE TABLE attempts(experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
 attempt_number INTEGER NOT NULL, logical_key TEXT NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(experiment_id,attempt_number));
CREATE INDEX attempts_logical ON attempts(experiment_id,logical_key,status);
CREATE TABLE metrics(experiment_id TEXT PRIMARY KEY REFERENCES experiments(id) ON DELETE CASCADE, payload TEXT NOT NULL);
CREATE TABLE artifacts(experiment_id TEXT NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
 artifact_id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(experiment_id,artifact_id));
CREATE TABLE benchmarks(id TEXT PRIMARY KEY, payload TEXT NOT NULL, signature TEXT NOT NULL, source_digest TEXT NOT NULL);
