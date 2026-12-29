"""Canonical API facts and HTML metadata for documentation synchronization."""

from __future__ import annotations

import base64
import json
import math
import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping

NOT_FOUND = "Not Found"
METADATA_VERSION = 1
METADATA_MARKER = "api-doc-sync-metadata"
METADATA_PATTERN = re.compile(
    r"<!--\s*api-doc-sync-metadata:([A-Za-z0-9_-]+={0,2})\s*-->",
)
CANONICAL_ARTIFACT_FORMAT = "api-doc-sync-canonical-facts"
CANONICAL_ARTIFACT_VERSION = 1
MAX_CANONICAL_ARTIFACT_BYTES = 10 * 1024 * 1024
MAX_CANONICAL_NESTING = 32
MAX_CANONICAL_COLLECTION_ITEMS = 10_000
MAX_CANONICAL_STRING_LENGTH = 65_536

_CANONICAL_MODEL_FIELDS = {
    "model_version",
    "openapi_version",
    "operations",
    "paths",
    "schema_count",
    "schemas",
    "tags",
    "missing_facts",
}
_PATH_FIELDS = {"path", "summary"}
_OPERATION_FIELDS = {
    "method",
    "parameters",
    "path",
    "request_body",
    "responses",
    "summary",
    "tags",
}
_PARAMETER_FIELDS = {"location", "name", "required", "schema"}
_REQUEST_BODY_FIELDS = {"required", "schemas"}
_RESPONSE_FIELDS = {"description", "headers", "schemas", "status"}
_HEADER_FIELDS = {"name", "required", "schema"}
_SCHEMA_FACT_FIELDS = {"media_type", "name", "schema"}
_TAG_FIELDS = {"name", "description"}
_SCHEMA_KEYWORDS = {
    "$anchor",
    "$defs",
    "$dynamicAnchor",
    "$dynamicRef",
    "$id",
    "$ref",
    "$schema",
    "additionalProperties",
    "allOf",
    "anyOf",
    "contains",
    "const",
    "contentEncoding",
    "contentMediaType",
    "contentSchema",
    "default",
    "deprecated",
    "dependentRequired",
    "dependentSchemas",
    "definitions",
    "description",
    "discriminator",
    "else",
    "enum",
    "example",
    "examples",
    "exclusiveMaximum",
    "exclusiveMinimum",
    "externalDocs",
    "format",
    "if",
    "items",
    "maximum",
    "maxItems",
    "maxLength",
    "maxProperties",
    "maxContains",
    "minimum",
    "minItems",
    "minLength",
    "minProperties",
    "minContains",
    "multipleOf",
    "not",
    "nullable",
    "oneOf",
    "pattern",
    "patternProperties",
    "prefixItems",
    "properties",
    "propertyNames",
    "readOnly",
    "required",
    "then",
    "title",
    "type",
    "unevaluatedProperties",
    "uniqueItems",
    "writeOnly",
    "xml",
}
_SCHEMA_STRING_KEYWORDS = {
    "$anchor",
    "$dynamicAnchor",
    "$dynamicRef",
    "$id",
    "$ref",
    "$schema",
    "contentEncoding",
    "contentMediaType",
    "description",
    "format",
    "pattern",
    "title",
}
_SCHEMA_BOOLEAN_KEYWORDS = {
    "deprecated",
    "nullable",
    "readOnly",
    "uniqueItems",
    "writeOnly",
}
_SCHEMA_INTEGER_KEYWORDS = {
    "maxContains",
    "maxItems",
    "maxLength",
    "maxProperties",
    "minContains",
    "minItems",
    "minLength",
    "minProperties",
}
_SCHEMA_NUMBER_KEYWORDS = {"maximum", "minimum", "multipleOf"}
_SCHEMA_NUMBER_OR_BOOLEAN_KEYWORDS = {
    "exclusiveMaximum",
    "exclusiveMinimum",
}
_SCHEMA_ARRAY_KEYWORDS = {"enum", "examples"}
_SCHEMA_ARBITRARY_VALUE_KEYWORDS = {"const", "default", "example"}


