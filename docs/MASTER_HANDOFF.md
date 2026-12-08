# AetherWorkflow — Master Implementation Handoff v1.0

**Wave IV / 05 of 06 · Engineering & Research Infrastructure · 2026-12-07**  
**Target (proposed):** https://github.com/SaridakisStamatisChristos/AetherWorkflow  
**Predecessor:** AetherNotebook. **Successor:** AetherLab.  
**Authority:** Developer specification only. Inspect the actual repository, instructions, dependencies and branch history before mutation. No implementation or successful qualification is implied.  
**Initial release:** A–F, 30 mandatory packages. **Advanced:** G–L, 30 packages. All 60 initially OPEN.

## 1. Product decision

Build an independent local-first visual scientific workflow workstation. A workflow is a versioned typed dataflow graph connecting registered computational operations through explicit named input and output ports. Researchers compose, validate, run, inspect, compare and reproduce multidisciplinary research pipelines with real intermediate artifacts, deterministic plans, explicit scientific metadata and durable execution evidence. A single validated plan and engine serve the SDK, CLI and browser. The browser is not a second execution engine. The initial release is a finite static directed acyclic graph (DAG); no arbitrary code nodes, hidden control flow, mutable shared global state, distributed execution, arbitrary shell or automatically activated plugins.

AetherWorkflow owns data dependencies, graph composition, local execution coordination and cross-step lineage. AetherData owns general dataset transformation; AetherExperiment owns experimental design and inference; AetherNotebook owns explicitly approved arbitrary Python kernel execution; AetherGrid owns distributed resource execution; AetherLab will own the integrated research experience. Scientific workstations own their own equations and algorithms. AetherWorkflow provides a modest built-in node library to remain independently functional; it must not copy their complete engines or import another Aether repository as a requirement. Neutral versioned files and independently installed optional adapters are advanced scope. Do not modify another repository in this handoff. No new cloud service, account or telemetry.

### 1.1 User journey

1. Open a blank graph, editable example or inert imported project. Place registered source, transform, model, diagnostic and sink nodes. Edit validated parameters and wire named ports. Inspect type, unit, shape, coordinate basis, time axis and diagnostic metadata; errors identify exact node/port/edge. Save even an incomplete draft, but prevent invalid compilation or execution.
2. Select target outputs, freeze a graph revision and explicit input snapshot, inspect the execution closure, topological order, critical path estimate and resource budget. Approve an execution; opening or editing a graph never automatically runs it. Each node receives immutable inputs and parameters from that plan.
3. Run locally on CPU, inspect ready/running/terminal node states, actual outputs, warnings and elapsed times. Independent branches may proceed after another branch fails; required descendants are marked blocked, not successful. Cancel safely; stop dispatching and fence late results. Persist all completed evidence.
4. Change an upstream value, inspect invalidation and reuse only complete validated eligible artifacts whose semantic keys match. Run a second revision, compare corresponding outputs with explicit units and tolerances, inspect cache reuse versus actual executions, and see failure counts.
5. Export a neutral evidence bundle containing graph, exact inputs, plan, run manifest, artifacts, provenance and static report. Verify offline without execution; explicitly replay in fresh execution mode and compare the results. Import never installs dependencies, accesses URLs or executes code.

### 1.2 Mandatory release envelope

- Python 3.11/3.12 x86-64, native Windows and Ubuntu, CPU only, offline following dependency acquisition. Installable wheel, SDK, CLI, editable project JSON and bundled local browser UI; no mandatory Node runtime, Docker, GPU, external services or ecosystem imports. Source installation and clean wheel qualification are required; native desktop installers are advanced unless separately approved and verified.
- Static DAG with immutable run snapshots, typed ports, one producer per input (except explicit list-building nodes), ordered port declarations, stable ASCII identifiers, explicit source and sink nodes, no implicit narrowing, broadcast, conversion, unit inference or missing-value fill. Multiple output ports and fan-out share immutable artifact references. Graph layout is separate from semantic identity. No cycles even if they contain unreachable nodes; selection validates the whole graph structurally, then resolves the target dependency closure and its inputs.
- Core registered node operations are reviewed bounded Python implementations. No workflow-provided imports, eval, exec, pickle, shell, unsafe YAML tags, remote URL fetching, arbitrary SQL, dynamic code loading or untrusted executable payloads. Runtime may import explicitly installed normal package dependencies, never imports named by project content. Avoid claiming a security sandbox: application-controlled operations, local process supervision and resource limits are not OS-wide containment. External user-approved code adapters are advanced.
- Starting limits (configurable downward, changes recorded): 1,000 nodes, 5,000 edges, 32 ports per node, 2 MiB graph JSON, 32 MiB input file, 64 MiB per artifact, 1 GiB per project artifact quota, 100,000 table rows, 128 columns, 1,000,000 array elements, two workers default/max four, one numerical thread per worker by default, 120 s node wall-time, 5 s cancellation grace, 1,000 run attempts per run including retries; adjust attempt cap if node count requires it before dispatch. No unlimited setting in browser default. Limit UTF-8 bytes, nesting depth, JSON items, ZIP expansion and image pixels before allocation where feasible. Report resource refusal explicitly. Large graph/streaming capabilities advanced. Document process-level versus application-level memory limits.
- Every run has immutable semantic graph and plan digests, graph revision, exact artifact references, target set, registry/implementation versions, environment and settings, root seed if needed, state history, attempts, timestamps, warnings, measured resources where supported, cache decisions and final statuses. Do not call timestamps or worker order deterministic. Deterministic plan ordering and seeded per-node streams are independent of scheduling; floating-point results need declared comparators, not universal cross-platform bitwise equality.

## 2. Technology and rights

Recommended Python source layout; Pydantic for strict contracts, NetworkX for graph operations and an independent topological reference, NumPy/SciPy for bounded scientific primitives, PyArrow for typed table interchange, Pint for explicit units, Matplotlib for static scientific plots, SQLite through stdlib for transactional state, hashlib and pathlib for artifact identities and safe paths. Use a standard local HTTP stack or a small mature local server, with locally packaged Cytoscape.js graph canvas (or justified equivalent) and accessible HTML controls. Cytoscape.js is a view, not a workflow compiler; server validates all edits. No full distributed framework necessary for a local finite DAG. Prefer multiprocessing spawn on both platforms with a reviewed fixed entry point for bounded node execution, and a single controller writing state. Qualify actual direct versions and transitive resolved inventory/constraints on each target. Avoid unsupported assumptions about Python 3.11 SQLite APIs: use explicit transactions consistently in both versions.

MIT recommended for original source subject to rights. Keep upstream licenses, notices, provenance and exact versions for JS bundles and scientific dependencies. No binary dependency redistribution claim from merely installing PyPI wheels. Examples are synthetic or explicitly redistributable, with authorship/licenses; user data never redistributed automatically. Browser assets, fonts and plot scripts must be packaged locally; no CDN. No automatic dependency acquisition on startup, graph import or replay.

Authoritative architecture references (design inputs, not proof of implementation):
- NetworkX DAG algorithms: https://networkx.org/documentation/stable/reference/algorithms/dag.html
- Python 3.11 SQLite transaction interface: https://docs.python.org/3.11/library/sqlite3.html
- Pint offset-unit semantics: https://pint.readthedocs.io/en/stable/user/nonmult.html
- Cytoscape.js graph API and licensing: https://js.cytoscape.org/

## 3. Architecture and scientific contracts

```mermaid
flowchart LR
    UI[Local visual editor] --> API[Shared application service]
    CLI[CLI / SDK] --> API
    API --> R[Revision and input store]
    API --> V[Strict graph and port validator]
    R --> V
    N[Versioned operation registry] --> V
    V --> P[Target closure / immutable plan]
    P --> S[Bounded local scheduler]
    N --> W[Fixed worker entry point]
    S --> W
    W --> A[Staged validated artifacts]
    A --> T[Controller transaction / run ledger]
    T --> S
    T --> C[Eligible content cache]
    C --> S
    T --> E[Evidence / replay / reports]
    R --> E
```

Recommended modules: `contracts`, `canonical`, `units`, `artifacts`, `store`, `revisions`, `registry`, `graph`, `validation`, `compiler`, `planner`, `scheduler`, `worker`, `events`, `cache`, `recovery`, `nodes`, `compare`, `provenance`, `render`, `exports`, `bundles`, `gallery`, `cli`, `workbench`. Separate scientific operations from execution control, and semantic graph from UI layout. Worker returns a structured outcome and stages artifacts; controller validates output schema/hash/limits and commits references. No worker owns graph mutation or writes controller database directly. SDK/CLI/browser are clients of the same application service and graph validation functions.

### 3.1 Core objects and identity

Define strict versioned objects: `PortSpec(name, kind, dtype, shape, unit, quantity_kind, axes, null_policy, cardinality, optional)`, `OperationSpec(id, version, implementation_fingerprint, params_schema, inputs, outputs, purity, seed_policy, limits)`, `Node(id, operation_id, version, parameters)`, `Edge(from_node, from_port, to_node, to_port)`, `Workflow(schema_version, graph_id, nodes, edges, targets, metadata)`, `Layout(node_positions, viewport, collapsed_groups)`, `Revision(id, parent, semantic_digest, layout_digest)`, `ArtifactRef(digest, kind, schema, size, metadata)`, `Plan(id, revision, input_bindings, targets, topo_order, effective_settings, env_fingerprint, root_seed)`, `NodeRun(logical_id, state, attempts, input_digests, output_refs, cache_origin, warnings)`, `Attempt(id, epoch, lease, status, elapsed, diagnostic)`, `RunRecord`, `Comparison`, `EvidenceManifest`. Stable node IDs survive rename/move; duplication allocates new IDs. References always bind exact output port and artifact, never display labels. Unknown schema/operation versions refuse execution with actionable errors; imports may retain bounded opaque metadata inertly. Validate IDs, count limits, duplicate object keys, booleans versus integers, finite numbers, string size, path bounds and canonical serialization. Do not silently normalize Unicode data, numeric types or scientific metadata. Distinguish value equality and byte identity; explicitly document -0 and floating-point canonical encoding. Use strict JSON with duplicate-key rejection and finite values; arrays supporting missing/nonfinite data use explicit masks/classification or reject in initial release, not JSON NaN.

### 3.2 Port and artifact semantics

Supported core kinds: scalar, finite numeric array (rank 1/2), typed table, structured diagnostic JSON, validated static image and text. Artifact schema records dtype, shape, units/quantity kind, axis labels or coordinates, time basis if applicable, missingness and semantic conventions. Scalar boolean is not a numeric type. Arrays use bounded `.npy` with allow_pickle=False and header/shape/dtype preflight, or a documented equivalent; object dtype forbidden. Table via Arrow IPC or Parquet with explicit schema, null masks, row identity/order and metadata; CSV import/export requires declared types/decimal/date/null conventions and a loss report if necessary. Preserve 64-bit integers without JS number truncation; transport exact decimal/integer values as typed strings where necessary. Check shape products with bounded integer arithmetic before allocation. No implicit broadcasting, positional alignment across labeled axes, dropping rows, NaN conversion or unit conversion. Explicit conversion/reshape/alignment operation required. Compatibility has static checks where declarations suffice and runtime checks for concrete shapes/labels. Dimension equivalence alone is insufficient: absolute versus delta temperature, angle versus generic dimensionless, nominal/real monetary series, frequency, coordinate system and reference frame have separate meaning. Initial release restricts to declared supported conventions, rejects unsupported rather than guessing. Pint unit parsing only whitelisted registry expressions with bounded length; no custom executable definitions from project content. Compare like quantity kinds; support affine conversion only via explicit absolute-temperature node behavior. Do not infer uncertainty propagation or precision improvement from conversion.

Raw artifact SHA-256 hashes exact encoded bytes. Semantic reference includes metadata canonical digest, schema/version and serialization format, not raw hash alone; same bytes with different units are not interchangeable. Reject missing/corrupt content; no cache use before revalidation. Store original imported bytes separately from normalized typed artifacts. Content-addressed store stages and verifies data then atomically publishes within same filesystem; manifest references committed only afterward. Orphans are harmless and explicitly collected later. Keep original provenance even if two artifacts deduplicate. No claim cross-format semantic equivalence unless explicit comparator demonstrates it. Bundle verification checks size and hash before extraction/publication, safe relative names, no absolute/drive paths, parent traversal, symlinks, reserved Windows names, case-fold collisions, ZIP duplicates or excessive compressed expansion.

