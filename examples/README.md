# Editable reference workflows

The installed package includes 18 local reference graphs in `aetherworkflow.gallery`.
Open any in the browser gallery, or use Python:

```python
from aetherworkflow.service import Workspace
from aetherworkflow.gallery import build
from aetherworkflow.planner import Settings
ws=Workspace.open("my-project")
workflow, layout=build("EX01",ws.store)
revision=ws.save(workflow,layout)
plan=ws.compile(revision.id,settings=Settings(cache="off"),root_seed=2026)
run=ws.run(plan)
print(run.status,ws.read(run.output("D","value")))
```

All input data are synthetic. EX05 preserves exact CSV bytes; opening it registers the input artifact but does not execute. EX14 intentionally fails validation. EX15 requires changing a parameter and running again. EX16 is a real cancellation and recovery exercise, and EX17 is a ZIP export, verify and no-cache replay exercise. EX09 uses root seed 2026. See the master specification for mathematical references and scientific restrictions.
