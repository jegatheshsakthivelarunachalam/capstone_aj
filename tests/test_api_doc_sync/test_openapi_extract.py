
import unittest

from src.api_doc_sync.errors import ParseError
from src.api_doc_sync.openapi import (
    LocalRefResolver,
    extract_openapi_model,
    validate_openapi_document,
)


class OpenAPIExtractionTests(unittest.TestCase):
    def sample_spec(self):
        return {
            "openapi": "3.1.0",
            "tags": [
                {"name": "Pets", "description": "Pet endpoints"},
                {"name": "Read"},
            ],
            "components": {
                "schemas": {
                    "Pet": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer"},
                            "name": {"type": "string"},
                        },
                    },
                }
            },
            "paths": {
                "/pets": {
                    "summary": "Pet operations",
                    "parameters": [
                        {
                            "name": "trace",
                            "in": "header",
                            "required": False,
                            "schema": {"type": "string"},
                        }
                    ],
                    "get": {
                        "summary": "List pets",
                        "tags": ["Pets", "Read"],
                        "parameters": [
                            {
                                "name": "limit",
                                "in": "query",
                                "required": False,
                                "schema": {"type": "integer"},
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "OK",
                                "headers": {
                                    "X-Rate-Limit": {
                                        "required": True,
                                        "schema": {"type": "integer"},
                                    }
                                },
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/Pet"}
                                    }
                                },
                            },
                            "500": {"description": "Server error"},
                        },
                    },
                }
            },
        }

    def test_resolves_array_items_schema_reference(self):
        spec = {
            "openapi": "3.1.0",
            "paths": {
                "/patients": {
                    "get": {
                        "responses": {
                            "200": {
                                "description": "Patient list",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "array",
                                            "items": {
                                                "$ref": "#/components/schemas/Patient"
                                            },
                                        }
                                    }
                                },
                            }
                        }
                    }
                }
            },
            "components": {
                "schemas": {
                    "Patient": {
                        "type": "object",
                        "properties": {
                            "patient_id": {"type": "integer"},
                            "first_name": {"type": "string"},
                            "email": {"type": "string"},
                            "phone": {"type": "string"},
                        },
                    }
                }
            },
        }

        model = extract_openapi_model(spec)
        schema = model.operations[0].responses[0].schemas[0].schema

        self.assertEqual(schema["type"], "array")
        self.assertEqual(schema["items"]["type"], "object")
        self.assertEqual(
            schema["items"]["properties"]["patient_id"]["type"],
            "integer",
        )
        self.assertEqual(
            schema["items"]["properties"]["first_name"]["type"],
            "string",
        )
        self.assertEqual(model.missing_facts, ())

    def test_extracts_approved_fields(self):
        model = extract_openapi_model(self.sample_spec())

        self.assertEqual(model.openapi_version, "3.1.0")
        self.assertEqual(
            tuple(tag.name for tag in model.tags),
            ("Pets", "Read"),
        )
        self.assertEqual(model.paths[0].path, "/pets")
        operation = model.operations[0]
        self.assertEqual(operation.method, "GET")
        self.assertEqual(operation.summary, "List pets")
        self.assertEqual(operation.tags, ("Pets", "Read"))
        self.assertEqual(
            tuple(parameter.name for parameter in operation.parameters),
            ("trace", "limit"),
        )
        self.assertEqual(operation.responses[0].status, "200")
        self.assertEqual(operation.responses[0].headers[0].name, "X-Rate-Limit")
        self.assertEqual(
            operation.responses[0].schemas[0].schema["properties"]["name"]["type"],
            "string",
        )

    def test_rejects_unsupported_openapi_version(self):
        with self.assertRaises(ParseError):
            validate_openapi_document({"openapi": "2.0", "paths": {}})

    def test_rejects_missing_paths(self):
        with self.assertRaises(ParseError):
            validate_openapi_document({"openapi": "3.0.3"})

    def test_rejects_more_than_500_paths(self):
        spec = {"openapi": "3.0.3", "paths": {f"/p{i}": {} for i in range(501)}}
        with self.assertRaisesRegex(ParseError, "500 paths"):
            validate_openapi_document(spec)

    def test_rejects_more_than_500_schemas(self):
        spec = {
            "openapi": "3.0.3",
            "paths": {},
            "components": {
                "schemas": {f"S{i}": {"type": "string"} for i in range(501)}
            },
        }
        with self.assertRaisesRegex(ParseError, "500 schemas"):
            validate_openapi_document(spec)

    def test_missing_operation_fields_use_not_found(self):
        model = extract_openapi_model(
            {
                "openapi": "3.0.3",
                "paths": {"/empty": {"post": {}}},
            }
        )
        operation = model.operations[0]

        self.assertEqual(operation.summary, "Not Found")
        self.assertEqual(operation.request_body, None)
        self.assertEqual(operation.responses, ())
        self.assertEqual(model.missing_facts, ("POST /empty: responses",))

    def test_extracts_standard_request_body_key(self):
        spec = {
            "openapi": "3.1.0",
            "paths": {
                "/pets": {
                    "post": {
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string"}
                                        },
                                    }
                                }
                            },
                        },
                        "responses": {"201": {"description": "Created"}},
                    }
                }
            },
        }

        operation = extract_openapi_model(spec).operations[0]

        self.assertIsNotNone(operation.request_body)
        self.assertTrue(operation.request_body.required)
        self.assertEqual(
            operation.request_body.schemas[0].schema["properties"]["name"]["type"],
            "string",
        )

    def test_preserves_declared_openapi_order(self):
        spec = {
            "openapi": "3.1.0",
            "tags": [{"name": "Z"}, {"name": "A"}],
            "components": {
                "schemas": {
                    "ZSchema": {
                        "type": "object",
                        "properties": {
                            "zField": {"type": "string"},
                            "aField": {"type": "integer"},
                        },
                    },
                    "ASchema": {"type": "string"},
                }
            },
            "paths": {
                "/z": {
                    "post": {
                        "responses": {
                            "500": {
                                "description": "Error",
                                "headers": {
                                    "Z-Header": {"schema": {"type": "string"}},
                                    "A-Header": {"schema": {"type": "string"}},
                                },
                                "content": {
                                    "text/plain": {"schema": {"type": "string"}},
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "zResponse": {"type": "string"},
                                                "aResponse": {"type": "integer"},
                                            },
                                        }
                                    },
                                },
                            },
                            "200": {"description": "OK"},
                        }
                    },
                    "get": {
                        "responses": {"200": {"description": "OK"}},
                    },
                },
                "/a": {
                    "get": {
                        "responses": {"200": {"description": "OK"}},
                    }
                },
            },
        }

        model = extract_openapi_model(spec)
        operation = model.operations[0]

        self.assertEqual(tuple(tag.name for tag in model.tags), ("Z", "A"))
        self.assertEqual(tuple(schema.name for schema in model.schemas), ("ZSchema", "ASchema"))
        self.assertEqual(tuple(path.path for path in model.paths), ("/z", "/a"))
        self.assertEqual(
            tuple(item.method for item in model.operations),
            ("POST", "GET", "GET"),
        )
        self.assertEqual(
            tuple(response.status for response in operation.responses),
            ("500", "200"),
        )
        self.assertEqual(
            tuple(header.name for header in operation.responses[0].headers),
            ("Z-Header", "A-Header"),
        )
        self.assertEqual(
            tuple(schema.media_type for schema in operation.responses[0].schemas),
            ("text/plain", "application/json"),
        )
        self.assertEqual(
            tuple(operation.responses[0].schemas[1].schema["properties"]),
            ("zResponse", "aResponse"),
        )
        self.assertEqual(
            tuple(model.schemas[0].schema["properties"]),
            ("zField", "aField"),
        )

    def test_unresolved_schema_reference_is_counted(self):
        model = extract_openapi_model(
            {
                "openapi": "3.1.0",
                "components": {
                    "schemas": {
                        "Broken": {"$ref": "#/components/schemas/Missing"},
                    }
                },
                "paths": {},
            }
        )

        self.assertEqual(model.missing_facts, ("schema Broken: unresolved schema",))

    def test_invalid_response_description_is_counted(self):
        model = extract_openapi_model(
            {
                "openapi": "3.1.0",
                "paths": {
                    "/health": {
                        "get": {
                            "responses": {"200": {}},
                        }
                    }
                },
            }
        )

        self.assertEqual(
            model.missing_facts,
            ("GET /health response 200: description",),
        )

    def test_optional_missing_fields_are_not_counted(self):
        model = extract_openapi_model(
            {
                "openapi": "3.1.0",
                "paths": {
                    "/health": {
                        "get": {
                            "responses": {"200": {"description": "OK"}},
                        }
                    }
                },
            }
        )

        self.assertEqual(model.missing_facts, ())

    def test_external_ref_is_not_resolved(self):
        resolver = LocalRefResolver()
        spec = {"components": {"schemas": {}}}
        resolved = resolver.resolve_schema(
            {"$ref": "https://example.com/schemas/Pet.json"},
            spec,
        )
        self.assertEqual(resolved, {"type": "Not Found"})

    def test_local_ref_resolves_to_depth(self):
        resolver = LocalRefResolver()
        spec = {
            "components": {
                "schemas": {
                    "Pet": {"type": "object", "properties": {"id": {"type": "integer"}}}
                }
            }
        }
        resolved = resolver.resolve_schema(
            {"$ref": "#/components/schemas/Pet"},
            spec,
        )
        self.assertEqual(resolved["properties"]["id"]["type"], "integer")

    def test_circular_ref_is_marked_not_found(self):
        resolver = LocalRefResolver()
        spec = {
            "components": {
                "schemas": {
                    "A": {"$ref": "#/components/schemas/B"},
                    "B": {"$ref": "#/components/schemas/A"},
                }
            }
        }
        resolved = resolver.resolve_schema(
            {"$ref": "#/components/schemas/A"},
            spec,
        )
        self.assertEqual(resolved, {"type": "Not Found"})


if __name__ == "__main__":
    unittest.main()