### 3.3 Graph, plan and deterministic scheduling

For DAG G=(V,E), dependency edges point producer to consumer. Build adjacency once; reject duplicate IDs/edges, unknown operations, missing endpoints, output-to-output connections, multiple drivers, self-loops and cycles. Distinguish node-level predecessors from port-level edges: multiple edges between same pair count once in indegree scheduling (or consistently count all edges and decrement all); retain every port binding. Required inputs supplied exactly once or declared parameter/default with precedence explicitly prohibited from double assignment. Validate all declared nodes and edge compatibility, then ensure target closure has all required inputs. Target closure contains targets and ancestors, not unrelated descendants. Stable Kahn ordering with lexicographic node IDs uses min-heap; O((V+E) log V) conservative bound, O(V+E) graph storage. Compare against NetworkX and brute reachability for small graphs. Cycle report returns a real directed witness; do not suggest arbitrary removal. A target output selection is typed by node+port; executing selected node materializes all declared outputs atomically, not a partial port result. Layout-only changes do not affect semantic digest, cache or run plan. Renaming display labels not semantic unless used by an operation; separate user annotations from execution-affecting inputs.

Freeze exact revision, operation versions, code/environment fingerprints, target outputs, artifact input references, limits, failure policy, seed policy and deterministic canonical order. Verify resource feasibility and operation capability before dispatch. Compiler never executes nodes. Run plan is a manifest, not an instruction string; workers accept registry ID and validated parameters only. Use bounded ready heap plus per-run state. Dispatch only nodes whose required predecessors are committed successful/cached and artifacts verified. Independent ready nodes may execute concurrently up to configured limits; no unbounded future submission. The ready order is stable among ready nodes but wall-clock completion order may vary. Record order and timings honestly. For estimated durations d(v)>=0, critical path L(v)=d(v)+max_{u predecessor} L(u), zero for no predecessor contribution; longest path is a lower bound with unlimited parallel capacity, not a wall-clock prediction. Sum of durations / worker count is another lower bound under simplified equal resources; never present estimates as measured results.

### 3.4 State, cancellation, failure, durability

Node states: `pending`, `ready`, `running`, `succeeded`, `cached`, `failed`, `blocked`, `cancelled`, `interrupted`, `timed_out`, `resource_refused`. Attempt IDs are distinct from logical node IDs. Run aggregate: `queued`, `running`, `succeeded`, `partial_failed`, `failed`, `cancelled`, `interrupted`; success only if all required closure nodes and selected outputs successful/cached and complete. A failed node never yields successful outputs; downstream dependency failures are explicit blocked with causes. Optional diagnostic outputs are data only if operation explicitly declares their schema and success contract; no implicit failure swallowing. Default independent-branch continuation; optional fail-fast stops new dispatches and cancels pending, records running outcomes or fences them per policy. Retries only opt-in bounded for eligible transient infrastructure failures; deterministic invalid scientific input never retried automatically. Retried attempts are not additional scientific observations. Cache hits are not new execution attempts. Emit append-only sequence-numbered events plus state projection in the same DB transaction. Controller is sole writer, with local root ownership, run/node/attempt fencing tokens and optimistic revision compare-and-swap. Use DB constraints and idempotent event identifiers to prevent duplicate terminal commits. Commit output references for all required output ports atomically with terminal success. If crash after blob publish but before commit, leave orphan. If commit succeeds but response lost, lookup terminal attempt and do not duplicate. No exactly-once computation or arbitrary side-effect guarantee. Core nodes produce only staged artifacts; no overwrite of arbitrary user files. Export is a separate explicit user action with no silent overwrite.

Use spawn workers, bounded input transfer by artifact reference, fixed registry, child lifecycle tracking, timeout and process termination. Controller accepts results only for currently leased active attempt and matching epoch; stale or duplicate messages cannot publish. Cancellation linearization: transaction requests cancel and fences affected attempts, then stops dispatch, terminates managed children after grace and preserves already committed successful nodes. Distinguish committed-before-cancel from cancelled-before-commit. Cancelled run cannot be retroactively successful. Resource refusal and timeout have explicit diagnostics. Terminate managed children and close handles on Windows and Ubuntu; document inability to guarantee arbitrary descendants or hard memory caps without OS facilities. On restart acquire root ownership with OS-backed lock or equivalent tested single-writer mechanism; never steal merely because wall-clock lease elapsed. Fence orphaned attempts, mark interrupted, verify committed artifacts and permit explicit resume using same plan; do not implicitly resume a different graph or external side effects. An interrupted attempt remains historical, with new attempt ID if resumed. A completed node can be reused on resume only if its output hashes/metadata and plan identity verify. Detect disk-full, corrupt DB/artifact, stale optimistic revision, and concurrent writer. Recover via backup and consistent SQLite snapshot, not copying a live WAL. Test crash points with real process exits in disposable projects and deterministic barriers, not sleeps only.

### 3.5 Cache, invalidation and reproducibility

Cache eligibility is explicit: pure deterministic operations and seeded operations with complete resolved seed and environment identity; no global RNG, clock, mutable path, hidden file, network, noncanonical state or untracked package behavior. Cache key K=SHA256(canonical({operation_id, operation_version, implementation_fingerprint, canonical_parameters, ordered_named_input_semantic_refs, output_schema_version, relevant_numeric_settings, effective_seed, environment_fingerprint})). Include platform and qualified dependencies conservatively initially, not only project version. Exclude UI positions, run IDs and attempt IDs; include node ID if used in seed derivation or operation semantics. Node cache keys are computed after dependencies resolve. For independent deterministic inputs identical keys may reuse outputs across graphs; seeded node key includes its actual resolved seed. No failure, partial, cancelled, truncated or unverified artifact enters cache. Validate referenced artifact digest, metadata and expected output schemas on hit. Missing/corrupt entry quarantined and recomputed only if explicit policy permits; preserve diagnostic. Cache lookup/commit never overrides execution evidence. Prefer controller-serialized commit; concurrent misses may compute twice, not exactly once. Cache entry references immutable outputs; GC respects references from runs, revisions, bundles and cache pins. Explicit no-cache replay bypasses reuse for critical scientific verification. Invalidation is recomputation of semantic keys based on effective inputs, not blanket downstream deletion; changed upstream configuration with identical validated outputs can reuse pure downstream result if keys match and node lineage records new producer. Distinguish structural impact preview from actual cache hit.

Derive seeded node RNG from root seed and stable logical identity using a documented SHA-256 domain-separated mapping to NumPy SeedSequence entropy; use explicit generator algorithm and resolved seed recorded per attempt. Example domain `aetherworkflow.seed.v1` plus canonical root seed, node ID, operation ID and optional explicit replicate index. No wall time, process ID, worker slot, Python hash() or retry number. Retries preserve seed; changed node ID changes stream. Identical root seed is not a guarantee of IID streams or numerical equality across libraries; do not conflate pseudorandom independence and formal probability. Seed declaration mandatory for seeded nodes. Independent verification checks stable replay across worker counts under same environment, exact typed comparisons for integers/strings/labels/nulls, finite numeric tolerance abs(actual-reference)<=atol+rtol*abs(reference) with explicit reference and finite nonnegative tolerances. Record max error, mismatch indices, missing/nonfinite classes, shape and unit mismatch. No silent type coercion or ignored failures; environment mismatch is reported even when numerical values agree. Report digest equality separately from semantic match. Compare charts by source numerical artifacts, not visual similarity. Evidence manifests capture actual node attempts, plans and cache lineage; replay never quietly returns cache as fresh run.

### 3.6 Local browser and security boundary

Bind loopback only by default (127.0.0.1, optional explicitly supported ::1), validate Host and Origin, per-session unpredictable write token, no permissive CORS, bounded requests, strict CSP, no external scripts/fonts or telemetry. Protect against DNS rebinding and cross-origin state-changing requests; local-only is not an authentication guarantee against other local processes. Treat all graph labels, imported data, logs and outputs as untrusted text; no innerHTML interpolation or executable SVG. No arbitrary path in HTTP; select project-root scoped artifact IDs. File picker uploads bytes with limit and explicit mapping. No automatic file opening or execution; inert example selection. Bundle downloads attachment with correct MIME and safe filename; CSV spreadsheet formula injection mitigated via explicit safe export option or warning without silent change of canonical data. Browser polling/event feed bounded, sequence-numbered, reconcilable after disconnect; server source of truth. Editor supports mouse and keyboard/table-based alternatives, port compatibility diagnostics, pan/zoom, undo/redo draft edits, dirty state, version conflict and accessible status text (not color alone). Keep graph canvas usable on moderate graphs via virtualization/filtering as needed; qualify admitted limits and document performance. No remote JS build dependency at runtime.

## 4. SDK, CLI and project layout

Illustrative public interface (adapt consistently, document signatures, errors and exit codes):

```python
from aetherworkflow import Workspace, Workflow, Node, Edge, OutputRef
ws = Workspace.open('research')
wf = Workflow(nodes=[
    Node(id='grid', operation_id='array.linspace', parameters={'start':0., 'stop':2., 'count':3, 'unit':'s'}),
    Node(id='scale', operation_id='array.scale', parameters={'factor':2.}),
], edges=[Edge(from_node='grid', from_port='values', to_node='scale', to_port='values')])
rev = ws.save(wf, expected_revision=None)
plan = ws.compile(rev.id, targets=[OutputRef(node='scale', port='values')])
result = ws.run(plan, workers=2, cache='off')
assert result.status == 'succeeded'
assert ws.read_array(result.output('scale','values')).tolist() == [0.,2.,4.]
ws.export_bundle(result.id, 'research.zip')
```

Required CLI surface: `doctor`, `operations [--json]`, `validate workflow.json`, `plan workflow.json --target node:port`, `run workflow.json --workers 2 --seed 42 --no-cache`, `status RUN`, `cancel RUN`, `resume RUN`, `artifact inspect DIGEST`, `compare RUN_A RUN_B`, `export RUN --format html|json|zip`, `verify bundle.zip`, `replay bundle.zip --no-cache`, `serve --root PROJECT`. Persistent run operations need one defined controller ownership model: CLI synchronous local run by default; live cancel via active owner endpoint or durable cancel request (not a competing controller). Exit codes documented: 0 success/valid, 2 input/validation, 3 scientific/run failure, 4 interrupted/cancelled, 5 integrity/environment error (adapt consistently). Machine-readable JSON stdout; diagnostics stderr; no traceback by default, verbose opt-in. Run IDs and statuses available on failures. `doctor` includes runtime, platform, dependency versions, registered operations, optional capabilities, limits, permissions and offline behavior, without secret environment dump.

```text
src/aetherworkflow/              # shared core, registered nodes, static assets
schemas/                        # generated versioned JSON schemas and examples
examples/                       # editable workflows, typed inputs and expected results
tests/{unit,property,integration,browser,adversarial}/
scripts/{qualify,benchmark,license_inventory}.*
docs/{MASTER_HANDOFF,ARCHITECTURE,CONTRACTS,NODES,SECURITY,WORKBENCH,REQUIREMENTS,ADVANCED_ROADMAP}.md
project/                        # runtime data outside source tree
  state.sqlite                  # revisions, references, run attempts, events
  blobs/sha256/                 # immutable bytes
  staging/                      # uncommitted attempt data
  exports/                      # explicitly written reports
  backup/                       # consistent snapshots
```

## 5. Initial release — 30 mandatory subcampaigns

Each package below has dependencies, implementation and minimum acceptance. In addition every package must supply tests, documentation, exact source revision, commands, environment, outcomes and relevant artifact hashes. Do not advance to VERIFIED until all hard criteria have observed evidence. No test-only patch substitutes for absent functionality. Suggested order is strict A1 through F5; explicit dependencies add constraints, not license to skip preceding work.
### Campaign A — Scientific foundation and typed artifact contracts

#### A1 — Installable package and capability discovery
**Dependencies:** None.

**Implementation:** Inspect actual repository, preserve legitimate existing code and history. Establish src-layout distribution, Python 3.11/3.12 metadata, supported dependency constraints, test/browser extras, bundled static assets and entry points. Implement `doctor` and versioned capability discovery without importing other ecosystem projects or accessing the network. Define package-local operation registration API, initial diagnostic identity operation, version and implementation fingerprint policy. Choose license after inspecting existing rights. Document environment acquisition, offline runtime, platform support, project paths and installation from wheel.

