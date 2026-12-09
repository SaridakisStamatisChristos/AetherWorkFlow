"""Frozen semantic plans. Compilation is validation, never node execution."""
from dataclasses import dataclass
import importlib.metadata as md
from pathlib import Path
import math
import platform
import sys
from typing import Literal
from pydantic import Field
from .canonical import canonical,loads,digest,sha
from .contracts import Contract,Workflow
from .graph import GraphIndex
from .artifacts import MAX_ARTIFACT
from .store import QUOTA,IntegrityError

class Settings(Contract):
    workers: int=Field(default=2,ge=1,le=4)
    numerical_threads: int=Field(default=1,ge=1,le=4)
    timeout: float=Field(default=120.0,gt=0,le=120)
    cancellation_grace: float=Field(default=5.0,ge=0,le=5)
    attempt_cap: int=Field(default=1000,ge=1,le=1000)
    retries: int=Field(default=0,ge=0,le=2)
    fail_fast: bool=False
    cache: Literal["on","off","repair"]="on"

def environment():
    packages={}
    for d in md.distributions():
        name=d.metadata.get("Name")
        if name:
            packages[name.lower().replace("_","-")]=d.version
    sources={p.name:sha(p.read_bytes()) for p in sorted(Path(__file__).parent.glob("*.py"))}
    return {"python":sys.version,"implementation":platform.python_implementation(),"system":platform.system(),
            "release":platform.release(),"machine":platform.machine(),"packages":packages,"source_files":sources}

def critical_path(order,predecessors,durations,workers):
    if type(workers) is not int or workers<1:
        raise ValueError("invalid worker estimate")
    lengths={}
    for n in order:
        d=durations[n]
        if type(d) not in (int,float) or not math.isfinite(d) or d<0:
            raise ValueError("invalid duration estimate")
        lengths[n]=d+max((lengths[p] for p in predecessors[n] if p in lengths),default=0)
    longest=max(lengths.values(),default=0)
    work=sum(durations[n] for n in order)
    return {"critical_path_seconds":longest,"work_seconds":work,"work_per_worker_seconds":work/workers,
            "lower_bound_seconds":max(longest,work/workers),"basis":"declared estimates, not measured wall time"}

def _estimate(schema):
    if schema is None:
        return MAX_ARTIFACT
    if schema.kind=="array":
        return math.prod(schema.shape)*(1 if schema.dtype=="bool" else 8)+1024
    if schema.kind=="scalar":
        return 64
    if schema.kind=="text":
        return 4*65536
    if schema.kind=="diagnostic":
        return 2*1024*1024
    return MAX_ARTIFACT

@dataclass(frozen=True)
class Plan:
    _bytes: bytes
    @classmethod
    def from_document(cls,doc):
        if set(doc)!={"id","revision","body"} or digest(doc["body"])!=doc["id"]:
            raise IntegrityError("plan digest mismatch")
        if type(doc["body"].get("schema_version")) is not int or doc["body"]["schema_version"]!=1:
            raise ValueError("unsupported plan schema version")
        if doc["revision"] is not None and (type(doc["revision"]) is not str or len(doc["revision"])!=32 or any(c not in "0123456789abcdef" for c in doc["revision"])):
            raise ValueError("invalid revision identity")
        return cls(canonical(doc))
    def document(self):
        return loads(self._bytes)
    @property
    def id(self):return self.document()["id"]
    @property
    def revision(self):return self.document()["revision"]
    @property
    def body(self):return self.document()["body"]
    @property
    def order(self):return tuple(self.body["selection"]["order"])
    @property
    def targets(self):return self.body["selection"]["targets"]

def compile_workflow(wf,targets=None,*,store=None,revision=None,settings=None,root_seed=None):
    settings=Settings() if settings is None else Settings.model_validate(settings.document() if isinstance(settings,Settings) else settings)
    if root_seed is not None and (type(root_seed) is not int or not 0<=root_seed<2**128):
        raise ValueError("root seed must be an unsigned 128-bit integer")
    index=GraphIndex(wf)
    selection=index.select(targets)
    if len(selection.order)>settings.attempt_cap:
        raise ValueError("attempt cap smaller than logical closure")
    env=environment()
    operations={}
    resolved={}
    external={}
    estimates={}
    durations={}
    output_schemas={}
    for n in selection.order:
        spec,p=index.specs[n],index.params[n]
        if spec.seed_policy=="required" and root_seed is None:
            raise ValueError("root seed required for "+n)
        if spec.id not in operations:
            operations[spec.id]={"version":spec.version,"fingerprint":spec.implementation_fingerprint,"seed_policy":spec.seed_policy,"pure":spec.pure}
        resolved[n]=p.document()
        durations[n]=spec.estimate_seconds
        output_schemas[n]={port.name:(s.document() if (s:=index.output_schemas.get((n,port.name))) is not None else None) for port in spec.outputs}
        if spec.id=="artifact.source":
            if store is None:
                raise ValueError("artifact source requires explicit project store")
            ref=p.ref
            if store.ref(ref.semantic_digest)!=ref:
                raise IntegrityError("source reference mismatch")
            store.read(ref)
            external[n]={"artifact":ref.document()}
            estimates[n]=ref.size
        else:
            estimates[n]=sum(_estimate(index.output_schemas.get((n,port.name))) for port in spec.outputs)
    quota=store.quota if store is not None else QUOTA
    if sum(estimates.values())>quota:
        raise ValueError("conservative aggregate artifact estimate exceeds project quota")
    body={"schema_version":1,"graph":index.workflow.semantic_document(),"graph_digest":index.workflow.semantic_digest,
          "selection":selection.document(),"settings":settings.document(),"root_seed":root_seed,
          "operations":operations,"resolved_parameters":resolved,"external_inputs":external,"output_schemas":output_schemas,
          "environment":env,"environment_fingerprint":digest(env),"artifact_quota":quota,
          "estimates":{"artifact_bytes":estimates,"total_artifact_bytes":sum(estimates.values()),**critical_path(selection.order,index.predecessors,durations,settings.workers)}}
    return Plan.from_document({"id":digest(body),"revision":revision,"body":body})

def compile_revision(store,revision,targets=None,*,settings=None,root_seed=None):
    r=store.revision(revision)
    return compile_workflow(r["workflow"],targets,store=store,revision=revision,settings=settings,root_seed=root_seed)

def verify_plan(store,plan):
    doc=plan.document()
    plan=Plan.from_document(doc)
    if plan.revision is None:
        raise ValueError("execution requires a saved revision")
    current=compile_revision(store,plan.revision,plan.targets,settings=plan.body["settings"],root_seed=plan.body["root_seed"])
    if current.document()!=doc:
        raise IntegrityError("frozen plan differs from current verified revision, registry or environment")
    return current
