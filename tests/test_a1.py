import importlib.resources
import json
import pytest
from aetherworkflow import diagnostic, doctor
from aetherworkflow.cli import main

def test_diagnostic():
    assert diagnostic("Δ") == "Δ"
    with pytest.raises(ValueError):
        diagnostic(12)

def test_doctor(capsys):
    assert main(["doctor"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["supported_python"]
    assert data["required_available"]
    assert not data["network_required_at_runtime"]
    assert "diagnostic.identity" in {op["id"] for op in data["operations"]}

def test_asset():
    assert importlib.resources.files("aetherworkflow").joinpath("static/index.html").is_file()