**Acceptance:** Build/install wheel into clean virtual environment, import from installed package rather than checkout, exercise CLI doctor and SDK diagnostic. Missing optional capability produces accurate diagnostics. Verify no runtime acquisition, CDN, mandatory sibling dependency or startup subprocess outside declared behavior. Record resolved package versions and wheel hash. A1 local/scoped evidence is provisional until F5 native matrix confirms both platforms.

#### A2 — Strict workflow and port contracts
**Dependencies:** A1.

**Implementation:** Implement core models from §3.1; closed internal schemas, version negotiation, finite scalars, integer/bool separation, bounded lists and strings, duplicate-key rejection and stable node/port identifiers. Explicit artifact kinds, units, quantity kinds, axis descriptions, dtype, shape, missingness and semantic conventions. Expose generated schemas; round-trip native workflow JSON and preserve separately bounded inert foreign metadata. Make `Layout` separate from semantic document and implement canonical digest functions with golden encoding fixtures. Do not equate numerically equal but differently typed values by accidental JSON coercion.

**Acceptance:** Table-driven tests reject wrong versions, NaN, duplicate keys, shape overflow, unknown operation parameter fields, invalid IDs and inconsistent metadata. Round-trip large integer, Unicode label, explicit null, finite float and ordered coordinate examples without type loss. Permuted JSON object order produces same digest; semantic edits change it; layout-only changes do not. Use exact digest reference fixtures and property tests for serialization stability. Document canonical -0 policy and limits.

#### A3 — Typed artifact codecs and integrity
**Dependencies:** A2.

**Implementation:** Implement scalar/text/diagnostic JSON, numeric array, typed Arrow table and static image artifact contracts. Validate header, dtype, shape, axis, null, dimensionality and byte limits before decode where possible; use allow_pickle=False and reject object arrays. Preserve metadata separately with semantic-reference hashes. Stream bounded imported bytes into staged storage with exact original SHA-256, normalize only by explicit typed import operation. Add content inspection and safe preview; check actual image decoding/pixel caps. Use bounded parsing for structured diagnostic payloads and validate all declared outputs.

**Acceptance:** Roundtrip exact int64 beyond 2^53, typed strings/nulls, scalar quantities, rank-2 labeled arrays and table schema. Identical bytes with different units generate distinct semantic references. Reject corrupted/truncated headers, huge shape declarations, mismatched byte size, object arrays, external image references, malformed binary and missing metadata. Alter one raw byte and require failure before scientific execution. Reimport of identical bytes deduplicates content without erasing origin records.

#### A4 — Durable revision and artifact store
**Dependencies:** A2, A3.

**Implementation:** Build project-root storage, content-addressed staging/atomic publication, SQLite schema and migration version, graph/layout revisions, optimistic revision comparison, exclusive controller ownership, reference index and consistent snapshot backup. Support immutable loaded revision and restoration as a new child revision. Reject symlink/path escape and unsafe platform names. Use transactional commits of references only after verified blobs; no destructive garbage collection in core without explicit dry-run/pin awareness. Detect stale locks through actual ownership, not wall-clock heuristics.

**Acceptance:** Concurrent editor save with stale base returns conflict and preserves both original and draft. Fault injection before/after blob publication and DB commit leaves either old or complete new revision, never dangling published reference. Corrupted blob refuses read. Reopening after process exit preserves verified history. Test real Windows path semantics at F5, reserved filenames and case collisions. Verify consistent SQLite backup opens and references resolve; orphan report excludes referenced blobs.

#### A5 — Shared SDK, CLI and application service
**Dependencies:** A1, A2, A3, A4.

**Implementation:** Expose stable SDK objects and service methods for workspace, operations, graph draft/save/load, artifact inspection, diagnostics and explicit workflow validation; CLI parity and structured output. Integrate diagnostic identity graph with exact fixture artifact and minimal execution boundary (full scheduler C). Centralize validation, settings, exception taxonomy and authorization of file mutations. Provide schema files and fixture projects with expected digests or semantic values. No browser-only alternate implementation.

**Acceptance:** SDK and CLI load/save same graph and produce equivalent typed document and artifact references; invalid graphs return actionable code and field path. Installed diagnostic graph works with network disabled after acquisition. Tests cover malformed project, unsupported version, unavailable dependency, permissions and safe exit codes. Write public API notes and API-level contract tests.

### Campaign B — Graph validation, compilation and deterministic planning

#### B1 — Operation registry and parameter schemas
**Dependencies:** A5.

**Implementation:** Implement explicit registry of immutable operation specs, reviewed fixed dispatch callables, input/output schemas, versioned parameter schema, purity/seed declaration, resource estimate and documentation. No project-provided module names, dynamic imports or executable parameter expressions. Resolve exact version, detect duplicate registration and unknown operation with diagnostic. Support graph-independent operation invocation for tests/SDK using same validators. Include core scalar literal, array linspace, scale and identity operations; remaining scientific catalog in D.

**Acceptance:** Enumerate registered operations deterministically and validate representative default parameters. Refuse version drift and extra fields. Verify registry cannot be changed by graph content and no callable resolved from string except registered IDs. Register deliberately invalid test operation output and ensure validation fails. Seed-required operation without effective seed refused; non-seeded operation cannot claim stochastic cache semantics.

#### B2 — Typed graph construction and connection validation
**Dependencies:** B1.

**Implementation:** Build graph index preserving port-level edges and distinct node-level dependencies. Validate endpoint direction, single driver, duplicate edge, required/default input rules, port cardinality, exact/declared dtype compatibility, dimensions, shape constraints, axis identity and semantic quantity kind. Distinguish invalid incomplete drafts from compilable workflows. Return localized structured diagnostics and legal compatible targets without mutating graph. Implement explicit registered cast/conversion/alignment nodes rather than invisible edge conversion; runtime rechecks concrete constraints.

**Acceptance:** Reject self-connection, duplicate IDs, multiple producers, output-to-output, missing port, integer narrowing, length versus time, absolute versus delta temperature, differently labeled axes, optional/null mismatch and implicit broadcasting. Two valid separate ports from same predecessor remain distinct bindings without double-counting readiness. Test graph edit invalidation and diagnostic paths. Compare valid and invalid connections through SDK/CLI/browser service.

#### B3 — DAG compilation, cycles and target closure
**Dependencies:** B2.

**Implementation:** Validate graph structure globally, reject cycles including disconnected ones; return directed cycle witness. Resolve selected node/port outputs, compute ancestor closure and required inputs, detect unresolved inputs in closure, produce deterministic lexicographic Kahn topological order. Freeze node/edge snapshot, not mutable draft. Retain every named binding. Implement reachability, descendants and impact preview with clear distinction from observed cache hits. Document algorithmic complexity; use NetworkX reference or implementation with independent small-graph oracle.

**Acceptance:** Verify graph chain, diamond, disconnected component, multiedge ports, isolated source, empty target and multiple targets. On random small DAGs compare order validity, ancestors and reachable set to independent DFS/exhaustive reference. Shuffle declaration order; equivalent semantic graph yields same plan order (declared list semantics explicitly normalized where unordered). Cycle witness edges must exist and close. Unrelated failing node not executed for selected closure; structural cycle still rejected globally.

#### B4 — Frozen plans, budgets and critical-path estimates
**Dependencies:** B3.

**Implementation:** Plan includes graph revision, semantic digest, exact source artifact bindings, registry fingerprints, environment, seed, resource limits, targets, failure/retry/cache policies and canonical ordering. Compute per-operation size bounds and aggregate admitted estimate; reject impossible resource/attempt limits without starting workers. Calculate longest weighted DAG path and simple work/worker lower bound from declared nonnegative duration estimates, report uncertainty. Record optional defaults as resolved parameters; no hidden mutable path lookup at run time.

**Acceptance:** Changing semantic input, seed, operation version, environment or policy changes plan identity. Layout move does not. Hand diamond path fixture in §7 gives correct estimate and target closure. Negative/nonfinite estimate, unavailable source artifact or insufficient attempt cap rejected. Confirm compile invokes no operation; monkeypatch worker launch and verify untouched. Frozen plan runs original inputs after draft edited; no cross-revision overwrite.

#### B5 — Graph planner and independent oracle gate
**Dependencies:** B1, B2, B3, B4.

**Implementation:** Complete validation/planning API, diagnostic summaries, plan preview/export and dependency visualization data. Add exhaustive tiny graph checks and seeded random DAG generators; compare reference sequential plan, closure and compatibility outcomes to actual compiler. Separate invalid, unsupported, missing input and integrity diagnostics. Publish graph model documentation, complexity assumptions and regression fixtures. Record deterministic plan identity across process restarts under identical environment.

**Acceptance:** Exhaustively enumerate small directed graphs (up to four nodes, no self-edge) for cycle acceptance and compare independent DFS; random typed DAGs with multiport dependencies verify each edge order and closure. Detect disconnected cycles, duplicate drivers and version conflicts. Mutation tests or deliberate counterexamples demonstrate oracle catches at least reversed edge and missing ancestor. Compile 1,000-node/5,000-edge bounded graph without recursion overflow; report actual timing, not a universal bound. All prior A/B tests green.

### Campaign C — Local execution, incremental reuse and recovery

#### C1 — Sequential reference executor and run ledger
**Dependencies:** B5.

**Implementation:** Implement simple sequential execution of frozen plan with real registered operations, input artifact validation, output staging, all-output atomic commit, exact named bindings and state events. Record run/attempt IDs, input and output refs, seed, diagnostics and timing. Implement default independent-branch continuation, blocked descendants and aggregate success rule. Separate run state from editable graph and ensure no hidden partial result publication. Sequential mode serves correctness oracle for parallel scheduler.

**Acceptance:** Execute a diamond and verify shared source executes once per plan, each node receives correct artifact and all selected outputs match hand results. Inject operation failure and verify dependent blocked, independent branch still succeeds and run partial_failed. Multi-output operation returning one invalid output publishes neither success nor cache. State/event projection survives reopen. Sequential failure, invalid scientific parameters and missing artifact diagnostics are distinct.

#### C2 — Bounded parallel CPU worker supervision
**Dependencies:** C1.

**Implementation:** Implement spawn-based fixed worker entry point, controller-owned ready queue and bounded workers/attempts, artifact-reference IPC, numerical thread settings, process startup/exit monitoring and per-node timeouts. Avoid unbounded executor backlog or unbounded worker payload. Dispatch only after committed predecessors. Preserve per-node resolved seed and exact parameters; capture safe bounded errors and warnings. Default two workers, explicit sequential mode. Define fairness for ready nodes and avoid falsely promising deterministic completion order.

**Acceptance:** Independent instrumented barrier tasks overlap with two workers and never exceed configured bound; dependent task does not start before predecessor commit. Compare actual numeric outputs, statuses and input references to sequential oracle for random pure DAGs, worker counts 1/2/4. Seeded graph produces same logical draws and output digests under same environment independent of scheduling. Child exits unexpectedly and reports failed/interrupted; no deadlock or silent success. Windows spawn regression and cleanup verified at F5.

#### C3 — Cancellation, timeouts, retries and failure propagation
**Dependencies:** C2.

**Implementation:** Implement serialized cancel transaction, fencing tokens, no-new-dispatch rule, timeout and managed worker termination. Preserve committed outputs; late messages cannot commit. Optional fail-fast and limited retries only for named eligible transient infrastructure failures; retry same logical node and seed with unique attempt ID. Distinguish user cancel, timeout, invalid input, resource refusal and upstream blockage. Maintain history and diagnostics; do not treat retries as replicates. Implement terminal state projection and user cancellation request from active controller interface.

**Acceptance:** Deterministic barriers exercise result-before-cancel and cancel-before-result; only former retains successful committed artifact, aggregate run reflects cancellation. Pending dependent never dispatched. Timeout tested with actual supervised process. Retry transient fixture succeeds after one failure with unchanged seed and two attempt records; scientific invalid input not retried. Duplicate/stale attempt completion rejected. Fail-fast preserves completed independent results, remaining terminal states accurately explain policy. No zombie managed worker handles after normal tests.

#### C4 — Content cache and incremental recomputation
**Dependencies:** C1, C2, C3.

**Implementation:** Implement cache key §3.5, immutable result references, purity/seed eligibility, validation of hit schemas, byte and metadata hashes, explicit no-cache mode, quarantine corrupt entries and inspect provenance. Resolve node key only when actual predecessor outputs available. Keep cache origin and execution evidence separate. Preview structural invalidation and report actual reuse; preserve references on revision change. No cache for untracked effects or partial results. Treat concurrent cache misses as possible duplicate computation, controller commits consistent result mapping.

