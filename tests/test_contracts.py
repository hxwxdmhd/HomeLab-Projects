"""Dependency-free checks for the public JSON contract examples."""
from __future__ import annotations

import json
import re
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"

EXAMPLES = {
    "job.schema.json": "examples/job.json",
    "agent.schema.json": "examples/agent.json",
    "device.schema.json": "examples/device.json",
    "evidence.schema.json": "examples/evidence.json",
    "provider-capability.schema.json": "examples/provider-capability.json",
}

FORBIDDEN_FIELDS = {
    "token", "password", "cookie", "session", "sessionCookie",
    "apiKey", "privateKey", "endpoint", "hostname", "ipAddress", "localPath",
}


def validate(value, schema, location="$"):
    if "const" in schema:
        assert value == schema["const"], f"{location}: expected const {schema['const']!r}"
    if "enum" in schema:
        assert value in schema["enum"], f"{location}: value not in enum"
    kind = schema.get("type")
    if kind == "object":
        assert isinstance(value, dict), f"{location}: expected object"
        required = schema.get("required", [])
        assert set(required).issubset(value), f"{location}: missing {set(required) - set(value)}"
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            assert set(value).issubset(properties), f"{location}: unknown fields {set(value) - set(properties)}"
        for key, child in value.items():
            if key in properties:
                validate(child, properties[key], f"{location}.{key}")
            elif isinstance(schema.get("additionalProperties"), dict):
                validate(child, schema["additionalProperties"], f"{location}.{key}")
    elif kind == "array":
        assert isinstance(value, list), f"{location}: expected array"
        if schema.get("uniqueItems"):
            assert len(value) == len({json.dumps(x, sort_keys=True) for x in value}), f"{location}: duplicate items"
        if "items" in schema:
            for index, child in enumerate(value):
                validate(child, schema["items"], f"{location}[{index}]")
    elif kind == "string":
        assert isinstance(value, str), f"{location}: expected string"
        if "minLength" in schema:
            assert len(value) >= schema["minLength"], f"{location}: too short"
        if "maxLength" in schema:
            assert len(value) <= schema["maxLength"], f"{location}: too long"
        if "pattern" in schema:
            assert re.search(schema["pattern"], value), f"{location}: pattern mismatch"
        if schema.get("format") == "date-time":
            datetime.fromisoformat(value.replace("Z", "+00:00"))
    elif kind == "integer":
        assert type(value) is int, f"{location}: expected integer"
        if "minimum" in schema:
            assert value >= schema["minimum"], f"{location}: below minimum"
        if "maximum" in schema:
            assert value <= schema["maximum"], f"{location}: above maximum"
    elif kind == "number":
        assert type(value) in (int, float), f"{location}: expected number"
        if "minimum" in schema:
            assert value >= schema["minimum"], f"{location}: below minimum"
        if "maximum" in schema:
            assert value <= schema["maximum"], f"{location}: above maximum"
    elif kind == "boolean":
        assert type(value) is bool, f"{location}: expected boolean"


def property_names(schema):
    names = set(schema.get("properties", {}))
    for child in schema.get("properties", {}).values():
        if isinstance(child, dict):
            names |= property_names(child)
    if isinstance(schema.get("items"), dict):
        names |= property_names(schema["items"])
    if isinstance(schema.get("additionalProperties"), dict):
        names |= property_names(schema["additionalProperties"])
    return names


class ContractExamples(unittest.TestCase):
    def test_examples_match_their_schemas(self):
        for schema_name, example_path in EXAMPLES.items():
            with self.subTest(schema=schema_name):
                schema = json.loads((CONTRACTS / schema_name).read_text(encoding="utf-8"))
                example = json.loads((CONTRACTS / example_path).read_text(encoding="utf-8"))
                self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
                validate(example, schema)

    def test_contracts_do_not_model_secrets_or_machine_identity(self):
        for schema_name in EXAMPLES:
            with self.subTest(schema=schema_name):
                schema = json.loads((CONTRACTS / schema_name).read_text(encoding="utf-8"))
                self.assertTrue(schema.get("additionalProperties") is False)
                names = property_names(schema)
                self.assertTrue(names.isdisjoint(FORBIDDEN_FIELDS), names & FORBIDDEN_FIELDS)

    def test_worker_limit_is_capped_at_ten(self):
        schema = json.loads((CONTRACTS / "job.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["execution"]["properties"]["workerLimit"]["maximum"], 10)


if __name__ == "__main__":
    unittest.main()
