# Mandatory acceptance audit — reconciled checkpoint

Master specification preserved byte-for-byte. Latest executable source `6183ba26abf2fe345820fd1260bd5d5f40a3af4c`. Four native cells genuinely passed. The strict individual register recognizes 19/30 VERIFIED, not a release claim. Historical passing and failed matrices are retained. The final matrix is [run 48159466365](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48159466365).

## A1 — Installable package and capability discovery

**State:** VERIFIED. **Master acceptance:** Build/install wheel into clean virtual environment, import from installed package rather than checkout, exercise CLI doctor and SDK diagnostic. Missing optional capability produces accurate diagnostics. Verify no runtime acquisition, CDN, mandatory sibling dependency or startup subprocess outside declared behavior. Record resolved package versions and wheel hash. A1 local/scoped evidence is provisional until F5 native matrix confirms both platforms.

**Evidence:** [CI run 48123264773](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48123264773); test_a1.py; test_a5.py; test_release_contracts.py::test_optional_capability_and_cli_integrity_exit; qualification manifest. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Clean wheel installs, installed import, CLI doctor, resolved dependencies and socket/DNS/page guard observed across the prior four-cell green matrix; current matrix evidence recorded below.

## A2 — Strict workflow and port contracts

**State:** VERIFIED. **Master acceptance:** Table-driven tests reject wrong versions, NaN, duplicate keys, shape overflow, unknown operation parameter fields, invalid IDs and inconsistent metadata. Round-trip large integer, Unicode label, explicit null, finite float and ordered coordinate examples without type loss. Permuted JSON object order produces same digest; semantic edits change it; layout-only changes do not. Use exact digest reference fixtures and property tests for serialization stability. Document canonical -0 policy and limits.

**Evidence:** [CI run 48123471095](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48123471095); test_a2.py; test_b1.py::test_unknown_and_extra; test_b4.py::test_frozen_plan_identity. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Strict integer version pre-validator fixes Literal normalization of bool/float; new tests include wrong versions, IDs, extra fields, golden digest and 100 seeded random roundtrips, viewport and collapsed-group metadata. Latest Ubuntu cells passed both version regressions.

## A3 — Typed artifact codecs and integrity

**State:** VERIFIED. **Master acceptance:** Roundtrip exact int64 beyond 2^53, typed strings/nulls, scalar quantities, rank-2 labeled arrays and table schema. Identical bytes with different units generate distinct semantic references. Reject corrupted/truncated headers, huge shape declarations, mismatched byte size, object arrays, external image references, malformed binary and missing metadata. Alter one raw byte and require failure before scientific execution. Reimport of identical bytes deduplicates content without erasing origin records.

**Evidence:** [CI run 48123689541](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48123689541); test_a3.py; test_a4.py::test_dedup_tamper_backup; test_release_contracts.py::test_npy_header_refused_before_numpy_load; test_b4.py::test_artifact_source; test_d1_tables.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** New truncated NPY, mismatched semantic metadata and malformed PNG fixtures supplement A3 codecs, preallocation guard and tamper/dedup evidence. ArtifactRef formats restrict images to PNG bytes, not external references.

## A4 — Durable revision and artifact store

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Concurrent editor save with stale base returns conflict and preserves both original and draft. Fault injection before/after blob publication and DB commit leaves either old or complete new revision, never dangling published reference. Corrupted blob refuses read. Reopening after process exit preserves verified history. Test real Windows path semantics at F5, reserved filenames and case collisions. Verify consistent SQLite backup opens and references resolve; orphan report excludes referenced blobs.

**Evidence:** [CI run 48123973563](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48123973563); test_a4.py; test_c5_recovery.py; test_e3_e4_parity.py::test_conflicting_tabs_preserve_draft; test_release_contracts.py::test_backup_references_and_missing_mask; test_f2_adversarial.py::test_portable_names_and_preallocation_ingestion. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: actual revision-save process kill at transaction boundaries and native case-collision fixture. Existing run/blob crash and stale-save, backup, orphan, reserved path tests pass.

## A5 — Shared SDK, CLI and application service

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** SDK and CLI load/save same graph and produce equivalent typed document and artifact references; invalid graphs return actionable code and field path. Installed diagnostic graph works with network disabled after acquisition. Tests cover malformed project, unsupported version, unavailable dependency, permissions and safe exit codes. Write public API notes and API-level contract tests.