**Acceptance:** Cold run executes all nodes; unchanged rerun hits eligible cache without attempts. Layout change hits all; change leaf input invalidates appropriate descendants while independent branch reused. Upstream parameter change yielding identical output permits downstream reuse if semantic key unchanged. Change unit metadata, dtype, code/version, seed or numeric settings and verify appropriate miss. Tamper cached bytes, refuse/quarantine and explicitly recompute per policy. No-cache bypass produces new attempts and matches numerical oracle; failed output never becomes eligible.

#### C5 — Crash recovery, resume and execution assurance gate
**Dependencies:** C3, C4, A4.

**Implementation:** Controller restart with exclusive root ownership; recover event sequence/state, mark unresolved attempts interrupted, fence old worker results, verify committed references and permit explicit resume of same frozen plan. Separate resumed node reuse from global cache hit and prior attempt history. Preserve partially failed run evidence; no silent automatic rerun. Add consistent backup, restore validation and orphan inventory. Establish recovery tests using subprocess exit at deterministic prepublish/postpublish/precommit/postcommit barriers; no fabricated crash claims.

**Acceptance:** Kill controller at each fault point and reopen; only committed complete outputs reused, uncommitted outputs orphaned or safely discarded, no duplicated terminal event. Resumed plan produces same semantic outputs as clean run, recorded attempts differ. Mismatched plan or changed environment refuses exact resume and offers new run. Corrupted committed data reported rather than silently trusted. Concurrent controller attempt refused. Compare event projection and database state after replay; assert no node success with unresolved required dependency. Document lack of exactly-once computation or arbitrary effect rollback.

### Campaign D — Scientific nodes, analysis and neutral evidence

#### D1 — Typed sources and explicit transformations
**Dependencies:** C5.

**Implementation:** Provide registered scalar/array/table literal or artifact sources, linspace, bounded typed CSV import from previously ingested immutable raw bytes, selection, filter with structured predicate, column projection, exact typed cast, explicit array/table extraction, reshape and unit conversion. No arbitrary expression evaluation or silent missing-value handling. Table operations preserve row identities/order/null mask and output lineage. Array operations validate rank, shape, dtype and axes. Explicit unit converter covers admitted multiplicative units and absolute/delta temperature with separate quantity kinds.

**Acceptance:** CSV synthetic fixture retains int64, null and order; row selection exact and typed roundtrip. Unsafe formula-like strings remain literal; output export warning or safe mode documented. Unit conversion 100 cm→1 m, 0 °C→273.15 K, 10 delta °C→10 K difference; reject absolute/delta confusion and incompatible units. Shape product or oversized source refused. Cast of out-of-range int and lossy narrowing rejected unless explicitly named supported policy with diagnostics. Each registered operation has executable fixture and input/output contract.

#### D2 — Bounded mathematical and scientific compute nodes
**Dependencies:** D1.

**Implementation:** Build scalar arithmetic and array scale/add/multiply, reductions, matrix-vector product, linear solve, numerical integration and ODE demonstration using NumPy/SciPy. Prefer explicit array axis and exact compatible labels, no implicit broadcast. Linear solve validates square matrix, rank/condition, reports residual, refuses unsupported singular systems; numerical integration declares method/grid/units and bounded sample count. ODE node uses registered linear decay model, explicit time grid, finite parameters, tolerances and solver outcome; no arbitrary RHS code. Distinguish scientific failure from worker failure. Add diagnostic assertion node with explicit tolerance and error metric.

**Acceptance:** Hand vectors/matrices, integral of linear function, linear decay analytic solution and zero-rate limit. Verify residual against independently computed matrix product and reject singular/ill-conditioned fixtures. Reject overflow, mismatched shapes/axes, invalid time grid and unit-inconsistent arithmetic. Numeric comparison policy distinguishes exact integer from tolerated float. ODE failures do not emit fake successful trajectories. Document algorithm, numerical limits and admitted physical conventions per node.

#### D3 — Statistical, seeded and signal-analysis nodes
**Dependencies:** D2.

**Implementation:** Provide explicit seeded uniform/normal array source, descriptive mean/variance (declare ddof and missing policy), bounded histogram, basic OLS line fit with rank/condition diagnostic, FFT amplitude spectrum on declared regularly sampled time axis, chart generation from numeric artifacts. Use NumPy/SciPy mature routines, no broad replacement of AetherStatistics/Signal. Preserve sample count, sample-rate/unit convention, seed algorithm, transform normalization, one-sided amplitude and DC/Nyquist handling. Chart outputs include source digest, data table and units; never plot across masked gaps.

**Acceptance:** Hand mean/sample variance, line y=2x+1, known exact-bin sinusoid amplitude/frequency, DC and Nyquist tests, uniform seed reproducibility and domain refusal. Constant x rank deficiency explicit; irregular time axis rejected. Compare FFT against direct small DFT independent reference; assert Parseval under declared normalization. Histogram edges and counts verified. Cross-worker seeded output parity and cache key seed separation. Chart source matches underlying numeric artifact, not invented image.

#### D4 — Output comparison, lineage and scientific reports
**Dependencies:** D1, D2, D3.

**Implementation:** Implement run/revision comparison by explicit corresponding node/port, typed metadata and shape/axis checks, exact typed values versus numerical tolerance, warning/status and provenance differences. Trace source-to-output ancestry through actual artifact references, parameter/version/seed records and cache origin; distinguish current dependency edge from earlier producer evidence. Provide machine-readable run summary, node table, metrics and static report with graph, actual figures, failure counts, reproducibility conditions and limitations. No arbitrary HTML; offline embedded assets and escaped text.

**Acceptance:** Compare equal outputs from different workers/revisions, changed numeric result, changed unit, dtype, shape, missing mask, incomplete failure and environment mismatch; report distinct mismatch/incomparable statuses. Exact integer beyond JS safe range survives comparison. Diamond provenance traverses shared ancestor once in graph but retains both edges. Cached result has correct origin and current dependency lineage. HTML report no network or executable imported content; figures use exact published data and source hashes.

#### D5 — Portable evidence bundles and explicit replay
**Dependencies:** D4, C5.

**Implementation:** Export versioned neutral ZIP manifest with workflow/layout, frozen plan, actual run/attempt events, declared input bytes, output artifacts, environment, registry references, comparison and static report; hashes and sizes for every entry, no executable adapter binaries. Verify/import inertly using bounded archive preflight and staged atomic publish; path-safe names cross-platform, no duplicates/symlinks/expansion bombs. Separate verify (integrity only), compatible rehydrate (inert) and explicit no-cache replay (new run) with environment/capability checks. Export JSON, typed table/array interchange and static graph SVG/PNG where admitted.

**Acceptance:** Transfer bundle to fresh project, verify exact hashes, inspect without executing, replay explicit graph and compare to original numeric results and statuses. Alter manifest or blob, remove entry, inject traversal, reserved name, symlink, case collision and compressed oversize; fail before publishing. Failed and cancelled run bundles preserve incomplete evidence and are not claimed reproducible successful outputs. Verify report regeneration and external file independence. No auto-install, URL download or code import from bundle.

### Campaign E — Editable visual workflow workstation

#### E1 — Local service and usable graph editor
**Dependencies:** A5, B5, C5, D5.

**Implementation:** Package loopback HTTP service, strict origin/host/token/size controls, locally bundled graph canvas, operation palette with search/help, real node addition/removal/duplicate, port connection/disconnection, drag layout, pan/zoom, keyboard-accessible node/edge table, undo/redo draft and validation panel. Show port names/types/units and exact errors. Save/load editable JSON and revisions; do not execute while opening. Use actual server validation and revision CAS, no browser-only semantics. Accessible forms from schema with bounded typed inputs.

**Acceptance:** Native Chromium test creates graph from empty document through UI, wires sources/operations, corrects invalid edge, edits parameter, saves/reloads and verifies node IDs/layout. Keyboard/table alternative supports same graph. Malicious label rendered inert; cross-origin and invalid token rejected. No CDN requests, no automatic execution. Reload draft/revision preserves content. UI validation diagnostics match SDK.

#### E2 — Plan inspection and real execution controls
**Dependencies:** E1, C5.

**Implementation:** Target selector by named output, compile preview with closure/order/resource estimates, seed and worker controls, explicit Run/Cancel/Resume/no-cache actions, live state/event view with progress based on terminal logical nodes (not fake time), node inspector, attempt history and failure propagation display. Browser disconnect/reconnect reconciles sequence and snapshot. Show cache hit versus execution; user can open completed artifact without graph mutation. Disable dangerous concurrent edits to frozen run identity while allowing independent draft editing.

**Acceptance:** Browser selects one target from branched graph, runs real calculation, verifies unrelated branch excluded and output matches SDK. Exercise actual cancellable task and timeout with terminal state and preserved prior outputs. Trigger failure and inspect blocked descendant plus independent output. Disconnect page then reload and reconcile run events; no duplicate run. Change draft while running and confirm result tied to frozen revision. Screen capture actual successful and failure views.

#### E3 — Artifact, comparison and lineage panels
**Dependencies:** E2, D4.

**Implementation:** Typed numeric/table/diagnostic/plot inspector, paginated bounded previews, dtype/shape/units/missingness and exact digest, source lineage graph with actual edges, compare run selection and explicit tolerance, mismatch details, cache eligibility and observed reuse panel. Visualize numeric changes, distributions and time series from actual artifacts; do not draw misleading interpolation across missing values. Provide evidence download and static report. Handle inaccessible/corrupt references explicitly.

**Acceptance:** Browser verifies table exact large integer and null display, chart values against numeric fixture, graph lineage of shared source, compare cached versus fresh, change upstream node and view cache miss/hit evidence. Unit mismatch shown incomparable, failed output no fabricated zero. Download bundle and verify through CLI. Native test asserts actual numeric content and not just screenshots; capture screenshot of data and lineage panels.

#### E4 — Revision management, project recovery and accessibility
**Dependencies:** E1, E2, E3, A4.

**Implementation:** Project home, recent local revisions, named workflows, draft autosave with base revision, conflict resolution through explicit save-as/reload, historical run browsing, restore revision, import/export with clear verification/approval steps. Startup recovery status and explicit resume. Keyboard focus, readable zoom, contrast, status labels and reduced-motion behavior; no hidden destructive actions. Local storage contains only appropriate UI preferences, server owns data. Document root ownership and backup/restore procedure.

**Acceptance:** Two browser tabs editing same base: first saves, second receives conflict without lost draft. Recover draft after service crash, restore earlier revision as new revision, completed results still accessible. Import inert bundle with explicit review; no run until authorized. Keyboard navigation and accessible names verified; narrow viewport usable via list alternative. Corrupted artifact/run state displays actionable error; user can export verified prior evidence. No implicit deletion of original revision.

#### E5 — Guided workflow gallery and workstation parity gate
**Dependencies:** E1, E2, E3, E4, D5.

**Implementation:** At least 18 editable end-to-end workflows listed in §7, synthetic inputs with licenses and expected values, step-by-step explanation of purpose, node types, units, limitations, failure cases and reproducibility. Every core registered node covered by at least one successful fixture or explicit capability-specific test; include failure, cancellation, resume and cache demonstrations. Provide searchable gallery and run plans with no remote assets. Document all SDK/CLI/UI operations and how to build a new workflow without code.

**Acceptance:** Gallery validator loads every example, compiles expected valid cases, executes real nodes and matches explicit references or expected failures. Registry coverage machine-checkable. Representative examples run through native browser including source import, graph edit, run, cache/recompute, comparison, save/reload and bundle replay; UI/CLI/SDK outputs match same plan. No static mock graph substituted for real run. Every gallery example can be edited and saved as a new revision.

### Campaign F — Evidence, packaging and qualification

#### F1 — Mathematical, graph and scientific integration gate
**Dependencies:** E5, D5, B5.

**Implementation:** Consolidate independent analytic oracles, randomized DAG tests, sequential/parallel differential tests, typed artifact roundtrips and end-to-end gallery. Independently validate graph ordering, output values, lineage, units, seed behavior and cache semantics; preserve negative results. Add regression tests for discovered bugs; document supported numerical domains. Create evidence mapping from each hard acceptance clause to actual test names, expected result and artifact. Do not simply compare engine with itself for mathematical claims.

