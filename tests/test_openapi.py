"""The committed Swagger file is valid and matches the code."""

import json
from pathlib import Path

import yaml
from openapi_spec_validator import validate

from scripts.export_openapi import build_spec

DOCS = Path(__file__).resolve().parent.parent / "docs"


def test_spec_is_valid_openapi():
    validate(build_spec())


def test_committed_files_are_up_to_date():
    spec = json.loads(json.dumps(build_spec()))  # normalise int status codes to strings, as in the files
    assert yaml.safe_load((DOCS / "openapi.yaml").read_text()) == spec, "Run: python -m scripts.export_openapi"
    assert json.loads((DOCS / "openapi.json").read_text()) == spec, "Run: python -m scripts.export_openapi"


def test_every_operation_is_documented():
    for path, methods in build_spec()["paths"].items():
        for method, op in methods.items():
            assert op.get("description"), f"{method.upper()} {path} has no description"
            ok = op["responses"]["200"]["content"]["application/json"]
            assert ok.get("example") is not None or ok.get("examples"), f"{method.upper()} {path} has no example"