**Evidence:** [CI run 48124307660](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48124307660); test_a5.py; test_release_contracts.py::test_optional_capability_and_cli_integrity_exit; guarded installed wheel; docs/SDK.md. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: explicit CLI permission-denied and unsupported-version exit fixtures; actual source upload plus same-plan browser/CLI/SDK parity passed.

## B1 — Operation registry and parameter schemas

**State:** VERIFIED. **Master acceptance:** Enumerate registered operations deterministically and validate representative default parameters. Refuse version drift and extra fields. Verify registry cannot be changed by graph content and no callable resolved from string except registered IDs. Register deliberately invalid test operation output and ensure validation fails. Seed-required operation without effective seed refused; non-seeded operation cannot claim stochastic cache semantics.

**Evidence:** [CI run 48124812831](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48124812831); test_b1.py; test_registry_coverage.py; fixed registry and Node.version Literal["1"]. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** New unsupported version and executable-string inertness tests supplement deterministic registry enumeration, extra-field, invalid-output and seed tests.

## B2 — Typed graph construction and connection validation

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Reject self-connection, duplicate IDs, multiple producers, output-to-output, missing port, integer narrowing, length versus time, absolute versus delta temperature, differently labeled axes, optional/null mismatch and implicit broadcasting. Two valid separate ports from same predecessor remain distinct bindings without double-counting readiness. Test graph edit invalidation and diagnostic paths. Compare valid and invalid connections through SDK/CLI/browser service.

**Evidence:** [CI run 48125216426](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48125216426); test_b2.py; test_d1_tables.py; test_e1_browser.py::test_real_editor; test_a5.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: explicit integer-narrowing and absolute-vs-delta connection fixtures and full valid/invalid SDK/CLI/browser diagnostic equivalence. Optional/null and lossy casts now directly covered.

## B3 — DAG compilation, cycles and target closure

**State:** VERIFIED. **Master acceptance:** Verify graph chain, diamond, disconnected component, multiedge ports, isolated source, empty target and multiple targets. On random small DAGs compare order validity, ancestors and reachable set to independent DFS/exhaustive reference. Shuffle declaration order; equivalent semantic graph yields same plan order (declared list semantics explicitly normalized where unordered). Cycle witness edges must exist and close. Unrelated failing node not executed for selected closure; structural cycle still rejected globally.

**Evidence:** [CI run 48125558986](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48125558986); test_b3.py; test_b5.py; test_e2_browser.py::test_selected_run_and_reconnect; test_e5_gallery.py; test_f1_integration.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Independent exhaustive 4096 directed graph oracle (543 DAGs), random differential, multi-port and selected closure evidence retained.

## B4 — Frozen plans, budgets and critical-path estimates

**State:** VERIFIED. **Master acceptance:** Changing semantic input, seed, operation version, environment or policy changes plan identity. Layout move does not. Hand diamond path fixture in §7 gives correct estimate and target closure. Negative/nonfinite estimate, unavailable source artifact or insufficient attempt cap rejected. Confirm compile invokes no operation; monkeypatch worker launch and verify untouched. Frozen plan runs original inputs after draft edited; no cross-revision overwrite.

**Evidence:** [CI run 48125917689](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48125917689); test_b4.py; test_release_contracts.py::test_plan_inert_and_environment_mismatch; test_e2_browser.py::test_real_cancellation_and_timeout. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** New forged environment/operation/schema-version plan tests refuse before worker launch; original immutable revision, budget, identity and inert compile tests retained.

## B5 — Graph planner and independent oracle gate

**State:** VERIFIED. **Master acceptance:** Exhaustively enumerate small directed graphs (up to four nodes, no self-edge) for cycle acceptance and compare independent DFS; random typed DAGs with multiport dependencies verify each edge order and closure. Detect disconnected cycles, duplicate drivers and version conflicts. Mutation tests or deliberate counterexamples demonstrate oracle catches at least reversed edge and missing ancestor. Compile 1,000-node/5,000-edge bounded graph without recursion overflow; report actual timing, not a universal bound. All prior A/B tests green.

