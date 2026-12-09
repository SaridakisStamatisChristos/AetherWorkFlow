from typing import Annotated, Literal, Any
from math import prod
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .canonical import canonical, digest

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")]
OperationID = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){1,5}$", max_length=96)]
Hash = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Kind = Literal["scalar", "array", "table", "diagnostic", "image", "text", "raw"]
DType = Literal["int64", "float64", "bool", "utf8", "arrow", "json", "png", "bytes"]

class Contract(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, allow_inf_nan=False)
    def document(self):
        return self.model_dump(mode="json",by_alias=True)

class Axis(Contract):
    name: Identifier
    unit: str = Field(default="1", max_length=64)
    labels: list[int | float | str] | None = Field(default=None, max_length=100000)
    @model_validator(mode="after")
    def valid(self):
        canonical(self.document())
        if self.labels is not None and len({canonical(x) for x in self.labels}) != len(self.labels):
            raise ValueError("duplicate axis coordinates")
        return self

class Schema(Contract):
    kind: Kind
    dtype: DType
    shape: list[int] = Field(default_factory=list, max_length=2)
    unit: str = Field(default="1", min_length=1, max_length=64)
    quantity_kind: str = Field(default="dimensionless", min_length=1, max_length=64)
    axes: list[Axis] = Field(default_factory=list, max_length=2)
    null_policy: Literal["forbid", "explicit"] = "forbid"
    conventions: dict[str, Any] = Field(default_factory=dict)
    @model_validator(mode="after")
    def valid(self):
        allowed = {"scalar":{"int64","float64","bool"}, "array":{"int64","float64","bool"}, "table":{"arrow"}, "diagnostic":{"json"}, "image":{"png"}, "text":{"utf8"}, "raw":{"bytes"}}
        if self.dtype not in allowed[self.kind]:
            raise ValueError("dtype incompatible with kind")
        if any(n < 0 or n > 1_000_000 for n in self.shape) or prod(self.shape) > 1_000_000:
            raise ValueError("shape limit")
        if self.kind == "array" and not self.shape:
            raise ValueError("array rank must be 1 or 2")
        if self.kind != "array" and self.shape:
            raise ValueError("shape reserved for arrays")
        if self.axes and len(self.axes) != len(self.shape):
            raise ValueError("axis rank mismatch")
        if len({a.name for a in self.axes}) != len(self.axes):
            raise ValueError("duplicate axis names")
        for a, n in zip(self.axes, self.shape):
            if a.labels is not None and len(a.labels) != n:
                raise ValueError("axis length mismatch")
        if self.kind in ("scalar","array") and self.null_policy != "forbid":
            raise ValueError("numeric masks unsupported")
        canonical(self.document())
        return self

class PortSpec(Contract):
    name: Identifier
    schema_: Schema = Field(alias="schema", serialization_alias="schema")
    optional: bool = False
    def document(self):
        return self.model_dump(mode="json", by_alias=True)

class ArtifactRef(Contract):
    digest: Hash
    semantic_digest: Hash
    size: int = Field(ge=0, le=64*1024*1024)
    schema_: Schema = Field(alias="schema", serialization_alias="schema")
    format: Literal["json","npy","arrow-ipc","png","utf8","raw"]
    def document(self):
        return self.model_dump(mode="json", by_alias=True)
    @model_validator(mode="after")
    def valid(self):
        body = self.document()
        claimed = body.pop("semantic_digest")
        if digest(body) != claimed:
            raise ValueError("semantic reference digest mismatch")
        return self

class Node(Contract):
    id: Identifier
    operation_id: OperationID
    version: Literal["1"] = "1"
    parameters: dict[str, Any] = Field(default_factory=dict)
    @model_validator(mode="after")
    def valid(self):
        canonical(self.parameters)
        return self

class Edge(Contract):
    from_node: Identifier
    from_port: Identifier
    to_node: Identifier
    to_port: Identifier

class OutputRef(Contract):
    node: Identifier
    port: Identifier

class Workflow(Contract):
    schema_version: Literal[1] = 1
    graph_id: Identifier = "workflow"
    nodes: list[Node] = Field(max_length=1000)
    edges: list[Edge] = Field(default_factory=list, max_length=5000)
    targets: list[OutputRef] = Field(default_factory=list, max_length=1000)
    metadata: dict[str, Any] = Field(default_factory=dict)
    @field_validator("schema_version", mode="before")
    @classmethod
    def strict_version(cls, value):
        if type(value) is not int:
            raise ValueError("schema version must be integer")
        return value
    @model_validator(mode="after")
    def valid(self):
        if len({n.id for n in self.nodes}) != len(self.nodes):
            raise ValueError("duplicate node ID")
        canonical(self.document())
        return self
    def semantic_document(self):
        d = self.document()
        d.pop("metadata")
        d["nodes"].sort(key=lambda n:n["id"])
        d["edges"].sort(key=lambda e:(e["from_node"],e["from_port"],e["to_node"],e["to_port"]))
        d["targets"].sort(key=lambda t:(t["node"],t["port"]))
        return d
    @property
    def semantic_digest(self):
        return digest(self.semantic_document())

class Viewport(Contract):
    x: float = Field(ge=-1e9, le=1e9)
    y: float = Field(ge=-1e9, le=1e9)
    w: float = Field(ge=1, le=1e9)
    h: float = Field(ge=1, le=1e9)

class Layout(Contract):
    viewport: Viewport | None = None
    collapsed_groups: list[Identifier] | None = Field(default=None,max_length=1000)
    node_positions: dict[Identifier, list[float]] = Field(default_factory=dict, max_length=1000)
    @model_validator(mode="after")
    def valid(self):
        if any(len(p)!=2 for p in self.node_positions.values()):
            raise ValueError("position must have two coordinates")
        if self.collapsed_groups is not None and len(set(self.collapsed_groups))!=len(self.collapsed_groups):
            raise ValueError("duplicate collapsed group")
        canonical(self.document())
        return self
    def document(self):
        # Omit absent additions to preserve historical layout identities.
        return self.model_dump(mode="json",by_alias=True,exclude_none=True)


def schema_equal(a,b):
    return canonical(a.document())==canonical(b.document())
