# AetherWorkflow

Independent, local-first scientific workflow workstation. Construct, validate, execute, inspect, compare and reproduce typed scientific DAGs on ordinary CPU hardware.

**Version 0.1.0 — mandatory A–F qualified.** All 30 acceptance gates verified; [668/668 native test executions passed](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48182200528) on Windows and Ubuntu, Python 3.11 and 3.12. See the [release record](RELEASE.md) and [requirement register](docs/REQUIREMENTS.md). G–L remain unstarted. No sibling repository is required.

![Actual native browser editor](docs/evidence/f4/test_real_editor0-editor.png)

## Install and start

Python 3.11 or 3.12. On Windows or Ubuntu, acquire dependencies once and use a local virtual environment.

```sh
python -m venv .venv
# Activate .venv (Windows: .venv\\Scripts\\activate; Ubuntu: source .venv/bin/activate)
python -m pip install .
aetherworkflow doctor
aetherworkflow diagnostic hello
aetherworkflow --help
```

For offline use, acquire wheels before disconnecting. The [qualification script](scripts/qualify.py) demonstrates clean-wheel installation with --no-index and an application-level runtime network guard. See [workbench instructions](docs/WORKBENCH.md) for running the local service, and [SDK](docs/SDK.md) for programmatic execution. On Windows, place multiprocessing SDK entry points under an if __name__ == "__main__" guard.

## Actual scientific workflows

The eighteen editable gallery fixtures cover exact integer arithmetic, unit transformations, typed CSV and nulls, matrices, integration, ODEs, seeded draws, FFT, statistics, charts, incremental reuse, partial failure and recovery. No arbitrary Python operation is accepted from a workflow or imported bundle.

![Actual W6 scientific output: exponential decay](docs/evidence/f4/scientific-chart.png)

![Actual computed scientific dependency graph](docs/evidence/f4/scientific-graph.svg)

![Native execution and result inspection](docs/evidence/f4/test_selected_run_and_reconnec0-success.png)

[Typed comparisons](docs/evidence/f4/test_browser_table_cache_linea0-comparison.png) · [Lineage inspection](docs/evidence/f4/test_browser_table_cache_linea0-lineage.png) · [Cancellation and timeout](docs/evidence/f4/test_real_cancellation_and_tim0-timeout.png) · [Narrow viewport](docs/evidence/f4/test_inert_malicious_text_and_0-mobile.png)

## Architecture

```mermaid
flowchart TD
    UI[Local browser / SDK / CLI] --> V[Typed validation]
    V --> P[Deterministic frozen plan]
    P --> C[Controller and bounded CPU workers]
    C --> S[SQLite ledger and revision store]
    C --> A[Immutable typed artifacts]
    S --> K[Semantic cache and recovery]
    A --> E[Evidence comparison / lineage / report]
    K --> E
    E --> B[Verified portable bundles]
```

[Architecture](docs/ARCHITECTURE.md) · [Contracts](docs/CONTRACTS.md) · [Numerical domains](docs/NUMERICAL_DOMAINS.md) · [Storage](docs/STORAGE.md)

## Measured scoped benchmarks

Source: [4b7ed4d](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/commit/4b7ed4d4233501d1bdf09bf17f881e3d9edad586), [CI run 48152960835](https://github.com/SaridakisStamatisChristos/AetherWorkFlow/actions/runs/48152960835). 118 tests passed with no skips. All W1–W8 parity checks passed. One warm-up and three timed repetitions; raw vectors and machine/environment metadata are in [benchmarks.json](docs/evidence/f4/benchmarks.json).

| Workload | Median wall time (s) |
|---|---:|
| W1, 1000 nodes / 5000 edges compile | 0.411 |
| W2, 12-node chain sequential / 4 workers | 0.157 / 8.691 |
| W3, four numerical branches sequential / parallel | 0.169 / 4.510 |
| W4, 100,000 rows / 8 columns | 3.971 |
| W5, cold / warm / edited / no-cache | 4.509 / 0.128 / 3.668 / 4.494 |
| W6, 64×64 solve + 4096 FFT + 200-point ODE + chart | 4.441 |
| W7, recovery / resume | 0.0044 / 3.665 |
| W8, export / verify / fresh replay | 0.0589 / 0.0192 / 6.491 |

Per-node process startup dominates these lightweight workloads; parallel execution is not faster than the sequential reference here. The scoped profile reduces W2/W3/W5/W7/W8 graph sizes, not algorithms or parity checks. The target profile is runnable but not measured in this report. RSS is parent lifetime peak and individual worker peak where available, not simultaneous aggregate RSS. Screenshots and chart are actual artifacts of the historical tested SHA, not mockups. [Asset manifest](docs/evidence/f4/ASSETS.json).

## Scope and license

Offline guards test Python sockets/DNS and browser page requests; they are not an OS sandbox or air-gap certification. No general scientific-correctness guarantee, arbitrary executable workflow, authenticated provenance or exactly-once computation is claimed.

[Master specification](docs/MASTER_HANDOFF.md) · [Requirements](docs/REQUIREMENTS.md) · [Checkpoint](CHECKPOINT.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Resolved license inventory](docs/evidence/f4/license-inventory.json).