**Evidence:** [CI run 48126268800](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48126268800); test_b5.py exhaustive 4096 directed graphs, 543 DAGs, mutation counterexamples, 1000/5000 compile; W1 actual timings; test_b2.py; test_b3.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Version conflict rejection now explicitly tested; exhaustive and differential graph oracles, deliberate counterexamples and W1 actual measurement retained.

## C1 — Sequential reference executor and run ledger

**State:** VERIFIED. **Master acceptance:** Execute a diamond and verify shared source executes once per plan, each node receives correct artifact and all selected outputs match hand results. Inject operation failure and verify dependent blocked, independent branch still succeeds and run partial_failed. Multi-output operation returning one invalid output publishes neither success nor cache. State/event projection survives reopen. Sequential failure, invalid scientific parameters and missing artifact diagnostics are distinct.

**Evidence:** [CI run 48126893873](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48126893873); test_c1.py; test_b4.py::test_artifact_source; test_b1.py::test_unknown_and_extra. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Sequential reference, partial failure, atomic multi-output rejection and event projection evidence retained.

## C2 — Bounded parallel CPU worker supervision

**State:** VERIFIED. **Master acceptance:** Independent instrumented barrier tasks overlap with two workers and never exceed configured bound; dependent task does not start before predecessor commit. Compare actual numeric outputs, statuses and input references to sequential oracle for random pure DAGs, worker counts 1/2/4. Seeded graph produces same logical draws and output digests under same environment independent of scheduling. Child exits unexpectedly and reports failed/interrupted; no deadlock or silent success. Windows spawn regression and cleanup verified at F5.

**Evidence:** [CI run 48127430426](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48127430426); test_c2.py; test_f1_integration.py::test_random_graph_differential; test_e5_gallery.py EX13. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Native spawn, broken-pipe repair, parallel barriers, actual child exit and same-environment seeded differential verified on second four-cell green matrix and closure suite except unrelated version defect.

## C3 — Cancellation, timeouts, retries and failure propagation

**State:** VERIFIED. **Master acceptance:** Deterministic barriers exercise result-before-cancel and cancel-before-result; only former retains successful committed artifact, aggregate run reflects cancellation. Pending dependent never dispatched. Timeout tested with actual supervised process. Retry transient fixture succeeds after one failure with unchanged seed and two attempt records; scientific invalid input not retried. Duplicate/stale attempt completion rejected. Fail-fast preserves completed independent results, remaining terminal states accurately explain policy. No zombie managed worker handles after normal tests.

**Evidence:** [CI run 48128070637](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48128070637); test_c3.py deterministic barriers, actual timeout, retries, stale commit, fail-fast; test_e2_browser.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Cancellation order, real timeout, transient retry, stale completion and fail-fast evidence retained.

## C4 — Content cache and incremental recomputation

**State:** VERIFIED. **Master acceptance:** Cold run executes all nodes; unchanged rerun hits eligible cache without attempts. Layout change hits all; change leaf input invalidates appropriate descendants while independent branch reused. Upstream parameter change yielding identical output permits downstream reuse if semantic key unchanged. Change unit metadata, dtype, code/version, seed or numeric settings and verify appropriate miss. Tamper cached bytes, refuse/quarantine and explicitly recompute per policy. No-cache bypass produces new attempts and matches numerical oracle; failed output never becomes eligible.

**Evidence:** [CI run 48128625574](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48128625574); test_c4.py; test_f1_integration.py::test_ex17_cache_lineage_replay; W5 raw timings. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Added direct key mutation for dtype, units, bytes, operation fingerprint, numerical threads and environment; existing seed, warm, layout, edited-source, identical semantic source reuse and corrupt cache tests retained.

## C5 — Crash recovery, resume and execution assurance gate

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Kill controller at each fault point and reopen; only committed complete outputs reused, uncommitted outputs orphaned or safely discarded, no duplicated terminal event. Resumed plan produces same semantic outputs as clean run, recorded attempts differ. Mismatched plan or changed environment refuses exact resume and offers new run. Corrupted committed data reported rather than silently trusted. Concurrent controller attempt refused. Compare event projection and database state after replay; assert no node success with unresolved required dependency. Document lack of exactly-once computation or arbitrary effect rollback.

**Evidence:** [CI run 48129404019](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48129404019); test_c5_recovery.py; test_f1_integration.py::test_ex18_real_resume; test_a4.py; test_f2_adversarial.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: direct resume against corrupted previously committed output and mismatched plan/environment; full adversarial event projection equivalence. Four actual controller-kill boundaries and clean-vs-resume EX18 pass.

