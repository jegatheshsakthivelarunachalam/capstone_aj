"""Fetch a validated OpenAPI document for isolated workflow analysis."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import load_config
from .errors import ApiDocSyncError
from .lifecycle import ApplicationLifecycle
from .openapi import OpenAPIFetcher, parse_openapi_document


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

        # Validate before publishing the artifact.
        parse_openapi_document(content)

        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)

    finally:
        lifecycle.stop()


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch and validate an OpenAPI document artifact.",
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
        default="build/openapi.json",
        help="Output path for the validated OpenAPI document.",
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

    print("OpenAPI artifact fetched and validated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