**Acceptance:** All §7 reference fixtures observed, including exact graph/cycle counts, arithmetic, linear solve/integral/ODE, FFT, stats, unit conversion, seeded identity and typed nulls. Different worker counts preserve same-environment semantic outputs, all no-cache replays verify. Distinguish unsupported feature, expected scientific failure and test failure. Each mandatory operation has tested contract and example. Publish test report with actual counts, seeds and command vectors.

#### F2 — Adversarial state, security and resource qualification
**Dependencies:** F1, C5, E4.

**Implementation:** Test actual cancellation races, timeout, worker death, controller crash and resume, duplicate events, storage corruption, concurrent revision/writer, artifact bombs, invalid shapes, archive attacks, graph cycles, metadata spoofing, unsafe HTML/URLs, cross-origin, resource limits and cache poisoning. Prefer deterministic barriers and subprocess fault injection; test negative inputs without executing unknown code. Document threat model and nonclaims, including application limits versus OS security boundary. Repair real defects rather than hiding checks.

**Acceptance:** Fault-injection matrix produces allowed terminal histories and no partial successes. Verify reference counts and immutable digests post-recovery. Enforced size limits tested before allocation and during ingestion; failed imports leave no published reference. Browser inert malicious labels/outputs and unauthorized mutations blocked. No external traffic in guarded tests. No arbitrary executable workflow operation, unsafe deserializer or path traversal. Remaining unsupported threat classes explicitly disclosed.

#### F3 — Native packaging and offline qualification machinery
**Dependencies:** F1, F2.

**Implementation:** Build source/wheel workflow, constraints and resolved inventories for Python 3.11/3.12 Windows/Ubuntu, clean venv install from pre-acquired wheelhouse with --no-index, pip check, actual installed import and bundled assets. Browser binary acquired during setup then offline test; runtime socket guard/loopback allowance and browser network interception; document guard scope rather than claim OS air-gap. Native spawn, process termination, path safety, SQLite locking/backup, graph edit and execution tests. Prepare exact-SHA workflow with artifacts and no secrets. Scoped CI during development; execute full matrix only F5 unless user explicitly authorizes additional qualification.

**Acceptance:** Scripts themselves exercised in scoped environment, no reliance on source-tree imports or missing package data. Machine-readable manifests include platform, interpreter, dependency versions, wheel hash, command vectors, test XML and screenshots. Native full acceptance remains pending until F5 observed green. If browser cannot install/run on target, that cell is blocked, not silently skipped. Optional capability skip allowed only if documented and outside mandatory envelope.

#### F4 — Benchmarks, graphical documentation and rights
**Dependencies:** F1, F2, F3.

**Implementation:** Benchmark §8 workloads, repeat at least three times after warmup and semantic parity check. Compare sequential/parallel for same graph/outputs, cold/warm/no-cache with same policy, record scheduler/worker overhead and full execution separately. Report machine, source SHA, versions, seeds, graph size, workers/threads, failure counts and memory metric scope. Produce graphical README from actual computed data and native screenshots (not conceptual mock-ups), architecture and dataflow diagrams, setup walkthrough, limitations, license and third-party notices, resolved asset/dependency license inventory. No invented performance target achieved or unverified rights claim.

**Acceptance:** Raw timing vectors, median/spread and parity evidence for each workload. Explain when parallel overhead loses; no speedup claim without equivalent baseline. Memory measurements include parent/worker scope or explicitly exclude it. Verify every README image exists and is actual output, links resolve in repository, instructions execute. MIT original code or justified compatible license, upstream notices and asset hashes preserved. No unauthorized binary redistribution. Historical benchmarks labeled exact earlier source if final code changes.

#### F5 — Exact-SHA mandatory release gate
**Dependencies:** F1, F2, F3, F4.

**Implementation:** Audit A1–F5 all 30 packages individually against hard acceptance clauses and evidence. Freeze candidate source, run full four-cell native clean-wheel/browser/worker/replay matrix on exact SHA, independent critical fixture reruns and verify packaging, offline guards and no mandatory other Aether dependency. Preserve historical red CI and repair records. Publish requirement ledger, actual native artifacts/manifests, qualification report, release notes and checkpoint. Final docs-only descendants may refer to tested source if tree diff proves executable content unchanged; do not claim new wheel build from them. No merge/tag or G–L start without explicit approval.

**Acceptance:** Four native platform cells genuinely pass mandatory tests; no fabricated or stale green evidence. All 30 VERIFIED only if each criterion supported; otherwise list remaining OPEN/BLOCKED/IMPLEMENTED_UNVERIFIED and next executable work. Tests include real graph editor, real parallel execution/recovery and no-cache replay from installed wheel. Re-read branch head, CI conclusion and artifact digests; record artifact expiration and any binary not independently inspected. Release readiness is bounded by documented contract, not universal scientific correctness or OS security. Deliver final status and links, retain history.

## 6. Advanced development — 30 packages (not initial release prerequisites)

Execute only after F5 and explicit continuation approval. Each advanced package inherits the strict contracts, evidence ledger, dependency and reproducibility discipline. The core static DAG must continue to work independently. New capability modes are opt-in and versioned; advanced dataflow semantics cannot silently reinterpret old graphs. Scoped CI during development; complete matrix at L5.

### Campaign G — Hierarchical graphs and bounded control flow

#### G1 — Versioned reusable subworkflows
**Dependencies:** F5.

**Implementation:** Define reusable subgraph templates with explicit typed interface, parameter declarations, version, immutable source digest and namespace expansion. Freeze nested revisions before compile. Reject recursive references, ambiguous names, cycles spanning subgraph boundaries and expansion over budgets. Keep internal node identity stable under template instantiation; qualify seed namespace and cache keys. Provide editor group/collapse and template library, not hidden dynamic code.

**Acceptance:** Expanded nested diamond equals manually flattened reference in outputs and required dependencies. Distinct instances have distinct logical identities and expected seed streams. Updating template cannot alter frozen prior run. Detect recursive template, unknown version, incompatible exported port and expansion bomb; diagnostics identify nested path. Roundtrip portable template without external package.

#### G2 — Typed conditional branches and joins
**Dependencies:** G1.

**Implementation:** Add explicit boolean predicates from registered bounded operations, branch interfaces, runtime selected-branch materialization and typed merge ports. Define skipped-by-condition state separate from blocked/failed. Freeze both branches structurally but execute only selected branch, and record predicate artifact. No arbitrary expressions or truthiness on arrays. Require compatible result contracts or explicit tagged union. Preserve branch selection in cache lineage.

**Acceptance:** True/false fixture executes only selected branch; unused failure node remains intentionally skipped and not a run failure. Missing predicate or wrong dtype refuses execution. Merge does not silently choose another output after selected branch fails. Compare flattened manually selected reference; validate both branch contracts before dispatch. Replay preserves exact decision and evidence.

#### G3 — Bounded map and reduce composition
**Dependencies:** G1, G2.

**Implementation:** Map a frozen subworkflow over finite explicit list/table rows with stable item identities, bounded expansion/concurrency and per-item seed derivation. Preserve input order independently of completion. Reduce only via registered operation and declared failure/missingness policy; never treat failed items as zeros. Define empty input identity where mathematically supported. Keep per-item attempts and artifact references, avoid duplicate materialization.

**Acceptance:** Map scale over [1,2,3], sum 12 at factor 2; reorder completion and preserve ordered results. Duplicate values with distinct item identities retain both outputs. Empty sum allowed with declared identity, undefined empty mean fails explicitly. Failed item remains visible and strict reduction blocked; explicit partial policy labels excluded count. Cap expansion before resource submission; resume preserves item identity and seed.

#### G4 — Explicit bounded iteration and convergence
**Dependencies:** G2, G3.

**Implementation:** Introduce versioned loop composite with typed state, fixed body subgraph, explicit initial state, maximum iterations, registered convergence predicate/tolerance and termination diagnostics. Internally unroll or sequentially instantiate acyclic iteration plans; no arbitrary graph cycles or unbounded while loop. State immutable per iteration, seed domain includes iteration index. Distinguish convergence, maximum count, invalid state and numerical failure. Retain intermediate checkpoints under explicit bounded policy.

**Acceptance:** Fixed point x[n+1]=(x[n]+2)/2 from 0 matches 2(1-2^-n); stopping criterion verified analytically. Divergent and oscillating cases reach maximum or fail explicitly; no false convergence. Reject negative tolerance, state shape drift and unbounded iteration. Cancellation/resume from committed iteration yields clean-run equivalent result with attempt history. Old static DAG cycles still rejected.

#### G5 — Advanced control-flow assurance gate
**Dependencies:** G1, G2, G3, G4.

**Implementation:** Combine templates, conditionals, map/reduce and bounded iteration with deterministic namespacing, resource estimation and nested provenance; update SDK/CLI/editor/report and schema migrations. Independent flattening or finite unrolling oracle for admitted small graphs; retain explicit skipped and failed states in visualization and bundles. Reject unsupported nested complexity and ambiguous typed boundaries.

**Acceptance:** Nested conditional inside map inside template passes independent reference; loop checkpoint recovery and failed branch counterexamples preserved. Exact budget accounting includes expanded logical instances, not template count alone. Original A–F gallery replay unchanged. All new operations and control states documented and covered; no expansion of mandatory sibling dependencies.

### Campaign H — Advanced scheduling, caching and large local DAGs

#### H1 — Resource-aware local scheduling
**Dependencies:** F5, C2.

**Implementation:** Define node resource requests (CPU slots, conservative memory estimate, I/O class), local worker capacity and admission rules. Implement deterministic tie-breaking with optional priority/critical-path policy, bounded queue and anti-starvation behavior; no claim optimal makespan. Resource estimates distinct from measured use; reject individually impossible requests before dispatch. Keep sequential baseline and fixed resource assumptions in plan identity when semantically relevant.

**Acceptance:** Instrumented synthetic resource tasks never exceed declared slot capacity; impossible node refused; independent branches can progress. Compare small scheduling instance to exhaustive feasible schedule and report optimality gap rather than claim optimum. Cancellation releases accounting; failed or interrupted task never leaks slots. Seeded/numerical parity across scheduler policies. Document estimate inaccuracies and no OS memory guarantee.

#### H2 — Scalable graph indexing and incremental compilation
**Dependencies:** H1, B5.

**Implementation:** Profile actual graph operations; support larger qualified DAGs using compact adjacency indexes, paginated graph inspection and incremental validation with full-compile fallback. Preserve port multiedges and deterministic ordering; use explicit bounded algorithms, no recursive traversal of deep graph. Invalidate changed operation schemas and metadata. Raise limits only after memory and time evidence, not arbitrary constants.

**Acceptance:** Random edit sequences compare incremental result against full rebuild including cycle insertion/removal, port edits and disconnected components. Large chain/wide/fan-out workloads measure time and resident memory; report exact tested size, no universal scalability claim. Incremental cache invalidation identical to cold compile. Failure leaves previous frozen revision valid and editable draft diagnosed.

#### H3 — Artifact streaming and chunked dataflow
**Dependencies:** H2, A3.

**Implementation:** Add explicitly streamable registered operations on typed Arrow batches or numeric chunks with ordered chunk manifests, backpressure, bounded queues and atomic logical completion. State chunk-boundary semantics; operations requiring full data declare non-streamable. Maintain nulls, units, labels and exact row order; numerical reductions use declared accumulation and tolerance. No partial stream mistaken for complete artifact. Handle failure, cancellation and staging cleanup.

**Acceptance:** Stream typed table with nulls/large ints across chunk sizes and compare whole-batch reference; ensure no missing/duplicate rows. Float reduction compared with high-accuracy reference and declared tolerance. Slow consumer bounds queue; interrupted stream never commits success or enters cache. Oversize nonstreamable node refuses before allocation. Measure memory of actual stream and report native allocation limitations.

#### H4 — Durable cache policies and storage lifecycle
**Dependencies:** H2, H3, C4.

**Implementation:** Add inspectable cache quotas, pinning, deterministic eviction policy and transactional reference-aware garbage collection with dry-run. Distinguish source, revision, evidence bundle, active plan, cache and retention references. Cache version/migration policy and corruption quarantine; backup consistency with GC. No silent loss of prior scientific evidence. Cross-project cache is optional only with explicit privacy scope and identity isolation.