def missing(value: object | None) -> str:
    """Convert missing values consistently to the project-wide marker."""

    if value is None:
        return NOT_FOUND
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else NOT_FOUND
    return str(value)


def _schema_value(value: object | None) -> dict[str, object]:
    if value is None:
        return {"type": NOT_FOUND}
    if not isinstance(value, Mapping):
        return {"type": NOT_FOUND}
    if not value:
        return {"type": NOT_FOUND}
    return _canonical_json(value)


def _canonical_json(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError("Expected a mapping for canonical JSON data.")
    return json.loads(
        json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    )


@dataclass(frozen=True)
class TagFact:
    name: str = NOT_FOUND
    description: str = NOT_FOUND

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", missing(self.name))
        object.__setattr__(self, "description", missing(self.description))

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "TagFact":
        return cls(
            name=missing(value.get("name")),
            description=missing(value.get("description")),
        )


@dataclass(frozen=True)
class ParameterFact:
    name: str = NOT_FOUND
    location: str = NOT_FOUND
    required: bool = False
    schema: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", missing(self.name))
        object.__setattr__(self, "location", missing(self.location))
        object.__setattr__(self, "schema", _schema_value(self.schema))

    def to_dict(self) -> dict[str, object]:
        return {
            "location": self.location,
            "name": self.name,
            "required": self.required,
            "schema": self.schema,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "ParameterFact":
        return cls(
            name=missing(value.get("name")),
            location=missing(value.get("location")),
            required=bool(value.get("required", False)),
            schema=_schema_value(value.get("schema")),
        )


@dataclass(frozen=True)
class HeaderFact:
    name: str = NOT_FOUND
    required: bool = False
    schema: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", missing(self.name))
        object.__setattr__(self, "schema", _schema_value(self.schema))

    def to_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "required": self.required,
            "schema": self.schema,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "HeaderFact":
        return cls(
            name=missing(value.get("name")),
            required=bool(value.get("required", False)),
            schema=_schema_value(value.get("schema")),
        )


@dataclass(frozen=True)
class SchemaFact:
    name: str = NOT_FOUND
    media_type: str = NOT_FOUND
    schema: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", missing(self.name))
        object.__setattr__(self, "media_type", missing(self.media_type))
        object.__setattr__(self, "schema", _schema_value(self.schema))

    def to_dict(self) -> dict[str, object]:
        return {
            "media_type": self.media_type,
            "name": self.name,
            "schema": self.schema,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "SchemaFact":
        return cls(
            name=missing(value.get("name")),
            media_type=missing(value.get("media_type")),
            schema=_schema_value(value.get("schema")),
        )


@dataclass(frozen=True)
class RequestBodyFact:
    required: bool = False
    schemas: tuple[SchemaFact, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "required": self.required,
            "schemas": [schema.to_dict() for schema in self.schemas],
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "RequestBodyFact":
        raw_schemas = value.get("schemas", [])
        if not isinstance(raw_schemas, list):
            raw_schemas = []
        return cls(
            required=bool(value.get("required", False)),
            schemas=tuple(
                SchemaFact.from_dict(item)
                for item in raw_schemas
                if isinstance(item, Mapping)
            ),
        )


@dataclass(frozen=True)
class ResponseFact:
    status: str = NOT_FOUND
    description: str = NOT_FOUND
    headers: tuple[HeaderFact, ...] = ()
    schemas: tuple[SchemaFact, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "status", missing(self.status))
        object.__setattr__(self, "description", missing(self.description))

    def to_dict(self) -> dict[str, object]:
        return {
            "description": self.description,
            "headers": [header.to_dict() for header in self.headers],
            "schemas": [schema.to_dict() for schema in self.schemas],
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "ResponseFact":
        raw_headers = value.get("headers", [])
        raw_schemas = value.get("schemas", [])
        if not isinstance(raw_headers, list):
            raw_headers = []
        if not isinstance(raw_schemas, list):
            raw_schemas = []
        return cls(
            status=missing(value.get("status")),
            description=missing(value.get("description")),
            headers=tuple(
                HeaderFact.from_dict(item)
                for item in raw_headers
                if isinstance(item, Mapping)
            ),
            schemas=tuple(
                SchemaFact.from_dict(item)
                for item in raw_schemas
                if isinstance(item, Mapping)
            ),
        )


@dataclass(frozen=True)
class OperationFact:
    path: str = NOT_FOUND
    method: str = NOT_FOUND
    summary: str = NOT_FOUND
    parameters: tuple[ParameterFact, ...] = ()
    request_body: RequestBodyFact | None = None
    responses: tuple[ResponseFact, ...] = ()
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", missing(self.path))
        normalized_method = missing(self.method)
        object.__setattr__(
            self,
            "method",
            normalized_method.upper()
            if normalized_method != NOT_FOUND
            else NOT_FOUND,
        )
        object.__setattr__(self, "summary", missing(self.summary))
        object.__setattr__(
            self,
            "tags",
            tuple(missing(tag) for tag in self.tags),
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "method": self.method,
            "parameters": [parameter.to_dict() for parameter in self.parameters],
            "path": self.path,
            "request_body": (
                self.request_body.to_dict()
                if self.request_body is not None
                else None
            ),
            "responses": [response.to_dict() for response in self.responses],
            "summary": self.summary,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "OperationFact":
        raw_parameters = value.get("parameters", [])
        raw_responses = value.get("responses", [])
        raw_tags = value.get("tags", [])
        raw_request_body = value.get("request_body")
        if not isinstance(raw_parameters, list):
            raw_parameters = []
        if not isinstance(raw_responses, list):
            raw_responses = []
        if not isinstance(raw_tags, list):
            raw_tags = []
        normalized_method = missing(value.get("method"))
        return cls(
            path=missing(value.get("path")),
            method=(
                normalized_method.upper()
                if normalized_method != NOT_FOUND
                else NOT_FOUND
            ),
            summary=missing(value.get("summary")),
            parameters=tuple(
                ParameterFact.from_dict(item)
                for item in raw_parameters
                if isinstance(item, Mapping)
            ),
            request_body=(
                RequestBodyFact.from_dict(raw_request_body)
                if isinstance(raw_request_body, Mapping)
                else None
            ),
            responses=tuple(
                ResponseFact.from_dict(item)
                for item in raw_responses
                if isinstance(item, Mapping)
            ),
            tags=tuple(tag for tag in raw_tags if isinstance(tag, str)),
        )


@dataclass(frozen=True)
class PathFact:
    path: str = NOT_FOUND
    summary: str = NOT_FOUND

    def __post_init__(self) -> None:
        object.__setattr__(self, "path", missing(self.path))
        object.__setattr__(self, "summary", missing(self.summary))

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "PathFact":
        return cls(
            path=missing(value.get("path")),
            summary=missing(value.get("summary")),
        )


@dataclass(frozen=True)
class CanonicalApiModel:
    """Canonical API facts independent of HTTP, GitHub, and Markdown."""

    openapi_version: str = NOT_FOUND
    paths: tuple[PathFact, ...] = ()
    operations: tuple[OperationFact, ...] = ()
    schemas: tuple[SchemaFact, ...] = ()
    facts: dict[str, object] = field(default_factory=dict)
    tags: tuple[TagFact, ...] = ()
    missing_facts: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "openapi_version", missing(self.openapi_version))

    def normalized(self) -> "CanonicalApiModel":
        """Return a stable copy while preserving path and operation source order."""

        paths = tuple(self.paths)
        operations = tuple(
            OperationFact(
                path=operation.path,
                method=operation.method,
                summary=operation.summary,
                parameters=tuple(operation.parameters),
                request_body=(
                    RequestBodyFact(
                        required=operation.request_body.required,
                        schemas=tuple(operation.request_body.schemas),
                    )
                    if operation.request_body is not None
                    else None
                ),
                responses=tuple(
                    ResponseFact(
                        status=response.status,
                        description=response.description,
                        headers=tuple(response.headers),
                        schemas=tuple(response.schemas),
                    )
                    for response in operation.responses
                ),
                tags=tuple(operation.tags),
            )
            for operation in self.operations
        )
        schemas = tuple(self.schemas)
        return CanonicalApiModel(
            openapi_version=self.openapi_version,
            paths=paths,
            operations=operations,
            schemas=schemas,
            facts=dict(self.facts),
            tags=tuple(self.tags),
            missing_facts=tuple(self.missing_facts),
        )

    def to_dict(self) -> dict[str, object]:
        model = self.normalized()
        return {
            "model_version": METADATA_VERSION,
            "openapi_version": model.openapi_version,
            "operations": [
                operation.to_dict()
                for operation in model.operations
            ],
            "paths": [path.to_dict() for path in model.paths],
            "schema_count": len(model.schemas),
            "schemas": [schema.to_dict() for schema in model.schemas],
            "tags": [tag.to_dict() for tag in model.tags],
            "missing_facts": list(model.missing_facts),
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, object]) -> "CanonicalApiModel":
        raw_paths = value.get("paths", [])
        raw_operations = value.get("operations", [])
        raw_schemas = value.get("schemas", [])
        raw_tags = value.get("tags", [])
        raw_missing_facts = value.get("missing_facts", [])
        if not isinstance(raw_paths, list):
            raw_paths = []
        if not isinstance(raw_operations, list):
            raw_operations = []
        if not isinstance(raw_schemas, list):
            raw_schemas = []
        if not isinstance(raw_tags, list):
            raw_tags = []
        if not isinstance(raw_missing_facts, list):
            raw_missing_facts = []
        return cls(
            openapi_version=missing(value.get("openapi_version")),
            paths=tuple(
                PathFact.from_dict(item)
                for item in raw_paths
                if isinstance(item, Mapping)
            ),
            operations=tuple(
                OperationFact.from_dict(item)
                for item in raw_operations
                if isinstance(item, Mapping)
            ),
            schemas=tuple(
                SchemaFact.from_dict(item)
                for item in raw_schemas
                if isinstance(item, Mapping)
            ),
            facts={},
            tags=tuple(
                TagFact.from_dict(item)
                for item in raw_tags
                if isinstance(item, Mapping)
            ),
            missing_facts=tuple(
                fact for fact in raw_missing_facts if isinstance(fact, str)
            ),
        )


def _require_object(
    value: object,
    fields: set[str],
    location: str,
) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError(f"Invalid canonical facts artifact at {location}.")
    return value


def _require_list(value: object, location: str) -> list[object]:
    if not isinstance(value, list) or len(value) > MAX_CANONICAL_COLLECTION_ITEMS:
        raise ValueError(f"Invalid canonical facts artifact at {location}.")
    return value


def _require_string(value: object, location: str) -> None:
    if not isinstance(value, str) or len(value) > MAX_CANONICAL_STRING_LENGTH:
        raise ValueError(f"Invalid canonical facts artifact at {location}.")


def _is_schema_number(value: object) -> bool:
    return type(value) is int or (
        type(value) is float and math.isfinite(value)
    )


def _validate_json_value(value: object, depth: int, location: str) -> None:
    if depth > MAX_CANONICAL_NESTING:
        raise ValueError(f"Invalid canonical facts artifact at {location}.")
    if value is None or isinstance(value, (bool, str, int)):
        if isinstance(value, str):
            _require_string(value, location)
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Invalid canonical facts artifact at {location}.")
        return
    if isinstance(value, list):
        if len(value) > MAX_CANONICAL_COLLECTION_ITEMS:
            raise ValueError(f"Invalid canonical facts artifact at {location}.")
        for item in value:
            _validate_json_value(item, depth + 1, location)
        return
    if isinstance(value, dict):
        if len(value) > MAX_CANONICAL_COLLECTION_ITEMS:
            raise ValueError(f"Invalid canonical facts artifact at {location}.")
        for key, item in value.items():
            _require_string(key, location)
            _validate_json_value(item, depth + 1, location)
        return
    raise ValueError(f"Invalid canonical facts artifact at {location}.")


def _validate_schema_value(value: object, depth: int = 0) -> None:
    if depth > MAX_CANONICAL_NESTING or not isinstance(value, dict):
        raise ValueError("Invalid canonical facts artifact schema.")
    if len(value) > MAX_CANONICAL_COLLECTION_ITEMS:
        raise ValueError("Invalid canonical facts artifact schema.")
    if not set(value).issubset(_SCHEMA_KEYWORDS):
        raise ValueError("Unsupported canonical facts schema field.")

    for key, child in value.items():
        if key in _SCHEMA_STRING_KEYWORDS:
            _require_string(child, f"schema.{key}")
        elif key == "type":
            if isinstance(child, str):
                _require_string(child, "schema.type")
            elif isinstance(child, list):
                types = _require_list(child, "schema.type")
                for schema_type in types:
                    _require_string(schema_type, "schema.type[]")
            else:
                raise ValueError("Invalid canonical facts artifact schema.")
        elif key in _SCHEMA_BOOLEAN_KEYWORDS:
            if type(child) is not bool:
                raise ValueError("Invalid canonical facts artifact schema.")
        elif key in _SCHEMA_INTEGER_KEYWORDS:
            if type(child) is not int or child < 0:
                raise ValueError("Invalid canonical facts artifact schema.")
        elif key in _SCHEMA_NUMBER_KEYWORDS:
            if not _is_schema_number(child):
                raise ValueError("Invalid canonical facts artifact schema.")
            if key == "multipleOf" and child <= 0:
                raise ValueError("Invalid canonical facts artifact schema.")
        elif key in _SCHEMA_NUMBER_OR_BOOLEAN_KEYWORDS:
            if type(child) is bool:
                continue
            if not _is_schema_number(child):
                raise ValueError("Invalid canonical facts artifact schema.")
        elif key in _SCHEMA_ARRAY_KEYWORDS:
            items = _require_list(child, f"schema.{key}")
            for item in items:
                _validate_json_value(item, depth + 1, f"schema.{key}[]")
        elif key in _SCHEMA_ARBITRARY_VALUE_KEYWORDS:
            _validate_json_value(child, depth + 1, f"schema.{key}")
        elif key in {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}:
            if not isinstance(child, dict):
                raise ValueError("Invalid canonical facts artifact schema.")
            if len(child) > MAX_CANONICAL_COLLECTION_ITEMS:
                raise ValueError("Invalid canonical facts artifact schema.")
            for name, nested in child.items():
                _require_string(name, "schema property")
                _validate_schema_value(nested, depth + 1)
        elif key in {
            "additionalProperties",
            "contains",
            "contentSchema",
            "else",
            "if",
            "items",
            "not",
            "propertyNames",
            "then",
            "unevaluatedProperties",
        }:
            if isinstance(child, dict):
                _validate_schema_value(child, depth + 1)
            elif isinstance(child, list) and key == "items":
                if len(child) > MAX_CANONICAL_COLLECTION_ITEMS:
                    raise ValueError("Invalid canonical facts artifact schema.")
                for nested in child:
                    _validate_schema_value(nested, depth + 1)
            elif not isinstance(child, bool):
                raise ValueError("Invalid canonical facts artifact schema.")
        elif key in {"allOf", "anyOf", "oneOf", "prefixItems"}:
            if not isinstance(child, list) or len(child) > MAX_CANONICAL_COLLECTION_ITEMS:
                raise ValueError("Invalid canonical facts artifact schema.")
            for nested in child:
                _validate_schema_value(nested, depth + 1)
        elif key == "required":
            names = _require_list(child, "schema.required")
            for name in names:
                _require_string(name, "schema required field")
        elif key == "dependentRequired":
            if not isinstance(child, dict):
                raise ValueError("Invalid canonical facts artifact schema.")
            if len(child) > MAX_CANONICAL_COLLECTION_ITEMS:
                raise ValueError("Invalid canonical facts artifact schema.")
            for name, dependencies in child.items():
                _require_string(name, "schema dependency key")
                dependency_names = _require_list(
                    dependencies,
                    "schema dependencies",
                )
                for dependency_name in dependency_names:
                    _require_string(dependency_name, "schema dependency")
        elif key in {"discriminator", "externalDocs", "xml"}:
            if not isinstance(child, dict):
                raise ValueError("Invalid canonical facts artifact schema.")
            if key == "discriminator":
                if "propertyName" in child:
                    _require_string(
                        child["propertyName"],
                        "schema.discriminator.propertyName",
                    )
                if "mapping" in child:
                    mapping = child["mapping"]
                    if not isinstance(mapping, dict):
                        raise ValueError("Invalid canonical facts artifact schema.")
                    for mapping_name, reference in mapping.items():
                        _require_string(mapping_name, "schema discriminator mapping")
                        _require_string(reference, "schema discriminator reference")
            elif key == "externalDocs":
                if "url" in child:
                    _require_string(child["url"], "schema.externalDocs.url")
                if "description" in child:
                    _require_string(
                        child["description"],
                        "schema.externalDocs.description",
                    )
            else:
                for field_name in ("name", "namespace", "prefix"):
                    if field_name in child:
                        _require_string(child[field_name], f"schema.xml.{field_name}")
                for field_name in ("attribute", "wrapped"):
                    if field_name in child and type(child[field_name]) is not bool:
                        raise ValueError("Invalid canonical facts artifact schema.")
            _validate_json_value(child, depth + 1, f"schema.{key}")
        else:
            _validate_json_value(child, depth + 1, "schema value")


def _validate_canonical_model_dict(value: object) -> dict[str, object]:
    model = _require_object(
        value,
        _CANONICAL_MODEL_FIELDS,
        "model",
    )
    if type(model["model_version"]) is not int or model["model_version"] != METADATA_VERSION:
        raise ValueError("Unsupported canonical facts model version.")
    _require_string(model["openapi_version"], "model.openapi_version")

    paths = _require_list(model["paths"], "model.paths")
    for item in paths:
        path = _require_object(item, _PATH_FIELDS, "model.paths[]")
        _require_string(path["path"], "model.paths[].path")
        _require_string(path["summary"], "model.paths[].summary")

    operations = _require_list(model["operations"], "model.operations")
    for item in operations:
        operation = _require_object(
            item,
            _OPERATION_FIELDS,
            "model.operations[]",
        )
        for field_name in ("method", "path", "summary"):
            _require_string(
                operation[field_name],
                f"model.operations[].{field_name}",
            )
        tags = _require_list(operation["tags"], "model.operations[].tags")
        for tag in tags:
            _require_string(tag, "model.operations[].tags[]")

        parameters = _require_list(
            operation["parameters"],
            "model.operations[].parameters",
        )
        for item_parameter in parameters:
            parameter = _require_object(
                item_parameter,
                _PARAMETER_FIELDS,
                "model.operations[].parameters[]",
            )
            _require_string(parameter["location"], "parameter.location")
            _require_string(parameter["name"], "parameter.name")
            if type(parameter["required"]) is not bool:
                raise ValueError("Invalid canonical facts parameter.")
            _validate_schema_value(parameter["schema"])

        request_body = operation["request_body"]
        if request_body is not None:
            request_body = _require_object(
                request_body,
                _REQUEST_BODY_FIELDS,
                "model.operations[].request_body",
            )
            if type(request_body["required"]) is not bool:
                raise ValueError("Invalid canonical facts request body.")
            _validate_schema_facts(
                request_body["schemas"],
                "model.operations[].request_body.schemas",
            )

        responses = _require_list(
            operation["responses"],
            "model.operations[].responses",
        )
        for item_response in responses:
            response = _require_object(
                item_response,
                _RESPONSE_FIELDS,
                "model.operations[].responses[]",
            )
            _require_string(response["status"], "response.status")
            _require_string(response["description"], "response.description")
            headers = _require_list(response["headers"], "response.headers")
            for item_header in headers:
                header = _require_object(
                    item_header,
                    _HEADER_FIELDS,
                    "response.headers[]",
                )
                _require_string(header["name"], "response.headers[].name")
                if type(header["required"]) is not bool:
                    raise ValueError("Invalid canonical facts header.")
                _validate_schema_value(header["schema"])
            _validate_schema_facts(response["schemas"], "response.schemas")

    schemas = _require_list(model["schemas"], "model.schemas")
    if type(model["schema_count"]) is not int or model["schema_count"] != len(schemas):
        raise ValueError("Invalid canonical facts schema count.")
    for item in schemas:
        schema = _require_object(item, _SCHEMA_FACT_FIELDS, "model.schemas[]")
        _require_string(schema["name"], "model.schemas[].name")
        _require_string(schema["media_type"], "model.schemas[].media_type")
        _validate_schema_value(schema["schema"])

    tags = _require_list(model["tags"], "model.tags")
    for item in tags:
        tag = _require_object(item, _TAG_FIELDS, "model.tags[]")
        _require_string(tag["name"], "model.tags[].name")
        _require_string(tag["description"], "model.tags[].description")

    missing_facts = _require_list(model["missing_facts"], "model.missing_facts")
    for item in missing_facts:
        _require_string(item, "model.missing_facts[]")

    _validate_json_value(model, 0, "model")
    return model


def _validate_schema_facts(value: object, location: str) -> None:
    schemas = _require_list(value, location)
    for item in schemas:
        schema = _require_object(item, _SCHEMA_FACT_FIELDS, location)
        _require_string(schema["name"], f"{location}[].name")
        _require_string(schema["media_type"], f"{location}[].media_type")
        _validate_schema_value(schema["schema"])


def serialize_canonical_facts_artifact(model: CanonicalApiModel) -> str:
    """Serialize only the versioned, allowlisted facts used by analysis."""

    from .security import sanitize_for_metadata

    payload = {
        "artifact_format": CANONICAL_ARTIFACT_FORMAT,
        "artifact_version": CANONICAL_ARTIFACT_VERSION,
        "model": sanitize_for_metadata(model.to_dict()),
    }
    _validate_canonical_model_dict(payload["model"])
    encoded = json.dumps(
        payload,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    if len(encoded.encode("utf-8")) > MAX_CANONICAL_ARTIFACT_BYTES:
        raise ValueError("Canonical facts artifact exceeds the size limit.")
    return encoded


def _check_canonical_json_nesting(text: str) -> None:
    depth = 0
    in_string = False
    escaped = False
    maximum_depth = MAX_CANONICAL_NESTING * 4

    for character in text:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue

        if character == '"':
            in_string = True
        elif character in "[{":
            depth += 1
            if depth > maximum_depth:
                raise ValueError("Canonical facts artifact is invalid JSON.")
        elif character in "]}":
            depth = max(0, depth - 1)


def deserialize_canonical_facts_artifact(
    content: str | bytes,
) -> CanonicalApiModel:
    """Validate and load a versioned canonical facts artifact."""

    if isinstance(content, bytes):
        if len(content) > MAX_CANONICAL_ARTIFACT_BYTES:
            raise ValueError("Canonical facts artifact exceeds the size limit.")
        try:
            text = content.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            raise ValueError("Canonical facts artifact is not valid UTF-8.") from None
    elif isinstance(content, str):
        if len(content.encode("utf-8")) > MAX_CANONICAL_ARTIFACT_BYTES:
            raise ValueError("Canonical facts artifact exceeds the size limit.")
        text = content
    else:
        raise ValueError("Canonical facts artifact must be text.")

    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Canonical facts artifact has duplicate fields.")
            result[key] = value
        return result

    try:
        _check_canonical_json_nesting(text)
        payload = json.loads(
            text,
            object_pairs_hook=unique_object,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                ValueError("Invalid JSON constant.")
            ),
        )
    except (json.JSONDecodeError, ValueError, RecursionError):
        raise ValueError("Canonical facts artifact is invalid JSON.") from None

    envelope = _require_object(
        payload,
        {"artifact_format", "artifact_version", "model"},
        "envelope",
    )
    if (
        envelope["artifact_format"] != CANONICAL_ARTIFACT_FORMAT
        or type(envelope["artifact_version"]) is not int
        or envelope["artifact_version"] != CANONICAL_ARTIFACT_VERSION
    ):
        raise ValueError("Unsupported canonical facts artifact version.")

    model = _validate_canonical_model_dict(envelope["model"])
    return CanonicalApiModel.from_dict(model)


def serialize_metadata(model: CanonicalApiModel) -> str:
    """Serialize canonical facts into an HTML-comment metadata payload."""

    from .security import sanitize_for_metadata

    unsanitized_payload = model.to_dict()
    sanitized_payload = sanitize_for_metadata(unsanitized_payload)
    payload = json.dumps(
        sanitized_payload,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    encoded = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")
    return f"<!-- {METADATA_MARKER}:{encoded} -->"


def deserialize_metadata(markdown: str) -> CanonicalApiModel:
    """Deserialize the first canonical metadata comment from Markdown."""

    from .security import sanitize_for_metadata

    matches = METADATA_PATTERN.findall(markdown)
    if not matches:
        raise ValueError("API synchronization metadata was not found.")
    try:
        padded = matches[0] + "=" * (-len(matches[0]) % 4)
        payload = base64.urlsafe_b64decode(padded.encode("ascii"))
        value = json.loads(payload.decode("utf-8"))
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("API synchronization metadata is invalid.") from None
    if not isinstance(value, Mapping):
        raise ValueError("API synchronization metadata is invalid.")
    if value.get("model_version") != METADATA_VERSION:
        raise ValueError("Unsupported API synchronization metadata version.")
    if not isinstance(value.get("operations"), list):
        raise ValueError("API synchronization metadata is invalid.")
    if not isinstance(value.get("paths"), list):
        raise ValueError("API synchronization metadata is invalid.")
    if not isinstance(value.get("schemas"), list):
        raise ValueError("API synchronization metadata is invalid.")

    sanitized_value = sanitize_for_metadata(value)
    return CanonicalApiModel.from_dict(sanitized_value)


def deserialize_metadata_comments(markdown: str) -> tuple[CanonicalApiModel, ...]:
    """Deserialize all metadata comments and preserve document occurrence order."""

    from .security import sanitize_for_metadata

    matches = METADATA_PATTERN.findall(markdown)
    if not matches:
        return ()
    models: list[CanonicalApiModel] = []
    for encoded in matches:
        try:
            padded = encoded + "=" * (-len(encoded) % 4)
            payload = base64.urlsafe_b64decode(padded.encode("ascii"))
            value = json.loads(payload.decode("utf-8"))
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("API synchronization metadata is invalid.") from None
        if not isinstance(value, Mapping):
            raise ValueError("API synchronization metadata is invalid.")
        if value.get("model_version") != METADATA_VERSION:
            raise ValueError("Unsupported API synchronization metadata version.")
        if not isinstance(value.get("operations"), list):
            raise ValueError("API synchronization metadata is invalid.")
        if not isinstance(value.get("paths"), list):
            raise ValueError("API synchronization metadata is invalid.")
        if not isinstance(value.get("schemas"), list):
            raise ValueError("API synchronization metadata is invalid.")
        sanitized_value = sanitize_for_metadata(value)
        models.append(CanonicalApiModel.from_dict(sanitized_value))
    return tuple(models)
