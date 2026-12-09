# SDK and CLI (foundation)

```python
from aetherworkflow import Workspace, Workflow, Node
ws = Workspace.open("research")
wf = Workflow(nodes=[Node(id="identity", operation_id="diagnostic.identity", parameters={"value":"hello"})])
revision = ws.save(wf)
assert ws.revision(revision.id).workflow == wf
assert ws.diagnostic_graph("hello")["value"] == "hello"
```

CLI: `aetherworkflow doctor`, `aetherworkflow operations --json`, `aetherworkflow validate examples/diagnostic.json`, `aetherworkflow --root research save examples/diagnostic.json`, `aetherworkflow --root research diagnostic hello --persist`, `aetherworkflow --root research artifact inspect SEMANTIC_DIGEST`, `aetherworkflow schemas`. JSON stdout, errors stderr, 0 success, 2 invalid input, 5 local integrity or environment failure. Graph save permits drafts; validate does not execute. Full graph planning/execution is not present at this increment.