**Acceptance:** Shared blob referenced by two runs survives cache eviction, unreferenced blob collected only after explicit authorization. Concurrent active reader/run pin prevents deletion. Crash during mark/sweep leaves recoverable state and no referenced loss. Tampered cache cannot poison result. Compare usage before/after against exact manifest sizes; quota failure actionable and no partial commit.

#### H5 — Local performance and scheduling gate
**Dependencies:** H1, H2, H3, H4.

**Implementation:** Qualify integrated large graph, resource scheduling, streamed artifacts and cache lifecycle with equivalence against small reference engine. Establish repeatable benchmarks across chain, wide, sparse random, data-heavy and skewed workloads. Instrument scheduler/worker overhead, serialization, cache and memory with scope. Publish empirical workload boundaries and regressions, avoid expensive full matrix during development.

**Acceptance:** Same typed scientific results/statuses under admitted policies, no data loss across backpressure and GC. Benchmark repeated runs on pinned environment, include cases where optimization loses. Reproduce key failure and recovery tests on native platforms at advanced final gate. Document tested large graph/stream limits and budget choices; no unsupported exact-speed promises.

### Campaign I — Optional scientific adapters and trusted extensions

#### I1 — Versioned neutral adapter protocol
**Dependencies:** F5, D5.

**Implementation:** Define adapter discovery, immutable capability descriptor, named typed port contract, supported schema/version negotiation, deterministic/purity and resource declaration, input/output manifest and diagnostics. Core imports no adapter automatically from graph content. Optional separately installed adapter registered by explicit local user action; graph references approved ID/version and fingerprint only. Keep adapter process separate from controller. No package download or dynamic source evaluation.

**Acceptance:** Two independent toy adapter packages implementing neutral contract work without sibling repos. Wrong capability, version, port unit, executable fingerprint or result hash refused. Opening graph with unavailable adapter is inert and shows missing capability. No adapter implicitly loaded by importing a bundle. Core gallery works without optional extras.

#### I2 — Explicit trusted local Python task adapter
**Dependencies:** I1.

**Implementation:** Support user-approved installed Python entrypoint from local environment, frozen executable/package identity, typed immutable input directory and staged output manifest. Display trust warning: user code executes with local account permissions, not sandboxed. Prohibit graph-provided arbitrary commands, shell interpolation or hidden environment passthrough. Approval binds capability/version/fingerprint and scope; environment change requires new review. Default no-cache unless independently declared deterministic and verified.

**Acceptance:** Approved benign fixture reads declared array, produces typed result and matches direct reference. Unapproved or modified adapter never launched. Timeout/cancel tested; malformed manifest or output traversal refused by controller. Distinguish process supervision from filesystem/network isolation; do not claim arbitrary external effects rolled back. Logs bounded, secrets not automatically dumped. Replay requires explicit authorization and compatible environment.

#### I3 — Scientific artifact and notebook adapters
**Dependencies:** I1, I2.

**Implementation:** Implement neutral file adapters for typed arrays, Arrow tables, model result manifests and notebook task request/results. Optional notebook adapter invokes only explicitly trusted local notebook environment using defined parameter/input contract; never autoexecutes imported `.ipynb`. Preserve notebook source/run identity, stale/error status and evidence link. Design conformance without mandatory AetherNotebook or AetherData installation; optional real integration tested only where available.

**Acceptance:** Roundtrip artifacts from independent reference producer; incompatible schema/units fail. Notebook fixture executes only after approval, outputs expected typed value with source/environment manifest; notebook cell failure blocks dependent node. Missing optional notebook environment reported accurately. Neutral core tests work without optional package; do not claim actual Aether repository compatibility unless observed on exact versions.

#### I4 — Experiment and simulation exchange adapters
**Dependencies:** I1, I2, I3.

**Implementation:** Define neutral experimental plan/trial result and simulation trajectory interfaces, including units, time axes, parameter/seed identity, failure states and artifact references. Support optional trusted provider adapters for installed scientific tools, version and capabilities pinned; no cloning or mandatory dependencies on any Aether engine. Orchestrator treats experimental unit and logical trial as provider semantics, not retries or workflow execution attempts. Avoid claiming causal or statistical validity from aggregation alone.

**Acceptance:** Independent synthetic simulator and experimental provider exchange files through adapter and reproduce analytical result. Mismatched time/units, trial duplicate, missing failure records rejected. Optional actual provider qualification captures versions and commands or marked unavailable; no fabricated integration. User approval, timeout and no-cache semantics match I2.

#### I5 — Adapter ecosystem and trust qualification
**Dependencies:** I1, I2, I3, I4.

**Implementation:** Publish adapter SDK/template, conformance harness, capability inventory and permissions/trust documentation. Test version drift, missing executables, malicious metadata, invalid output contracts, crashes, cancellation and independent providers. Keep external effects clearly outside exactly-once and rollback guarantees. Package adapters as optional extras or separate installables with reviewed rights; no remote marketplace or automatic installation.

**Acceptance:** Core wheel installs and passes mandatory tests without adapters. Two reference external providers pass conformance; advanced optional actual integrations evidenced separately. Changed fingerprint invalidates approval/cache. Inert graph import tested; output and log sanitization confirmed. Explicit trust boundary displayed in CLI/UI and evidence. No unapproved process launch from project content.

### Campaign J — Optional distributed execution and durable campaigns

#### J1 — Backend-neutral execution interface
**Dependencies:** H5, I5.

**Implementation:** Separate scheduling plan from backend submission, lease/fencing, status polling, cancellation, capability and artifact transfer. Local backend remains default and conformance reference. Define explicit remote opt-in, endpoint/credential ownership and transport limits; no cloud dependency. Backend must return same logical output contract and distinguish unknown outcome from failed/cancelled. No exactly-once remote guarantee.

**Acceptance:** Local backend passes conformance and all core semantics unchanged. Fake transport only tests protocol, not actual distribution; injected message duplicates, stale epochs and lost acknowledgments preserve state. Incompatible backend capability refuses before dispatch. Test disconnect marks unknown/interrupted rather than false success. No network use in default local mode.

#### J2 — Qualified optional LAN worker backend
**Dependencies:** J1.

**Implementation:** Implement or integrate a mature opt-in LAN execution backend with explicitly configured authenticated peers, approved capability fingerprints, encrypted transport when supported by chosen protocol and verified transfer hashes. Do not expose unauthenticated execution endpoint. No automatic discovery/exposure or arbitrary remote command execution. AetherGrid may be an optional independently installed backend through neutral contract; not required. Restrict execution to approved operations and user-configured trust domain; document actual security guarantees.

**Acceptance:** Actual two-worker LAN or isolated local-process network integration executes independent tasks and typed artifact roundtrip; distinguish simulated network from physical multi-host evidence. Wrong credentials/fingerprint or oversized payload rejected, tampered transfer fails integrity. Disconnect/reconnect and cancellation tested; stale remote result fenced. If genuine multi-host capability unavailable, document scope and leave corresponding qualification open.

#### J3 — Long-running campaigns, retries and resumable shards
**Dependencies:** J1, J2, G3.

**Implementation:** Add explicit campaign manifest of frozen graph variants/shards, stable shard identities, per-shard plan and resource quota, resumable execution and bounded retries. Separate workflow campaign from AetherExperiment experimental design; user-provided plan drives variants and no automatic inference. Persist completed shard evidence and failures, expose progress counts, avoid duplicate seed/identity unless explicitly intentional. Backend recovery and unknown remote side-effect outcome documented.

**Acceptance:** Interrupt after committed shards, resume only unfinished compatible shards; same aggregate typed results and counts as uninterrupted local reference. Duplicate shard IDs rejected; same input with distinct explicit shard IDs retained. Failed shard not dropped, retries not counted as new shards. Change graph/version/environment cannot silently resume old campaign. Remote disconnect and late result fencing verified where backend available.

#### J4 — Portable backup, migration and disaster recovery
**Dependencies:** J3, H4.

**Implementation:** Implement consistent project snapshots including SQLite state, verified blob references, migrations, backup manifest, restore into separate root and integrity scan. Preserve historical run/event/attempt lineage. Remote incomplete state remains unknown until reconciled; no fabricated status. Support explicit migration from released schema versions with rollback/backup; never overwrite only original copy. Document filesystem durability limits and storage footprint.

**Acceptance:** Backup while controller active via coordinated snapshot; restore verified committed state and compare manifests. Corrupt backup rejected before publish; interrupted migration leaves original usable. Restore and resume same plan with compatible environment; old worker tokens invalid. Test both OS path semantics and large artifact references. Archive version support explicit; unsupported future schema actionable.

#### J5 — Distributed and durable campaign qualification
**Dependencies:** J1, J2, J3, J4.

**Implementation:** Integrated optional-backend tests and failure matrix: network partition, lost acknowledgment, duplicate completion, worker death, controller restart, missing capability, quota, cancellation and backup recovery. Compare actual distributed outcomes to local no-cache baseline, record machine topology, versions and transport config without secrets. Do not infer scaling from one-host process tests. Keep advanced backend features optional and explicit.

**Acceptance:** All tested committed outputs and logical identities match local reference; no silent lost/duplicate terminal record. Unknown remote outcome reported accurately and no unsafe retry of non-idempotent external effect. Real backend evidence required for verified status; untested multi-host or transport security conditions remain open. Local offline installation and F5 behavior preserved.

### Campaign K — Neutral research interoperability and provenance

#### K1 — Versioned scientific exchange schema
**Dependencies:** G5, I5.

**Implementation:** Consolidate neutral graph/plan/artifact/diagnostic/provenance exchange contracts with generated schemas, conformance cases, version negotiation and migrations. Define portable logical IDs without absolute paths, explicit units and typed encodings. Export only authorized data and metadata; no secret/environment dump. Keep optional formats inert, unsupported operations visible; imported graph not equivalent to executable plan unless capability and hashes match.

**Acceptance:** Independent producer/consumer roundtrip scalar/array/table/trajectory/diagnostic and graph manifest with exact semantic metadata; reject incompatible version or lossy conversion. Preserve original bytes and report any representation transformation. No mandatory external ecosystem dependency. All conformance fixtures and schema versions documented.

#### K2 — Provenance graph, research citations and lineage queries
**Dependencies:** K1, D4.

**Implementation:** Build queryable provenance graph from actual revisions, plans, artifacts, runs, attempts, sources and cache ancestry; represent shared content and multiple origin claims without conflating them. Include explicit dataset source/license/citation metadata, software versions and reference identifiers. Distinguish user-declared source citation from verified bytes and external claims; no invented DOI or source. Provide lineage queries and export structured JSON/graph format.

**Acceptance:** Diamond, cache reuse, replay and resumed run yield expected lineage and distinct attempt identities. Source license omission flagged, not fabricated; same hash with two origins retains both. Trace selected output to exact declared input hashes and actual operation versions. Detect missing/cyclic provenance references where forbidden; external links inert and optional.

#### K3 — Scientific workflow comparison and reproducibility profiles
**Dependencies:** K1, K2.

**Implementation:** Define explicit comparison profiles (exact typed, numeric tolerance, approved unit conversion, declared stochastic summary) and workflow structural/semantic diff. Compare output mappings only when user defines correspondence or stable identity establishes it. Stochastic comparisons require appropriate experimental design and sample identity; no automatic equivalence inference from p-value or mean. Report environmental differences, failures and unsupported data kinds.

**Acceptance:** Compare renumbered graph only with explicit mapping; detect hidden parameter/unit/axis change. Exact numeric/typed tests plus tolerance boundary and nonfinite classifications; no automatic alignment or coercion. For a qualified stochastic fixture validate reference summary and preserve per-trial identity; unsupported inference refused. Export profile and comparison result so independent replay can repeat criteria.

#### K4 — Portable research dossier and optional ecosystem links
**Dependencies:** K1, K2, K3, J4.

**Implementation:** Compose self-contained research dossier linking graph, design assumptions, source citations, data/operation manifests, results, figures, failure evidence, reproducibility profile and archive hashes. Optional neutral import/export adapters for other Aether tools only with explicit user selection and installed capability. No automatic network fetch or claim all tools installed. Provide machine-readable artifact index and human-readable report with license and privacy boundaries.

**Acceptance:** Fresh offline project verifies dossier, navigates actual graph and traceable figures, imports compatible inputs and explicitly replays admitted graph. Remove/tamper one artifact and detect. Independently validate report values against results. Optional ecosystem link test on exact versions or explicitly unverified; missing provider doesn't break core. No secrets or unauthorized dataset bytes in export selection.

