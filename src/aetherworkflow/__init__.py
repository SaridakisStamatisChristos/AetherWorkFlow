from .capabilities import doctor, diagnostic
__version__ = "0.1.0"
__all__ = ["doctor","diagnostic","Workspace","Workflow","Node","Edge","OutputRef","Layout","Schema","ArtifactRef"]

def __getattr__(name):
    if name=="Workspace":
        from .service import Workspace
        return Workspace
    if name in {"Workflow","Node","Edge","OutputRef","Layout","Schema","ArtifactRef"}:
        from . import contracts
        return getattr(contracts,name)
    raise AttributeError(name)
