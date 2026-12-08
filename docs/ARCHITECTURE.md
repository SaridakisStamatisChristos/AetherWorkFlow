# Core architecture

```mermaid
flowchart LR
  SDK[SDK / CLI / browser] --> WS[Shared workspace service]
  WS --> V[Typed graph validator]
  R[Fixed operation registry] --> V
  V --> P[Deterministic target selection]
  WS --> DB[SQLite revisions and references]
  DB --> CAS[Content-addressed immutable bytes]
  P --> S[Bounded scheduler - Campaign C]
  S --> W[Reviewed operation worker - Campaign C]
  W --> CAS
```

Graph validation indexes port bindings and unique node-level predecessor/successor sets. A lexicographic min-heap Kahn traversal yields stable order, with conservative O((V+E) log V) time and O(V+E) adjacency storage. Cycles, including disconnected cycles, produce a real NetworkX witness. Target closure uses iterative ancestor traversal; unrelated missing inputs do not invalidate selected closure, but structural errors anywhere do. Output selection is by node and named port, not display label. Impact preview is reachability, not observed cache reuse. Plan budgets and execution are separate subsequent increments.
