"""Offline capability inventory; no startup acquisition or subprocesses."""
import importlib.metadata as md
import hashlib
import platform
import sys
import sqlite3
import os
from pathlib import Path

REQUIRED = ("pydantic", "networkx", "numpy", "scipy", "pyarrow", "pint", "pillow", "matplotlib")

def diagnostic(value: str) -> str:
    if type(value) is not str or len(value.encode("utf-8")) > 65536:
        raise ValueError("diagnostic input must be bounded UTF-8 text")
    return value

def operation_inventory():
    try:
        from .registry import inventory
        return inventory()
    except ImportError:
        pass
    return [{"id": "diagnostic.identity", "version": "1", "implementation_fingerprint": hashlib.sha256(diagnostic.__code__.co_code).hexdigest(), "input": "text", "output": "text"}]

def doctor(root=None):
    versions = {}
    for package in (*REQUIRED, "playwright"):
        try:
            versions[package] = md.version(package)
        except md.PackageNotFoundError:
            versions[package] = None
    project=None
    if root is not None:
        requested=Path(root).absolute();parent=requested
        while not parent.exists() and parent.parent!=parent:parent=parent.parent
        project={"requested":str(requested),"exists":requested.exists(),"existing_ancestor":str(parent),"write_access_observed":os.access(parent,os.W_OK),"note":"permission probe only; actual write may still fail"}
    return {"project":project,"limits":{"nodes":1000,"port_edges":5000,"workers":4,"attempts_per_run":1000,"artifact_bytes":64*1024*1024,"raw_input_bytes":32*1024*1024,"project_artifact_bytes":1024**3,"numeric_elements":1000000,"timeout_seconds":120},"python": platform.python_version(), "platform": platform.platform(),
            "sqlite": sqlite3.sqlite_version, "dependencies": versions,
            "required_available": all(versions[p] is not None for p in REQUIRED),
            "supported_python": sys.version_info[:2] in ((3, 11), (3, 12)),
            "network_required_at_runtime": False, "operations": operation_inventory()}
