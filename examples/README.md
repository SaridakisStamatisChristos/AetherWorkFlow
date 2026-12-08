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
plan=ws.compile(revision.id,settings=Settings(cache="off"),root_seed=42)
run=ws.run(plan)
print(run.status,ws.read(run.output("D","value")))
```

All input data are synthetic. EX05 preserves exact CSV bytes; opening it registers the input artifact but does not execute. EX16 intentionally has a singular matrix branch and a blocked descendant. EX17 requires changing the three literal to four and running again. EX18 is a real interruption, recovery, ZIP export, verify and no-cache replay exercise. EX13 uses root seed 42. The master §7 specifies each fixture and its independent reference. See the master specification for mathematical references and scientific restrictions.