#### K5 — Research integrity and interoperability gate
**Dependencies:** K1, K2, K3, K4.

**Implementation:** Cross-check neutral schemas, independent producer/consumer, graph/provenance integrity, replay, failure accounting and report regeneration. Preserve negative results, schema drift and unsupported operations; provide migration notes and compatibility matrix scoped to actual tested providers. Audit cache origin, source citation and explicit trust decisions. No claim independent scientific verification merely because exchange succeeded.

**Acceptance:** End-to-end research dossier verified from independent environment; every reported numeric result traced to typed artifact and exact plan. Failure/skipped/interrupted outputs retain status, no successful inference from partial data. Tamper and schema drift caught. Original core examples still replay. All interoperability claims evidence-backed, optional integrations separated from mandatory scope.

### Campaign L — Advanced workstation, distribution and release

#### L1 — Advanced visual graph editing and navigation
**Dependencies:** G5, H5.

**Implementation:** Add hierarchical graph editing, conditional/map/loop visualization, grouping, layout algorithms, search, dependency highlighting and virtualized large graph rendering. Provide accessible list/tree/keyboard editing; graph visuals derive from server semantic plan and actual execution. Show expanded logical nodes and resource estimates without freezing UI. Preserve layout-only cache neutrality and stable IDs.

**Acceptance:** Native browser creates and edits reusable subworkflow, conditional and map, executes and inspects actual nested results. Large graph navigation measured with defined tested sizes and no fake graph truncation. Keyboard alternative and zoom tested. Layout changes do not affect semantic plan or cache. Invalid nested connection localized and corrected.

#### L2 — Advanced execution monitoring and scientific visualization
**Dependencies:** L1, H5, J5, K5.

**Implementation:** Campaign monitor, worker/backend status, critical-path estimated versus measured timeline, resource use and cache impact, advanced artifact comparison, failure and retry drilldown. Explicit backend trust and capability controls, no hidden remote connection. Real graph/trace views, bounded event streaming and accessible summaries. Export scientific plots and interactive research views with static offline fallback.

**Acceptance:** Browser campaign cancellation/resume, remote optional backend status where qualified, partial failure and lineage comparison. Timeline values equal actual event data; estimates labeled. Large event history paginated and reconciled across reconnect. Plot source numeric parity and safe HTML output. No automatic network use in local mode; optional backend controls disabled when unavailable.

#### L3 — Extensibility, documentation and research templates
**Dependencies:** I5, K5, L1, L2.

**Implementation:** Provide versioned operation/adapter extension SDK, local explicit registration and safe untrusted graph import, tested template gallery for cross-disciplinary flows and advanced features. Developer docs cover operation purity, typed schemas, reproducible seeds, cache invalidation, resource limits and evidence. Include portable reports and project templates without arbitrary code injection. Document feature compatibility and migration.

**Acceptance:** Independent developer implements benign registered extension from docs, passes contract and no-cache parity tests. Unknown/unapproved extension graph remains inert. New gallery includes nested, streaming, optional adapter and campaign workflows with expected values. Test extension version drift and missing capability. Licenses/attribution for templates and examples explicit.

#### L4 — Native distribution and operational hardening
**Dependencies:** L1, L2, L3, J4.

**Implementation:** Qualify native Windows/Ubuntu distribution option (installer or documented portable bundle), offline dependency acquisition and local data placement, upgrade/uninstall behavior, backup/migration and licensing of bundled dependencies. Installer never deletes user projects by default. Review permissions, network defaults, asset integrity, dependency vulnerabilities and reproducible packaging where feasible. No auto-update network requirement.

**Acceptance:** Actual install/upgrade/uninstall on clean native environments with preserved project and replay; report exact package hashes and signature status, do not claim signed without evidence. Offline core run and local-only bind. Third-party redistribution obligations reviewed for included artifacts; incompatible license blocks packaging or chooses non-bundled install. Optional features separately detected; no forced cloud or GPU.

#### L5 — Advanced exact-SHA complete release gate
**Dependencies:** L1, L2, L3, L4, G5, H5, I5, J5, K5.

**Implementation:** Reaudit all 60 A–L packages and retained initial behavior, freeze exact candidate and execute full native matrix plus qualified optional backend/adapter configurations. Independent oracle reruns, advanced browser workflows, migration/backup and offline packaging. Consolidate actual evidence, performance/regressions, unresolved capabilities, rights, report, release notes and checkpoint. No tag/merge without explicit user authorization.

**Acceptance:** Each hard clause mapped to observed evidence on exact source or justified unchanged executable scope with diff. No mandatory skips or manufactured green. Optional mode qualifications separate and honest; unqualified required advanced capability remains OPEN/BLOCKED. Preserve all prior evidence and negative results. Publish final candidate manifest and next work; no claim 60/60 if any acceptance gap remains.

## 7. Mandatory gallery and independent reference fixtures

All gallery projects are editable, locally available, licensed synthetic fixtures. Include instructions, operation schemas and expected outcomes. Store expected numerical references independently of the actual engine; a test that generates its expected value by running the same implementation does not qualify as an oracle. Where expected failures are intentional, include exact diagnostic class and explain why. Use simple transparent mathematical cases rather than pretend domain realism.

| ID | Workflow | Reference / minimum acceptance |
|---|---|---|
| EX01 | Scalar arithmetic pipeline | Sources 2 and 3, addition 5, multiply by 4 gives 20. Typed exact scalar and lineage. |
| EX02 | Array creation and scale | linspace(0,2,3)=[0,1,2], scale by 2→[0,2,4]; shape and unit unchanged. |
| EX03 | Diamond fan-out/fan-in | x=2, branches x+3=5 and 4x=8, merge sum 13. Shared source single logical execution, two dependency edges. |
| EX04 | Selected-output closure | EX03 plus independent failing node; target merge closure excludes unrelated node, successful output 13. Global structural cycle still rejected. |
| EX05 | Typed CSV pipeline | Four rows `(1,10),(2,null),(3,30),(9007199254740993,40)` with int64 ID and nullable integer value. Filter ID≥3, preserve row order and values 30,40; exact large ID. |
| EX06 | Physical unit pipeline | 250 cm→2.5 m, plus 1.5 m→4 m using explicit conversion; direct cm/m edge refused unless operation explicitly accepts both and converts by declaration. |
| EX07 | Temperature conversion | 0 °C→273.15 K; 100 °C→373.15 K; 10 delta °C→10 K difference. Absolute/delta mismatch refused. |
| EX08 | Matrix-vector pipeline | A=[[4,1],[2,3]], x=[1,2], b=[6,8]. Preserve row/column axes and dimensionless convention. |
| EX09 | Linear system and residual | Solve A from EX08 against b; x=[1,2]; norm(Ax−b)≤1e−10 for this fixture. Singular [[1,2],[2,4]] fails explicitly. |
| EX10 | Numerical integration | Trapezoidal integral of f(t)=2t+1 on [0,3] using any admitted grid covering endpoints gives 12. Units product explicit. |
| EX11 | ODE trajectory and comparison | dy/dt=−0.5y, y(0)=2, t=[0,1,2,3,4]; y(4)=2e^-2≈0.2706705664732254. Qualified tolerance atol=1e−8, rtol=1e−6 with solver settings tighter than comparator. Zero decay gives constant. |
| EX12 | Descriptive statistics | x=[1,2,3,4], mean=2.5, sample variance=5/3, population variance=1.25. ddof explicit; empty input fails. |
| EX13 | Seeded sample pipeline | Seed=42, fixed generator/seed derivation, normal draw 32 values. Same resolved stream and digest across workers and retries under same environment; distinct node identities use distinct seed descriptors. No distributional claim from one draw. |
| EX14 | Regression calibration | x=[0,1,2,3], y=[1,3,5,7], intercept=1, slope=2, residual norm≤1e−10. Constant x fails rank check. |
| EX15 | Signal analysis | N=64, fs=64 Hz, x[n]=3cos(2π·5n/64); peak at 5 Hz, one-sided amplitude 3. Compare direct DFT, DC/Nyquist and Parseval. |
| EX16 | Branch failure and diagnostics | EX03 plus a well-typed singular linear-solve branch (runtime scientific failure) and descendant; independent output 13 remains, invalid branch failed, required descendant blocked. When both selected, overall partial_failed; never reports failed result as zero. |
| EX17 | Revision and incremental cache | Cold EX03, identical warm run, layout move, then x+3→x+4 branch edit. New result 14, unchanged source and other branch reusable, changed branch and merge execute. Inspect lineage and compare to no-cache replay. |
| EX18 | Persistent resume and evidence | Editable bounded multi-step graph with enough work to demonstrate interruption and explicit resume of the same plan; output equals clean run. Deterministic interruption barriers belong to the separate test harness. Prior interrupted attempt retained; corrupt archive refused; offline verify then explicit fresh replay. |

Additional fixtures ensure every registered operation is covered: histogram edges/counts, array reshape/cast, table projection, null handling, plot/chart generation, file import/export and supported diagnostic assertions. No unsupported capability counts toward the 18. Cancellation/timeout/crash fixtures may require test-specific operation registry in isolated test environment; never expose test sleep/crash operations in production palette as a security loophole.

### 7.1 Graph and scheduler reference oracles

- Exhaustive directed simple graphs on four labeled vertices with 12 possible nonself edges: 2^12=4096 graphs; exactly 543 DAGs. Confirm count by independent brute-force permutations or DFS; do not hardcode acceptance by count only. For each admitted graph check every edge producer precedes consumer; reject cycles and validate witness. Port multiedges tested separately. The independent enumeration here is a design reference, not an implementation test.
- Critical path diamond `s→a,b→m`, d(s)=2, d(a)=3, d(b)=5, d(m)=1: weighted longest path 8, total work 11; with two equal workers ideal lower bound max(8,11/2)=8. No guarantee measured time equals 8; scheduler overhead and resource constraints ignored by estimate. Selecting `a` closure contains s,a only. Selecting m closure contains all four; multiple selected ports on m do not duplicate node execution.
- Multiport regression: A produces p,q; B consumes both. A→B has two port edges, node-level indegree one. On a successful no-retry run A completes once and publishes both; B dispatches once. If either missing, B blocked and A not succeeded. Exhaustive event reducer tests validate no transition after terminal state without explicit new run/resume attempt.
- Independent sequential executor and direct pure function composition are baseline; compare to parallel scheduler with randomly generated acyclic graphs and exact small integer operations avoiding overflow. Record RNG seed and generated graph upon failure. Mutate reference or deliberately remove an edge to demonstrate test detects semantic discrepancy. No simulated concurrent result counted as actual process test.

### 7.2 Mathematical and metadata oracles

Use direct arithmetic/rational references for EX01–10 and EX12–14. For linear solve test independently computed residual and expected vector; residual alone insufficient for ill-conditioned solution. For ODE use analytic closed form, inspect each declared time and numerical solver warnings. For FFT direct DFT `X[k]=sum_n x[n] exp(-2πikn/N)` for small arrays; one-sided amplitude |X[k]|/N at DC/Nyquist and 2|X[k]|/N interior for real signal and even N; for odd N there is no Nyquist singleton. Parseval under this convention uses full unnormalized DFT: sum_n |x[n]|²=(1/N)sum_k |X[k]|². EX15 energy 288. Do not equate one-sided amplitude sum of squares with raw signal energy without proper weights. Unit tests check explicit conversion and type mismatch, including physically compatible dimension but semantically different quantity kind. Exact ints and categorical values stay exact; compare floats with specified tolerances and explicit reference side. Nonfinite numeric artifacts rejected in core unless explicit mask/classification support actually implemented and qualified.

### 7.3 Adversarial fixture families

