import unittest
import base64
import json
import re
from unittest import mock

from src.api_doc_sync.model import (
    CanonicalApiModel,
    CANONICAL_ARTIFACT_FORMAT,
    CANONICAL_ARTIFACT_VERSION,
    MAX_CANONICAL_ARTIFACT_BYTES,
    MAX_CANONICAL_NESTING,
    HeaderFact,
    NOT_FOUND,
    OperationFact,
    ParameterFact,
    PathFact,
    RequestBodyFact,
    ResponseFact,
    SchemaFact,
    TagFact,
    deserialize_canonical_facts_artifact,
    deserialize_metadata,
    serialize_canonical_facts_artifact,
    serialize_metadata,
)


class CanonicalApiModelTests(unittest.TestCase):
    def test_missing_values_use_not_found(self):
        operation = OperationFact()

        self.assertEqual(operation.path, NOT_FOUND)
        self.assertEqual(operation.method, NOT_FOUND)
        self.assertEqual(operation.summary, NOT_FOUND)

        parameter = ParameterFact()
        self.assertEqual(parameter.name, NOT_FOUND)
        self.assertEqual(parameter.location, NOT_FOUND)
        self.assertEqual(parameter.schema, {"type": NOT_FOUND})

    def test_structured_model_round_trip(self):
        model = CanonicalApiModel(
            openapi_version="3.1.0",
            paths=(PathFact(path="/pets", summary="Pet operations"),),
            operations=(
                OperationFact(
                    path="/pets",
                    method="get",
                    summary="List pets",
                    tags=("Pets", "Read"),
                    parameters=(
                        ParameterFact(
                            name="limit",
                            location="query",
                            required=False,
                            schema={"type": "integer"},
                        ),
                        ParameterFact(
                            name="Authorization",
                            location="header",
                            required=True,
                            schema={"type": "string"},
                        ),
                    ),
                    request_body=RequestBodyFact(
                        required=True,
                        schemas=(
                            SchemaFact(
                                name="CreatePet",
                                media_type="application/json",
                                schema={
                                    "type": "object",
                                    "properties": {"name": {"type": "string"}},
                                },
                            ),
                        ),
                    ),
                    responses=(
                        ResponseFact(
                            status="200",
                            description=NOT_FOUND,
                            headers=(
                                HeaderFact(
                                    name="X-Rate-Limit",
                                    required=False,
                                    schema={"type": "integer"},
                                ),
                            ),
                            schemas=(
                                SchemaFact(
                                    name="Pet",
                                    media_type="application/json",
                                    schema={"type": "object"},
                                ),
                            ),
                        ),
                    ),
                ),
            ),
            schemas=(
                SchemaFact(
                    name="Pet",
                    schema={"type": "object", "properties": {}},
                ),
            ),
            missing_facts=("GET /pets: parameter schema",),
            tags=(TagFact(name="Pets", description="Pet endpoints"),),
        )

        restored = CanonicalApiModel.from_dict(model.to_dict())

        self.assertEqual(restored, model.normalized())
        self.assertEqual(restored.openapi_version, "3.1.0")
        self.assertEqual(restored.operations[0].method, "GET")
        self.assertEqual(restored.operations[0].summary, "List pets")
        self.assertEqual(restored.operations[0].responses[0].status, "200")
        self.assertEqual(restored.tags, model.tags)
        self.assertEqual(restored.missing_facts, model.missing_facts)
        self.assertEqual(restored.operations[0].tags, ("Pets", "Read"))

    def test_canonical_artifact_round_trip_is_versioned_and_allowlisted(self):
        model = CanonicalApiModel(
            openapi_version="3.1.0",
            paths=(PathFact(path="/health", summary="Health"),),
            operations=(
                OperationFact(
                    path="/health",
                    method="get",
                    responses=(
                        ResponseFact(status="200", description="OK"),
                    ),
                ),
            ),
        )

        artifact = serialize_canonical_facts_artifact(model)
        restored = deserialize_canonical_facts_artifact(artifact)
        payload = json.loads(artifact)

        self.assertEqual(restored, model.normalized())
        self.assertEqual(
            set(payload),
            {"artifact_format", "artifact_version", "model"},
        )
        self.assertEqual(payload["artifact_version"], 1)
        self.assertNotIn("servers", payload["model"])

    def test_canonical_artifact_rejects_unknown_fields_and_invalid_types(self):
        model = CanonicalApiModel(
            openapi_version="3.1.0",
            operations=(
                OperationFact(
                    path="/health",
                    method="GET",
                    parameters=(
                        ParameterFact(
                            name="limit",
                            location="query",
                            required=False,
                            schema={"type": "integer"},
                        ),
                    ),
                ),
            ),
        )
        payload = json.loads(serialize_canonical_facts_artifact(model))
        payload["model"]["operations"][0]["parameters"][0]["schema"][
            "x-private-payload"
        ] = "raw-response-sentinel"
        with self.assertRaisesRegex(ValueError, "schema field"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

        payload = json.loads(serialize_canonical_facts_artifact(model))
        payload["model"]["operations"][0]["parameters"][0]["required"] = "false"
        with self.assertRaisesRegex(ValueError, "parameter"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

        payload["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "envelope"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

    def test_canonical_artifact_rejects_unsupported_formats_and_versions(self):
        artifact = serialize_canonical_facts_artifact(
            CanonicalApiModel(openapi_version="3.1.0")
        )

        payload = json.loads(artifact)
        payload["artifact_format"] = CANONICAL_ARTIFACT_FORMAT + "-unknown"
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

        payload = json.loads(artifact)
        payload["artifact_version"] = CANONICAL_ARTIFACT_VERSION + 1
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

        payload = json.loads(artifact)
        payload["model"]["model_version"] += 1
        with self.assertRaisesRegex(ValueError, "model version"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

    def test_canonical_artifact_enforces_size_and_nesting_limits(self):
        schema: dict[str, object] = {"type": "string"}
        for _ in range(MAX_CANONICAL_NESTING + 1):
            schema = {"allOf": [schema]}
        model = CanonicalApiModel(
            schemas=(SchemaFact(name="Deep", schema=schema),),
        )
        with self.assertRaisesRegex(ValueError, "schema"):
            serialize_canonical_facts_artifact(model)

        bounded_model = CanonicalApiModel(openapi_version="3.1.0")
        with mock.patch(
            "src.api_doc_sync.model.MAX_CANONICAL_ARTIFACT_BYTES",
            1,
        ):
            with self.assertRaisesRegex(ValueError, "size limit"):
                serialize_canonical_facts_artifact(bounded_model)

    def test_canonical_artifact_decoder_enforces_size_limit(self):
        artifact = serialize_canonical_facts_artifact(
            CanonicalApiModel(openapi_version="3.1.0")
        ).encode("utf-8")
        with mock.patch(
            "src.api_doc_sync.model.MAX_CANONICAL_ARTIFACT_BYTES",
            len(artifact) - 1,
        ):
            with self.assertRaisesRegex(ValueError, "size limit"):
                deserialize_canonical_facts_artifact(artifact)

    def test_canonical_artifact_decoder_rejects_excessive_schema_nesting(self):
        payload = json.loads(
            serialize_canonical_facts_artifact(
                CanonicalApiModel(openapi_version="3.1.0")
            )
        )
        schema: dict[str, object] = {"type": "string"}
        for _ in range(MAX_CANONICAL_NESTING + 1):
            schema = {"allOf": [schema]}
        payload["model"]["schemas"] = [
            {
                "media_type": "application/json",
                "name": "Deep",
                "schema": schema,
            },
        ]
        payload["model"]["schema_count"] = 1

        with self.assertRaisesRegex(ValueError, "schema"):
            deserialize_canonical_facts_artifact(json.dumps(payload))

    def test_canonical_artifact_decoder_wraps_json_recursion_error(self):
        with mock.patch(
            "src.api_doc_sync.model.json.loads",
            side_effect=RecursionError,
        ):
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                deserialize_canonical_facts_artifact("{}")

    def test_canonical_artifact_decoder_rejects_excessive_json_nesting(self):
        deeply_nested_json = "[" * 20_000 + "0" + "]" * 20_000
        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            deserialize_canonical_facts_artifact(deeply_nested_json)

    def test_canonical_artifact_rejects_invalid_schema_keyword_types(self):
        artifact = serialize_canonical_facts_artifact(
            CanonicalApiModel(openapi_version="3.1.0")
        )
        invalid_schemas = (
            {"description": 42},
            {"type": ["string", 42]},
            {"deprecated": "false"},
            {"maxItems": 1.5},
            {"minimum": "zero"},
            {"enum": "string"},
        )

        for schema in invalid_schemas:
            with self.subTest(schema=schema):
                payload = json.loads(artifact)
                payload["model"]["schemas"] = [
                    {
                        "media_type": "application/json",
                        "name": "Invalid",
                        "schema": schema,
                    },
                ]
                payload["model"]["schema_count"] = 1
                with self.assertRaisesRegex(ValueError, "schema"):
                    deserialize_canonical_facts_artifact(
                        json.dumps(payload)
                    )

    def test_canonical_artifact_preserves_valid_schema_keyword_forms(self):
        model = CanonicalApiModel(
            openapi_version="3.1.0",
            schemas=(
                SchemaFact(
                    name="Compat",
                    schema={
                        "type": ["object", "null"],
                        "nullable": True,
                        "exclusiveMaximum": False,
                        "maximum": 10,
                        "required": ["name"],
                        "properties": {
                            "name": {"type": "string"},
                        },
                    },
                ),
            ),
        )

        restored = deserialize_canonical_facts_artifact(
            serialize_canonical_facts_artifact(model)
        )

        self.assertEqual(restored, model.normalized())

    def test_old_metadata_without_tags_remains_compatible(self):
        model = CanonicalApiModel.from_dict(
            {
                "model_version": 1,
                "openapi_version": "3.1.0",
                "paths": [],
                "operations": [{"path": "/health", "method": "GET"}],
                "schemas": [],
            }
        )

        self.assertEqual(model.tags, ())
        self.assertEqual(model.operations[0].tags, ())

    def test_metadata_round_trip(self):
        model = CanonicalApiModel(
            openapi_version="3.0.3",
            operations=(
                OperationFact(
                    path="/health",
                    method="GET",
                    summary=NOT_FOUND,
                    responses=(
                        ResponseFact(
                            status="200",
                            description="OK",
                        ),
                    ),
                ),
            ),
        )

        metadata = serialize_metadata(model)
        markdown = "# API\n\n" + metadata + "\n"
        restored = deserialize_metadata(markdown)

        self.assertIn("<!-- api-doc-sync-metadata:", metadata)
        self.assertTrue(metadata.endswith(" -->"))
        self.assertEqual(restored, model.normalized())

    def test_metadata_serialization_is_deterministic(self):
        model = CanonicalApiModel(
            openapi_version="3.1.0",
            operations=(
                OperationFact(
                    path="/b",
                    method="post",
                    parameters=(
                        ParameterFact(
                            name="z",
                            location="query",
                            schema={"type": "string"},
                        ),
                        ParameterFact(
                            name="a",
                            location="header",
                            schema={"type": "integer"},
                        ),
                    ),
                ),
                OperationFact(
                    path="/a",
                    method="get",
                ),
            ),
        )

        first = serialize_metadata(model)
        second = serialize_metadata(model)

        self.assertEqual(first, second)
        restored = deserialize_metadata(first)
        self.assertEqual(
            tuple(parameter.name for parameter in restored.operations[0].parameters),
            ("z", "a"),
        )

    def test_metadata_preserves_declared_schema_property_order(self):
        model = CanonicalApiModel(
            schemas=(
                SchemaFact(
                    name="Sample",
                    schema={
                        "type": "object",
                        "properties": {
                            "zField": {"type": "string"},
                            "aField": {"type": "integer"},
                        },
                    },
                ),
            ),
        )

        restored = deserialize_metadata(serialize_metadata(model))

        self.assertEqual(
            tuple(restored.schemas[0].schema["properties"]),
            ("zField", "aField"),
        )

    def test_nested_collections_have_stable_order(self):
        model = CanonicalApiModel(
            schemas=(
                SchemaFact(name="Zed", schema={"type": "object"}),
                SchemaFact(name="Alpha", schema={"type": "string"}),
            ),
            paths=(
                PathFact(path="/z", summary="Z"),
                PathFact(path="/a", summary="A"),
            ),
            operations=(
                OperationFact(
                    path="/pets",
                    method="get",
                    responses=(
                        ResponseFact(status="500", description="Error"),
                        ResponseFact(status="200", description="OK"),
                    ),
                ),
            ),
        )

        normalized = model.normalized()

        self.assertEqual(
            tuple(path.path for path in normalized.paths),
            ("/z", "/a"),
        )
        self.assertEqual(
            tuple(schema.name for schema in normalized.schemas),
            ("Zed", "Alpha"),
        )
        self.assertEqual(
            tuple(response.status for response in normalized.operations[0].responses),
            ("500", "200"),
        )

    def test_declared_path_and_operation_order_is_preserved(self):
        model = CanonicalApiModel(
            paths=(
                PathFact(path="/z-last", summary="Z"),
                PathFact(path="/a-first", summary="A"),
            ),
            operations=(
                OperationFact(path="/z-last", method="POST"),
                OperationFact(path="/a-first", method="GET"),
            ),
        )

        normalized = model.normalized()

        self.assertEqual(
            tuple(path.path for path in normalized.paths),
            ("/z-last", "/a-first"),
        )
        self.assertEqual(
            tuple(operation.path for operation in normalized.operations),
            ("/z-last", "/a-first"),
        )

    def test_missing_metadata_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "metadata was not found"):
            deserialize_metadata("# API\n")

    def test_invalid_metadata_version_is_rejected(self):
        import base64
        import json

        payload = json.dumps({"model_version": 999, "paths": []}).encode("utf-8")
        encoded = base64.urlsafe_b64encode(payload).decode("ascii")

        with self.assertRaisesRegex(ValueError, "Unsupported"):
            deserialize_metadata(
                f"<!-- api-doc-sync-metadata:{encoded} -->"
            )

    def test_from_dict_preserves_missing_values(self):
        model = CanonicalApiModel.from_dict(
            {
                "openapi_version": None,
                "paths": [{"path": None, "summary": ""}],
                "operations": [{"path": None, "method": None, "summary": None}],
                "schemas": [],
            }
        )

        self.assertEqual(model.openapi_version, NOT_FOUND)
        self.assertEqual(model.paths[0].path, NOT_FOUND)
        self.assertEqual(model.operations[0].method, NOT_FOUND)


if __name__ == "__main__":
    unittest.main()
