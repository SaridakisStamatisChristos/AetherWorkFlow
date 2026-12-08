# AetherWorkflow qualification checkpoint

## Exact source

Branch feature/workflow-core; executable SHA `6183ba26abf2fe345820fd1260bd5d5f40a3af4c`; [current native run 48159466365](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48159466365). Master Git blob `a609c6b134bdda18029d4045c1e85af3033ac0e2` preserved. No merge, tag, release, or G–L work.

## Observed native matrix

| Cell | Tests passed | Conclusion | Wheel SHA-256 | CI artifact ID |
|---|---|---|---|---|
| native (ubuntu-latest, 3.11) | 149/149 | success | 79e69d34ebc79510d02f7677a105a8d403ae99adfb82e761ae0ad73004e7dd63 | 16214884000 |
| native (windows-latest, 3.12) | 149/149 | success | 10bb74733f9d7da7b773c7c23debc5e7ce0e96821871e67443b68971cea2d2fd | 16214849223 |
| native (windows-latest, 3.11) | 149/149 | success | 10bb74733f9d7da7b773c7c23debc5e7ce0e96821871e67443b68971cea2d2fd | 16216785824 |
| native (ubuntu-latest, 3.12) | 149/149 | success | 1a63b64cc25478cfe6ea5336ee6d38c3649fe3129b4fa3f2f7e8d7d8bacd30a4 | 16214744084 |

Observed passing test executions: 596. All four cells passed with no errors, failures or skips. Artifact ZIP digests and expiry are runner-reported in the [artifact index](f5/fourth-attempt/ARTIFACTS.json); wheel hashes and command vectors are extracted from job manifests. Archive binaries were not independently downloaded/rehashed. Python socket/DNS and browser page guards are not OS air-gap or sandbox claims.

## History

- F1 104/104; F2 111/111; F3 116/116; F4 118/118. Actual W1–W8 parity with scoped benchmark graph-size reductions, earlier exact benchmark source 4b7ed4d. Warm-cache 0.128 s vs cold 4.509 s; small parallel workloads slower than sequential. See [F4 evidence](f4/).
- First native matrix [48155388425](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48155388425): 127/127 on each Ubuntu cell; 114/127 on each Windows cell. Broken pipe polling and writable flush defects repaired.
- Second matrix [48156552525](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48156552525): all four 129/129, zero failures or skips. Source `6353d0cca44cca17ecc5ebc3b1fe1c16200f4628`.
- Third matrix [48158516385](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48158516385): each 147/148. Boolean schema version normalized before validation; all other closure tests passed, including viewport persistence, source upload, and explicit browser replay. Repair adds field pre-validator and a floating version regression; no tests removed.
- Fourth matrix: exact current source; observed cell results above. All previous failures retained in f5/.

## Mandatory acceptance status

**19/30 VERIFIED; 11 IMPLEMENTED_UNVERIFIED**. Aggregate passing tests do not alone qualify all hard clauses.