## D1 — Typed sources and explicit transformations

**State:** VERIFIED. **Master acceptance:** CSV synthetic fixture retains int64, null and order; row selection exact and typed roundtrip. Unsafe formula-like strings remain literal; output export warning or safe mode documented. Unit conversion 100 cm→1 m, 0 °C→273.15 K, 10 delta °C→10 K difference; reject absolute/delta confusion and incompatible units. Shape product or oversized source refused. Cast of out-of-range int and lossy narrowing rejected unless explicitly named supported policy with diagnostics. Each registered operation has executable fixture and input/output contract.

**Evidence:** [CI run 48129744682](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48129744682); test_d1_tables.py; test_b2.py::test_explicit_transform; test_artifact_export.py; test_registry_coverage.py; W4. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** New lossy/out-of-range integer cast fixtures supplement typed CSV, nulls, units, explicit transformations and registry coverage.

## D2 — Bounded mathematical and scientific compute nodes

**State:** VERIFIED. **Master acceptance:** Hand vectors/matrices, integral of linear function, linear decay analytic solution and zero-rate limit. Verify residual against independently computed matrix product and reject singular/ill-conditioned fixtures. Reject overflow, mismatched shapes/axes, invalid time grid and unit-inconsistent arithmetic. Numeric comparison policy distinguishes exact integer from tolerated float. ODE failures do not emit fake successful trajectories. Document algorithm, numerical limits and admitted physical conventions per node.

**Evidence:** [CI run 48130168842](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48130168842); test_d2_science.py; test_b2.py; test_e5_gallery.py; W6; docs/NUMERICAL_DOMAINS.md. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Hand/numerical reference tests, invalid scientific inputs and W6 analytic parity retained.

## D3 — Statistical, seeded and signal-analysis nodes

**State:** VERIFIED. **Master acceptance:** Hand mean/sample variance, line y=2x+1, known exact-bin sinusoid amplitude/frequency, DC and Nyquist tests, uniform seed reproducibility and domain refusal. Constant x rank deficiency explicit; irregular time axis rejected. Compare FFT against direct small DFT independent reference; assert Parseval under declared normalization. Histogram edges and counts verified. Cross-worker seeded output parity and cache key seed separation. Chart source matches underlying numeric artifact, not invented image.

**Evidence:** [CI run 48130622613](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48130622613); test_d3_analysis.py; test_c2.py; test_c4.py; test_e5_gallery.py; test_registry_coverage.py; W6. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Seeded worker parity, FFT/DFT, statistics, histogram, chart-source reference and registry fixtures exercised.

## D4 — Output comparison, lineage and scientific reports

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Compare equal outputs from different workers/revisions, changed numeric result, changed unit, dtype, shape, missing mask, incomplete failure and environment mismatch; report distinct mismatch/incomparable statuses. Exact integer beyond JS safe range survives comparison. Diamond provenance traverses shared ancestor once in graph but retains both edges. Cached result has correct origin and current dependency lineage. HTML report no network or executable imported content; figures use exact published data and source hashes.

**Evidence:** [CI run 48131064052](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48131064052); test_d4_evidence.py; test_chart_comparison.py; test_release_contracts.py; test_f1_integration.py; F4 report. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: explicit incomplete-run comparison fixture; direct dtype/shape incomparability now tested alongside masks, units, origin lineage and report.

## D5 — Portable evidence bundles and explicit replay

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Transfer bundle to fresh project, verify exact hashes, inspect without executing, replay explicit graph and compare to original numeric results and statuses. Alter manifest or blob, remove entry, inject traversal, reserved name, symlink, case collision and compressed oversize; fail before publishing. Failed and cancelled run bundles preserve incomplete evidence and are not claimed reproducible successful outputs. Verify report regeneration and external file independence. No auto-install, URL download or code import from bundle.

**Evidence:** [CI run 48131592508](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48131592508); test_d5_bundles.py; test_f2_adversarial.py; test_f1_integration.py; test_release_contracts.py::test_failed_bundle_inert; W8. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: cancelled bundle preservation and independent report-regeneration assertion. New missing entry, case-collision and source-file-deleted fresh replay tests passed.

