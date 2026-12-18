# Offline benchmark

Run python -m backend.benchmark from the activated repository root with the seeded library. To isolate results choose a new DATABASE_URL such as sqlite:///benchmark.db. The Evaluation page runs the same scoring code against the current index and stores run history. Timings vary with storage, hardware, concurrent traffic and corpus changes.

The committed 60-case JSON fixture includes four variants for each of 12 signatures, four healthy controls, four unknown failures and four competing-signal cases. Variations include a distracting healthy log, repeated degradation, secondary errors and punctuation changes. The scorer passes only observations to the detector, ranker and retriever. Labels are used for scoring. These are synthetic regression examples derived from known simulator vocabulary. They do not measure generalization to unseen incident classes.

| Metric | Original | Normalized signatures | Anomaly-only retrieval |
|---|---:|---:|---:|
| Top 1 and top 3 across 48 labeled examples | 77.08% | 100% | 100% |
| Runbook recall at 4 | 77.08% | 77.08% | 100% |
| Precision, recall and F1 | 1 | 1 | 1 |
| False positive rate | 0 | 0 | 0 |
| Signal citations valid | 100% | 100% | 100% |
| Unsupported signal rate | 0 | 0 | 0 |
| Correct abstention | 12/12 | 12/12 | 12/12 |
| Mean milliseconds | 2.151 | 1.953 | 2.585 |
| P95 milliseconds | 2.875 | 2.205 | 3.921 |

Results in benchmarks/baseline.json, normalized.json and results.json. The last two columns are targeted fixes on the same data. Case 8 originally missed a hyphenated payment signature. When the first sample was unrelated, retrieval often missed the correct runbook. Normalization and querying anomalous messages fixed those regressions. The failed list covers alert and diagnosis mismatches only. Citations check trace and signature presence. They cannot establish causal validity. With one expected cause, ordering discrimination is limited.

Linux cloud host, Python 3.12, SQLite, offline rules, zero tokens and zero inference cost. Timings cover detector, matching and retrieval only. In the independent 12-scenario API test all 12 recoveries passed verification and reached pending proposals via three successful MCP calls each. A forced failed verification was tested separately. Tool and recovery rates are not part of the 60-case runner. No single-model or live multi-agent comparison was run. Future evaluation should use independent paraphrases, held-out causes, calibrated uncertainty and labeled real traces cleared for use.
