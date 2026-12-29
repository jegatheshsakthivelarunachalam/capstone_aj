"""Fetch a validated OpenAPI document for isolated workflow analysis."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .errors import ApiDocSyncError, ArtifactError
from .lifecycle import ApplicationLifecycle
from .model import serialize_canonical_facts_artifact
from .openapi import (
    OpenAPIFetcher,
    extract_openapi_model,
    parse_openapi_document,
)


def run(
    config_path: str,
    app_root: str,
    output_path: str,
) -> None:
    config = load_config(config_path)
    lifecycle = ApplicationLifecycle(
        config,
        working_directory=app_root,
    )

    try:
        lifecycle.start_and_wait()

        fetcher = OpenAPIFetcher(environ={})
        content = fetcher.fetch(config.openapi_url, config.auth)
        document = parse_openapi_document(content)
        model = extract_openapi_model(document)
        try:
            canonical_facts = serialize_canonical_facts_artifact(model)
        except ValueError:
            raise ArtifactError(
                "Canonical API facts could not be validated."
            ) from None

        destination = Path(output_path)
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(canonical_facts, encoding="utf-8")
        except OSError:
            raise ArtifactError(
                "Canonical API facts artifact could not be written."
            ) from None

    finally:
        lifecycle.stop()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch OpenAPI and write a validated canonical facts artifact.",
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to the application API sync configuration.",
    )
    parser.add_argument(
        "--app-root",
        required=True,
        help="Application source directory.",
    )
    parser.add_argument(
        "--output",
        default="build/canonical-facts.json",
        help="Output path for the canonical facts artifact.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    try:
        run(args.config, args.app_root, args.output)
    except ApiDocSyncError as error:
        print(
            f"{error.code}: {error.message}",
            file=sys.stderr,
        )
        return 1
    except Exception:
        print(
            "OpenAPI artifact fetch failed.",
            file=sys.stderr,
        )
        return 1

    print("Canonical API facts artifact generated and validated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