## E1 — Local service and usable graph editor

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Native Chromium test creates graph from empty document through UI, wires sources/operations, corrects invalid edge, edits parameter, saves/reloads and verifies node IDs/layout. Keyboard/table alternative supports same graph. Malicious label rendered inert; cross-origin and invalid token rejected. No CDN requests, no automatic execution. Reload draft/revision preserves content. UI validation diagnostics match SDK.

**Evidence:** [CI run 48132571813](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48132571813); test_e1_browser.py; test_e3_e4_parity.py; real editor screenshot. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: explicit malicious label and identical SDK/browser validation diagnostic fixture. Actual drag/zoom persistence and unchanged semantic identity passed.

## E2 — Plan inspection and real execution controls

**State:** VERIFIED. **Master acceptance:** Browser selects one target from branched graph, runs real calculation, verifies unrelated branch excluded and output matches SDK. Exercise actual cancellable task and timeout with terminal state and preserved prior outputs. Trigger failure and inspect blocked descendant plus independent output. Disconnect page then reload and reconcile run events; no duplicate run. Change draft while running and confirm result tied to frozen revision. Screen capture actual successful and failure views.

**Evidence:** [CI run 48133513559](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48133513559); test_e2_browser.py; test_browser_scientific.py::test_scientific_chart_and_failure; actual success/timeout/failure screenshot evidence. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Real selected execution, cancellation, timeout, failure/blocked/independent outputs, reconnect and frozen revision tests retained.

## E3 — Artifact, comparison and lineage panels

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Browser verifies table exact large integer and null display, chart values against numeric fixture, graph lineage of shared source, compare cached versus fresh, change upstream node and view cache miss/hit evidence. Unit mismatch shown incomparable, failed output no fabricated zero. Download bundle and verify through CLI. Native test asserts actual numeric content and not just screenshots; capture screenshot of data and lineage panels.

**Evidence:** [CI run 48152222791](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48152222791); test_e3.py; test_e3_e4_parity.py; test_browser_scientific.py; test_chart_comparison.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: direct browser unit-incomparability and shared-source visual trace fixtures. Actual table, exact chart, comparison, cache, source lineage and ZIP tests pass.

## E4 — Revision management, project recovery and accessibility

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Two browser tabs editing same base: first saves, second receives conflict without lost draft. Recover draft after service crash, restore earlier revision as new revision, completed results still accessible. Import inert bundle with explicit review; no run until authorized. Keyboard navigation and accessible names verified; narrow viewport usable via list alternative. Corrupted artifact/run state displays actionable error; user can export verified prior evidence. No implicit deletion of original revision.

**Evidence:** [CI run 48152222791](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48152222791); test_e4_drafts.py; test_e3_e4_parity.py; actual narrow-view screenshot. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: explicit keyboard navigation, corrupted artifact error and verified prior export recovery path in browser. Draft restart, stale tab and revision restore tested.

## E5 — Guided workflow gallery and workstation parity gate

**State:** VERIFIED. **Master acceptance:** Gallery validator loads every example, compiles expected valid cases, executes real nodes and matches explicit references or expected failures. Registry coverage machine-checkable. Representative examples run through native browser including source import, graph edit, run, cache/recompute, comparison, save/reload and bundle replay; UI/CLI/SDK outputs match same plan. No static mock graph substituted for real run. Every gallery example can be edited and saved as a new revision.

**Evidence:** [CI run 48149170818](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48149170818); test_e5_gallery.py; test_registry_coverage.py; test_e3_e4_parity.py; test_browser_scientific.py; test_f1_integration.py. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** New actual file-picker source ingestion, no-cache bundle replay confirmation, SDK/CLI/UI equal plan IDs and output comparisons passed in the closure suite; registry and 18 gallery fixtures retained.

## F1 — Mathematical, graph and scientific integration gate

**State:** VERIFIED. **Master acceptance:** All §7 reference fixtures observed, including exact graph/cycle counts, arithmetic, linear solve/integral/ODE, FFT, stats, unit conversion, seeded identity and typed nulls. Different worker counts preserve same-environment semantic outputs, all no-cache replays verify. Distinguish unsupported feature, expected scientific failure and test failure. Each mandatory operation has tested contract and example. Publish test report with actual counts, seeds and command vectors.