| Gate | State | Audit |
|---|---|---|
| A1 | VERIFIED | Clean wheel installs, installed import, CLI doctor, resolved dependencies and socket/DNS/page guard observed across the prior four-cell green matrix; current matrix evidence recorded below. |
| A2 | VERIFIED | Strict integer version pre-validator fixes Literal normalization of bool/float; new tests include wrong versions, IDs, extra fields, golden digest and 100 seeded random roundtrips, viewport and collapsed-group metadata. Latest Ubuntu cells passed both version regressions. |
| A3 | VERIFIED | New truncated NPY, mismatched semantic metadata and malformed PNG fixtures supplement A3 codecs, preallocation guard and tamper/dedup evidence. ArtifactRef formats restrict images to PNG bytes, not external references. |
| A4 | IMPLEMENTED_UNVERIFIED | Remaining: actual revision-save process kill at transaction boundaries and native case-collision fixture. Existing run/blob crash and stale-save, backup, orphan, reserved path tests pass. |
| A5 | IMPLEMENTED_UNVERIFIED | Remaining: explicit CLI permission-denied and unsupported-version exit fixtures; actual source upload plus same-plan browser/CLI/SDK parity passed. |
| B1 | VERIFIED | New unsupported version and executable-string inertness tests supplement deterministic registry enumeration, extra-field, invalid-output and seed tests. |
| B2 | IMPLEMENTED_UNVERIFIED | Remaining: explicit integer-narrowing and absolute-vs-delta connection fixtures and full valid/invalid SDK/CLI/browser diagnostic equivalence. Optional/null and lossy casts now directly covered. |
| B3 | VERIFIED | Independent exhaustive 4096 directed graph oracle (543 DAGs), random differential, multi-port and selected closure evidence retained. |
| B4 | VERIFIED | New forged environment/operation/schema-version plan tests refuse before worker launch; original immutable revision, budget, identity and inert compile tests retained. |
| B5 | VERIFIED | Version conflict rejection now explicitly tested; exhaustive and differential graph oracles, deliberate counterexamples and W1 actual measurement retained. |
| C1 | VERIFIED | Sequential reference, partial failure, atomic multi-output rejection and event projection evidence retained. |
| C2 | VERIFIED | Native spawn, broken-pipe repair, parallel barriers, actual child exit and same-environment seeded differential verified on second four-cell green matrix and closure suite except unrelated version defect. |
| C3 | VERIFIED | Cancellation order, real timeout, transient retry, stale completion and fail-fast evidence retained. |
| C4 | VERIFIED | Added direct key mutation for dtype, units, bytes, operation fingerprint, numerical threads and environment; existing seed, warm, layout, edited-source, identical semantic source reuse and corrupt cache tests retained. |
| C5 | IMPLEMENTED_UNVERIFIED | Remaining: direct resume against corrupted previously committed output and mismatched plan/environment; full adversarial event projection equivalence. Four actual controller-kill boundaries and clean-vs-resume EX18 pass. |
| D1 | VERIFIED | New lossy/out-of-range integer cast fixtures supplement typed CSV, nulls, units, explicit transformations and registry coverage. |
| D2 | VERIFIED | Hand/numerical reference tests, invalid scientific inputs and W6 analytic parity retained. |
| D3 | VERIFIED | Seeded worker parity, FFT/DFT, statistics, histogram, chart-source reference and registry fixtures exercised. |
| D4 | IMPLEMENTED_UNVERIFIED | Remaining: explicit incomplete-run comparison fixture; direct dtype/shape incomparability now tested alongside masks, units, origin lineage and report. |
| D5 | IMPLEMENTED_UNVERIFIED | Remaining: cancelled bundle preservation and independent report-regeneration assertion. New missing entry, case-collision and source-file-deleted fresh replay tests passed. |
| E1 | IMPLEMENTED_UNVERIFIED | Remaining: explicit malicious label and identical SDK/browser validation diagnostic fixture. Actual drag/zoom persistence and unchanged semantic identity passed. |
| E2 | VERIFIED | Real selected execution, cancellation, timeout, failure/blocked/independent outputs, reconnect and frozen revision tests retained. |
| E3 | IMPLEMENTED_UNVERIFIED | Remaining: direct browser unit-incomparability and shared-source visual trace fixtures. Actual table, exact chart, comparison, cache, source lineage and ZIP tests pass. |
| E4 | IMPLEMENTED_UNVERIFIED | Remaining: explicit keyboard navigation, corrupted artifact error and verified prior export recovery path in browser. Draft restart, stale tab and revision restore tested. |
| E5 | VERIFIED | New actual file-picker source ingestion, no-cache bundle replay confirmation, SDK/CLI/UI equal plan IDs and output comparisons passed in the closure suite; registry and 18 gallery fixtures retained. |
| F1 | VERIFIED | All 18 corrected master reference workflows, independent random graph oracle, exact graph counts, EX17 incremental reuse, EX18 real crash/replay and registry coverage executed; latest Ubuntu 149 tests green. |
| F2 | IMPLEMENTED_UNVERIFIED | Remaining: direct hostile label rendering fixture (distinct from inert text output) and its browser coverage. Actual fault, bounded input, archive, unauthorized mutation and network-guard tests exercised; not an OS sandbox. |
| F3 | VERIFIED | Final installed-wheel four native cells genuinely green with manifests, resolved dependencies, wheel/SDIST hashes, command vectors, screenshots and zero skipped tests. |
| F4 | VERIFIED | All W1–W8 actual parity, raw timing vectors, warmup/repetitions, scope concessions, genuine screenshots/chart, license inventory and asset hashes preserved at earlier source 4b7ed4d. |
| F5 | IMPLEMENTED_UNVERIFIED | Native matrix passes 149/149 in all four cells; release gate remains unclosed because other individual acceptance clauses still lack direct evidence. |

See [complete acceptance audit](ACCEPTANCE_AUDIT.md) and [register](../REQUIREMENTS.md). Finish targeted residual fixtures, reconcile results, and only then close F5. G–L remain OPEN (not started). No release-ready claim.
