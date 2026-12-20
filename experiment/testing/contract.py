"""Validate HTTP responses against the frozen OpenAPI specifications."""

import json
import re
from pathlib import Path
from functools import lru_cache
from urllib.parse import urlsplit

from openapi_schema_validator import OAS30Validator, oas30_format_checker

# Location of the original OpenAPI specifications.
SPEC_DIR = Path(__file__).resolve().parents[1] / "openapi"


@lru_cache(maxsize=None)
def specification(service):
    path = SPEC_DIR / f"ts-{service}-service.json"
    spec = json.loads(path.read_text())
    spec["components"] = normalize_nullable(spec.get("components", {}))
    return spec


def find_operation(spec, method, path):
    # Prefer literal paths over parameterized paths.
    for template in sorted(spec["paths"], key=lambda p: (p.count("{"), -len(p))):
        # Replace path parameters with a pattern matching one URL segment.
        pattern = re.sub(r"\\\{[^/]+\\\}", "[^/]+", re.escape(template))

        if re.fullmatch(pattern, path):
            if method in spec["paths"][template]:
                return spec["paths"][template][method]

    raise AssertionError(f"Undocumented operation: {method} {path}")

def normalize_nullable(schema):
    # Recursively process nested schemas.
    if isinstance(schema, list):
        return [normalize_nullable(item) for item in schema]

    if not isinstance(schema, dict):
        return schema

    schema = {
        key: normalize_nullable(value)
        for key, value in schema.items()
    }

    # Allow null in composed schemas without an explicit type.
    if (
        schema.get("nullable") is True
        and "type" not in schema
        and "$ref" not in schema
        and any(key in schema for key in ("allOf", "anyOf", "oneOf", "not"))
    ):
        schema.pop("nullable")

        return {
            "anyOf": [
                schema,
                {"type": "object", "nullable": True, "enum": [None]}
            ]
        }

    return schema

def validate_response(service, response):
    # Find the OpenAPI operation corresponding to the HTTP request.
    spec = specification(service)
    method = response.request.method.lower()
    path = urlsplit(response.request.url).path
    operation = find_operation(spec, method, path)

    # Check whether the returned HTTP status code is documented.
    status = str(response.status_code)
    assert status in operation["responses"], f"Undocumented status: {status}"

    # If no response body is documented, expect an empty body.
    content = operation["responses"][status].get("content", {})

    if not content:
        assert not response.content
        return

    # Remove Content-Type parameters, such as charset=UTF-8.
    media = response.headers.get("Content-Type", "").split(";")[0].strip().lower()

    # Find the matching media type, including wildcards.
    for candidate in (media, media.split("/")[0] + "/*", "*/*"):
        if candidate in content:
            break
    else:
        raise AssertionError(f"Undocumented content type: {media}")

    assert response.content, "Empty response"

    # Include shared schemas to allow resolution of $ref references.
    schema = normalize_nullable(content[candidate].get("schema", {}))
    schema["components"] = spec.get("components", {})

    # Parse the response according to its actual content type.
    value = response.json() if media.endswith("json") else response.text

    # Validate response data types, required properties, enums,
    # formats and other constraints defined in the schema.
    OAS30Validator(
        schema,
        format_checker=oas30_format_checker,
    ).validate(value)