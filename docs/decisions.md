# Decision log

| Date | Decision | Why | Alternatives considered |
|---|---|---|---|
| 2026-12-11 | Use Databricks Free Edition as the main environment | Free; internet access tested OK for GitHub, raw GitHub, Hugging Face and PyPI | |
| 2026-12-11	| Dedicated catalog clinical_data_assistant with schemas bronze, silver, gold	| Keeps this project separate from earlier ones; names without hyphens avoid quoting in SQL; layers map to the medallion pattern	| Reusing the default workspace catalog |
| 2026-12-11 | Start with Eunomia GiBleed, OMOP CDM v5.5 | Small, current default of Eunomia; physio module will use the same CDM version | CDM 5.3 (needed for the 10k Synthea sets) |
| 2026-12-11 | Build a small ICD-10 to concept mapping table ourselves | GiBleed ships only a minimal vocabulary subset (concept_relationship is almost empty) | Downloading full vocabularies from ATHENA (licence terms to check) |
| 2026-12-11 | Silver: try_cast with conversion-failure counts; lowercase column names; Gold: two analysis tables | Keeps raw data untouched in Bronze; failures are counted, not hidden | Failing the job on first bad value |
| 2026-12-19 | Build the ICD-10 mapping ourselves, starting from the source-code inventory (Q9) | GiBleed has almost no ICD-10 codes and a nearly empty concept_relationship | Download full vocabularies from ATHENA (licence terms to check) |
| 2026-12-19 | Physio module: fixed seed (42), 500 patients, 8% injected anomalies, every anomaly written to anomaly_log.csv | Reproducible data and a known answer key to evaluate quality checks | Random data without a log |