**Evidence:** [CI run 48150386310](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48150386310); 104 passed; test_f1_integration.py; test_e5_gallery.py; test_b5.py; test_registry_coverage.py (final candidate). See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** All 18 corrected master reference workflows, independent random graph oracle, exact graph counts, EX17 incremental reuse, EX18 real crash/replay and registry coverage executed; latest Ubuntu 149 tests green.

## F2 — Adversarial state, security and resource qualification

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Fault-injection matrix produces allowed terminal histories and no partial successes. Verify reference counts and immutable digests post-recovery. Enforced size limits tested before allocation and during ingestion; failed imports leave no published reference. Browser inert malicious labels/outputs and unauthorized mutations blocked. No external traffic in guarded tests. No arbitrary executable workflow operation, unsafe deserializer or path traversal. Remaining unsupported threat classes explicitly disclosed.

**Evidence:** [CI run 48151354131](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48151354131); 111 passed; test_f2_adversarial.py; test_c3.py; test_c5_recovery.py; test_e3_e4_parity.py; test_release_contracts.py; docs/THREAT_MODEL.md. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Remaining: direct hostile label rendering fixture (distinct from inert text output) and its browser coverage. Actual fault, bounded input, archive, unauthorized mutation and network-guard tests exercised; not an OS sandbox.

## F3 — Native packaging and offline qualification machinery

**State:** VERIFIED. **Master acceptance:** Scripts themselves exercised in scoped environment, no reliance on source-tree imports or missing package data. Machine-readable manifests include platform, interpreter, dependency versions, wheel hash, command vectors, test XML and screenshots. Native full acceptance remains pending until F5 observed green. If browser cannot install/run on target, that cell is blocked, not silently skipped. Optional capability skip allowed only if documented and outside mandatory envelope.

**Evidence:** [CI run 48152222791](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48152222791); 116 tests, no skips; clean wheel/--no-index, installed package, browser page and Python socket guard; manifest and screenshot hashes. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Final installed-wheel four native cells genuinely green with manifests, resolved dependencies, wheel/SDIST hashes, command vectors, screenshots and zero skipped tests.

## F4 — Benchmarks, graphical documentation and rights

**State:** VERIFIED. **Master acceptance:** Raw timing vectors, median/spread and parity evidence for each workload. Explain when parallel overhead loses; no speedup claim without equivalent baseline. Memory measurements include parent/worker scope or explicitly exclude it. Verify every README image exists and is actual output, links resolve in repository, instructions execute. MIT original code or justified compatible license, upstream notices and asset hashes preserved. No unauthorized binary redistribution. Historical benchmarks labeled exact earlier source if final code changes.

**Evidence:** [CI run 48152960835](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48152960835); 118 tests, no skips; eight parity workloads with 3 repeats and warmup; docs/evidence/f4/benchmarks.json, QUALIFICATION.json, ASSETS.json, license inventory; actual graphical README. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** All W1–W8 actual parity, raw timing vectors, warmup/repetitions, scope concessions, genuine screenshots/chart, license inventory and asset hashes preserved at earlier source 4b7ed4d.

## F5 — Exact-SHA mandatory release gate

**State:** IMPLEMENTED_UNVERIFIED. **Master acceptance:** Four native platform cells genuinely pass mandatory tests; no fabricated or stale green evidence. All 30 VERIFIED only if each criterion supported; otherwise list remaining OPEN/BLOCKED/IMPLEMENTED_UNVERIFIED and next executable work. Tests include real graph editor, real parallel execution/recovery and no-cache replay from installed wheel. Re-read branch head, CI conclusion and artifact digests; record artifact expiration and any binary not independently inspected. Release readiness is bounded by documented contract, not universal scientific correctness or OS security. Deliver final status and links, retain history.

**Evidence:** [CI run 48155388425](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48155388425); Exact source c763e43bdfda156dbd6e3318b0e428e648dffbce; native Ubuntu/Windows Python 3.11/3.12 matrix in progress. See [latest native evidence](f5/fourth-attempt/ARTIFACTS.json), [closure suite](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_acceptance_closure.py) and [browser closure](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/blob/6183ba26abf2fe345820fd1260bd5d5f40a3af4c/tests/test_browser_closure.py).

**Audit:** Native matrix passes 149/149 in all four cells; release gate remains unclosed because other individual acceptance clauses listed here still lack direct evidence.