1. Invalid graph: cycle, disconnected cycle, self-edge, missing endpoint, duplicate ID, multi-driver, type/units/shape/axes, missing required input, incompatible version, malformed JSON, unknown operation and resource estimate overflow.
2. Artifact integrity: tamper bytes, wrong metadata, truncated array header, object dtype, oversized shape, malformed Arrow/CSV, image decompression, cross-platform paths, ZIP collisions/traversal and expansion.
3. Run state: failure propagation, target closure, multiport atomic publication, duplicate messages, transient retry, no retry scientific failure, two deterministic cancellation orderings and timeout.
4. Persistence: two controllers, stale revision, disk write error, process crash at staged/committed boundaries, interrupted resume, duplicate terminal event, backup and tamper; preserve prior success.
5. Cache: layout-neutral, parameter/input/version/seed/metadata/environment invalidation, verified same-output downstream reuse, corrupt hit quarantine, no-cache replay, failed partial entry exclusion and legitimate concurrent misses.
6. Browser: cross-origin, wrong host, write token, untrusted labels/logs/imported HTML inert, file size, no external traffic, keyboard editor, draft conflict and real run progress.
7. Numerical: singular system, ill-conditioned matrix, overflow, inconsistent units/axis, irregular samples, invalid variance ddof, constant regression predictor, missing values, finite comparison and tolerance edges.
8. Reproducibility: changed source/seed/env, exact versus semantic comparison, failed attempt retained, bundle verify without run, fresh replay with no-cache, missing capability, actual evidence citations and screenshot provenance.

## 8. Benchmark and release evidence plan

Performance is an empirical engineering objective, not permission to weaken typed or scientific semantics. Benchmarks must run actual code and check equivalence against reference before measuring. Warmups and at least three measured repetitions per workload; preserve raw elapsed vectors, median/spread, success/failure counts, environment, CPU, OS, Python/dependencies, workers, numerical thread settings, graph and artifact sizes, source SHA and command. Record parent/child memory scope; RSS peak preferred where measurable, tracemalloc only Python allocations. No claimed universal performance targets. Suggested small CPU reference envelope is 4 logical cores and 8 GiB RAM; hosted runner results labeled hosted, not extrapolated to that machine.

| Workload | Proposed scale and method | Mandatory baseline / evidence |
|---|---|---|
| W1 Compile | 1,000 nodes, up to 5,000 edges, deterministic layered DAG | Independent order and closure, compile time and memory, exact graph hash. |
| W2 Chain overhead | 200 lightweight scalar operations | Direct sequential composition, one/two/four workers; separate scheduling/IPC/store from useful work. Parallel may lose. |
| W3 Wide CPU graph | 32 independent bounded numerical branches + reduce | Sequential and bounded parallel same outputs, same numerical threads and actual workers; record CPU and wall time. |
| W4 Typed artifact pipeline | 100,000 rows, 8 numeric/nullable columns with int64 IDs | Independent Arrow/NumPy reference, source/output hashes, storage and serialization cost. |
| W5 Incremental replay | 100-node branched DAG; cold, warm, one branch edit, layout-only edit, no-cache | Compare exact typed results and observed execution/cache counts, no misleading speedup comparing different work. |
| W6 Scientific graph | Matrix solve (e.g. 64×64 well-conditioned), FFT (4096 samples), ODE (200 samples) and report | Direct independent calculations and tolerances, solver/settings/units; node compute versus orchestration. |
| W7 Recovery | 64 logical tasks; crash after known committed subset | Same final result as uninterrupted run, verify attempt count, time to recover and resume, orphan/reference correctness. |
| W8 Evidence export | 100-node run with bounded numeric artifacts and static figures | Verify/replay in fresh root, archive size, export/verify time and exact manifest hashes; no-cache replay separately. |

Qualify all resource bounds by execution; if a suggested workload exceeds practical CI capacity, adjust via explicit measured decision, preserve original target and reason, never silently change acceptance semantics. Benchmarks scoped to one suitable environment during F4; full native qualification matrix only F5 and L5 unless explicitly authorized. Keep benchmark source and final qualification source distinct if changed. Report real regressions and skipped optional capabilities.

## 9. Development and qualification discipline

### 9.1 Execution sequence

- Inspect actual repository, current branch, instructions, prior implementations and CI. If target absent, bootstrap only within user-authorized target and inspect again; do not claim created unless tool confirms. Preserve legitimate history and verified features. Select dedicated implementation branch, do not modify main until explicit approval.
- Execute A1→F5 in dependency order, core-code-first. Use mature libraries rather than unqualified reinvention. Implement actual behavior, fixtures, docs and evidence per package. Commit coherent increments with expected parent/ref protection. Do not overwrite unrelated work. If connector cannot run local tools, use scoped CI where justified and preserve limitations; never invent successful executions.
- Run scope-specific checks after each coherent increment, repair failures based on logs, no repeated expensive native matrix during early development. At F5 freeze exact source and run full 4-cell native matrix. A later source/test/workflow change invalidates corresponding qualification; docs-only descendants may refer to exact tested SHA with verified tree diff. Main merge and release tags require explicit approval; regular merge to preserve development history when authorized.
- Read and follow relevant available skills. Recommended Trillion Protocol, UCS-Pro R7, Trillion Developer++, Algorithm Foundry, Cognitive Expansion Operator, OmO Controller, Aether Synthesis, Adversarial Reviewer, Assurance Kernel. Verify actual availability and report what was used; no fictitious agent invocation, formal proof or independent review. Apply independent mathematical oracles and adversarial state checks. If executable capability unavailable, document blocker and continue unrelated safe work.
- Keep checkpoint and ledger current. Do not silently downgrade hard requirements, label unverified criteria complete, conflate green CI with full coverage or use a mock as production functionality. Preserve negative results and failed CI history. Stop only when all executable dependency-ready work has been performed or current tool/session limit is genuinely reached; return durable checkpoint, exact next task and evidence of unresolved work. G–L remain OPEN after F5 pending approval.

### 9.2 Required repository deliverables

- Installable source-layout package, constraints/lock approach, generated schemas, shared SDK/CLI/browser and reviewed operation registry.
- Real typed graph compiler, sequential oracle, bounded local scheduler, durable revision/run/attempt/event store, immutable artifacts, cache and replay; 18 editable workflows plus node-specific fixtures.
- Unit, integration, differential, property, adversarial and native browser tests, test logs and actual artifacts; native clean-wheel qualification on Windows/Ubuntu Python 3.11/3.12.
- `README.md` graphical scientific outputs and actual UI screenshots, architecture/flow diagrams, install/use walkthrough, limitations; `LICENSE`, `THIRD_PARTY_NOTICES.md`, dependency/asset inventory and source rights notes.
- `docs/MASTER_HANDOFF.md` full original v1.0; `docs/ADVANCED_ROADMAP.md` complete G–L (or exact reference within master), `docs/ARCHITECTURE.md`, `docs/CONTRACTS.md`, `docs/NODES.md`, `docs/SECURITY.md`, `docs/WORKBENCH.md`, `docs/REQUIREMENTS.md`, `docs/QUALIFICATION_REPORT.md`, release notes and `CHECKPOINT.md`.
- `docs/evidence/` benchmark raw data, expected fixture references, relevant hashes, observed CI IDs and per-platform command/environment/test/artifact manifests; preserve retention limitations. Do not assert binary artifacts independently inspected if connector only returned metadata.

### 9.3 Requirement and checkpoint templates

Initialize all 60 package rows as OPEN. Granular clause-level entries recommended, with package state determined by all hard clauses. Allowed states: OPEN, IMPLEMENTED_UNVERIFIED, VERIFIED, BLOCKED, USER_ACCEPTED_DEVIATION. User acceptance must be explicit and recorded, never inferred from impatience or green CI.

```markdown
| Package | Clause | Depends | Implementation path | Test / command | Exact tested SHA | Environment / run ID | Result / artifact hash | State | Open limitation |
| A1 | Clean installed-wheel import | — | ... | ... | ... | ... | ... | OPEN | ... |
```

Checkpoint fields: date; repository/branch and expected head; main baseline; actual commit history; governing specification hash; completed packages and evidence links; exact tested source and observed CI status; negative results; known limitations and trust decisions; unverified hard clauses; next dependency-ready package and concrete command; advanced roadmap state; no merge/tag unless authorized. A new session must inspect actual branch and reconcile before continuing. Never refer only to ephemeral chat context. Keep project fixtures and historical evidence in Git or durable referenced artifacts; do not claim data retention beyond artifact expiry.

### 9.4 Suggested AGENTS.md

```markdown
# AetherWorkflow engineering contract
- Governing authority: docs/MASTER_HANDOFF.md, A–F first, G–L only on explicit approval.
- Keep core independent of every other Aether repository; no mandatory cloud, GPU, Node runtime or remote service.
- One strict typed graph compiler and execution service for SDK/CLI/browser. Static DAG, registered operations only in initial release.
- No eval, exec, pickle, shell, graph-provided imports or remote fetching. Imported graph/bundle inert. Browser loopback, strict token/origin/Host and CSP.
- Preserve units, dtype, shape, axes, null semantics, stable node/port IDs, immutable inputs and revisions. No hidden conversions.
- Commit outputs atomically, distinguish logical node from attempt, fence stale completions, preserve failure/blocked/cancelled/interrupted evidence. No exactly-once claim.
- Cache only qualified pure/seeded complete outputs with semantic keys. Verify artifact hashes and metadata on read. No-cache replay is new execution.
- Use scoped CI during development; full native qualification at F5/L5 only. Fix real bugs; no fabricated evidence or mock-only functionality.
- Record checkpoint, requirement and evidence ledger per coherent increment; no main merge/tag without explicit approval.
```

### 9.5 Suggested CLAUDE.md

```markdown
# Implementation guidance
Read AGENTS.md and docs/MASTER_HANDOFF.md. Recover current branch and checkpoint from Git, not chat memory. Inspect existing functionality and actual CI. Implement first unresolved dependency-ready package in order. Prefer small verified changes, mature libraries, independent oracles, explicit failure semantics and real native tests. Review graph/compiler/worker/store boundaries before changes. Do not execute imported content, introduce ecosystem dependencies, or modify other repositories. Preserve scientific metadata, deterministic seeds, state history and artifact integrity. Update evidence and checkpoint with exact tested SHA and actual results. Do not claim a package verified without clause-level evidence. Do not merge, tag or implement advanced roadmap without authorization.
```

## 10. Starting prompt for a fresh implementation session

Execute the attached AetherWorkflow Master Implementation Handoff v1.0 end to end.

Activate Trillion Protocol.

Use @UCS-Pro R7, @Trillion Developer++, @Algorithm Foundry, @Cognitive Expansion Operator v2.0, @OmO Controller, @Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository: https://github.com/SaridakisStamatisChristos/AetherWorkflow

Inspect the actual repository, current branch, existing code, instructions and CI. Implement Campaigns A–F in full, covering all 30 subcampaigns A1–F5 in their specified dependency order. Follow our core-code-first philosophy. Reuse mature computational libraries, particularly NetworkX, Pydantic, NumPy/SciPy, PyArrow, Pint and SQLite; use a locally bundled qualified graph editor.

Deliver a genuinely usable, local-first, offline, CPU-capable visual scientific workflow workstation with native Windows and Ubuntu compatibility, Python SDK, CLI, editable typed DAGs, deterministic compilation, real bounded parallel CPU execution, content-addressed artifacts, semantic caching, incremental recomputation, cancellation, crash recovery, lineage, comparisons and portable reproducible research bundles.

Preserve exact port types, units, shapes, axes, missingness, immutable graph/input identity, logical node versus attempt distinction, stable seeded execution, atomic output publication, failure propagation and complete scientific provenance. Never silently convert, substitute, discard or count failed/retried/cached nodes as new successful executions. Imported workflows and bundles must be inert; only registered reviewed operations in A–F. No arbitrary code execution or mandatory remote services, GPU or other Aether repositories. No claim of OS sandboxing or exactly-once execution.

Work autonomously. Implement missing functionality, not merely tests. Execute scoped CI during development, repair real failures, commit verified increments and maintain durable checkpoints. Execute full native release qualification at F5. Verify all 30 mandatory subcampaigns individually and provide the complete requirement and evidence register. Include a graphical README using actual scientific outputs and screenshots, architecture diagrams, a suitable license, third-party notices, reproducible examples and benchmark evidence. Preserve complete specification and all 30 advanced G–L subcampaigns. Do not start G–L, merge to main or create release tag without explicit approval. Do not return prematurely while executable work remains. Never claim unavailable plugin execution or unobserved evidence.

## 11. Design status

This handoff is a proposal, not repository inspection, implementation or qualification. All A1–L5 remain OPEN. The chosen dependency architecture, resource bounds, initial scientific node catalog, static DAG boundary, content-addressing design, trust policy and advanced sequencing are author-selected design defaults requiring implementation validation. No target repository was created or modified. Library capabilities were checked against public documentation listed in §2; exact compatible versions, platform behavior and license obligations remain to be established during A1/F3/F4/F5. Structural dependency and selected reference calculations are checked in the authoring environment; they do not prove any future implementation correct.
