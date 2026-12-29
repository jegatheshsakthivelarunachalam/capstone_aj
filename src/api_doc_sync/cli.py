
"""CLI orchestration for pull-request API documentation synchronization."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from .config import load_config
from .drift import detect_drift
from .errors import ApiDocSyncError, ArtifactError
from .github_report import (
    build_github_report,
    build_unified_diff,
    write_patch_text,
    write_report_json,
)
from .lifecycle import ApplicationLifecycle
from .markdown import render_markdown
from .model import deserialize_canonical_facts_artifact
from .openapi import (
    extract_openapi_model,
    parse_openapi_document,
    retrieve_openapi,
)


class CliResult:
    def __init__(
        self,
        exit_code: int,
        candidate_markdown: str,
        baseline_markdown: str | None,
        report: dict[str, object],
    ) -> None:
        self.exit_code = exit_code
        self.candidate_markdown = candidate_markdown
        self.baseline_markdown = baseline_markdown
        self.report = report


REPORT_FORMAT_VERSION = 1


def run(
    config_path: str = ".github/doc-sync.yml",
    app_root: str | os.PathLike[str] | None = None,
    baseline_root: str | os.PathLike[str] | None = None,
    openapi_file: str | os.PathLike[str] | None = None,
    protected_config_path: str | os.PathLike[str] | None = None,
    canonical_model_file: str | os.PathLike[str] | None = None,
) -> CliResult:
    config = load_config(
        config_path,
        protected_path=protected_config_path,
    )

    with tempfile.TemporaryDirectory(prefix="api-doc-sync-") as temp_dir:
        temp = Path(temp_dir)

        if openapi_file is not None and canonical_model_file is not None:
            raise ArtifactError(
                "Only one saved API input may be provided."
            )
        if canonical_model_file is not None:
            try:
                canonical_content = Path(canonical_model_file).read_bytes()
            except OSError:
                raise ArtifactError(
                    "Canonical API facts artifact could not be read."
                ) from None

            try:
                model = deserialize_canonical_facts_artifact(
                    canonical_content
                )
            except ValueError:
                raise ArtifactError(
                    "Canonical API facts artifact is invalid."
                ) from None
        elif openapi_file is not None:
            try:
                openapi_content = Path(openapi_file).read_bytes()
            except OSError:
                raise ArtifactError(
                    "OpenAPI document could not be read."
                ) from None

            model = extract_openapi_model(
                parse_openapi_document(openapi_content)
            )
        else:
            # Local execution: start the application and fetch its live API.
            lifecycle = ApplicationLifecycle(
                config,
                working_directory=app_root,
            )

            try:
                lifecycle.start_and_wait()
                model = retrieve_openapi(
                    config,
                    environ=os.environ,
                )
            finally:
                lifecycle.stop()

        candidate = render_markdown(model)

        # The trusted baseline comes from the PR base checkout.
        resolved_baseline_root = (
            Path(baseline_root)
            if baseline_root is not None
            else (
                Path(app_root)
                if app_root is not None
                else Path(".")
            )
        )
        baseline_path = resolved_baseline_root / config.output_path

        # The candidate documentation comes from the PR head checkout.
        resolved_candidate_root = (
            Path(app_root) if app_root is not None else Path(".")
        )
        candidate_path = resolved_candidate_root / config.output_path

        baseline_markdown: str | None = None
        candidate_docs_markdown: str | None = None

        if baseline_path.exists():
            try:
                baseline_markdown = baseline_path.read_text(
                    encoding="utf-8"
                )
            except OSError:
                raise ArtifactError(
                    "Committed docs/api.md baseline could not be read."
                ) from None

        if candidate_path.exists():
            try:
                candidate_docs_markdown = candidate_path.read_text(
                    encoding="utf-8"
                )
            except OSError:
                raise ArtifactError(
                    "Pull-request API documentation could not be read."
                ) from None

        # Compare the trusted base documentation with the live API.
        baseline_drift = (
            detect_drift(baseline_markdown, model)
            if baseline_markdown is not None
            else None
        )

        # Independently validate the documentation committed in the PR.
        candidate_drift = (
            detect_drift(candidate_docs_markdown, model)
            if candidate_docs_markdown is not None
            else None
        )

        patch_path = temp / "docs-api.patch"

        if baseline_markdown is None:
            write_patch_text(str(patch_path), candidate)
        else:
            github_report = build_github_report(
                baseline_drift,
                baseline_markdown,
                candidate,
            )
            write_patch_text(
                str(patch_path),
                github_report.patch_text,
            )

        candidate_missing = candidate_docs_markdown is None
        missing_baseline = baseline_markdown is None

        candidate_has_drift = bool(
            candidate_drift and candidate_drift.has_drift
        )

        missing_facts = (
            list(candidate_drift.missing_facts)
            if candidate_drift is not None
            else list(model.missing_facts)
        )

        baseline_has_drift = bool(
            baseline_drift and baseline_drift.has_drift
        )
        changed_fact_group_count = (
            len(candidate_drift.changed_facts)
            if candidate_drift is not None
            else 0
        )
        path_count = (
            candidate_drift.path_count
            if candidate_drift is not None
            else len(model.to_dict()["paths"])
        )
        schema_count = (
            candidate_drift.schema_count
            if candidate_drift is not None
            else len(model.to_dict()["schemas"])
        )

        report = {
            "format_version": REPORT_FORMAT_VERSION,
            "has_drift": baseline_has_drift or candidate_has_drift,
            "candidate_has_drift": candidate_has_drift,
            "candidate_missing": candidate_missing,
            "baseline_has_drift": baseline_has_drift,
            "missing_baseline": missing_baseline,
            "changed_fact_group_count": changed_fact_group_count,
            "missing_fact_count": len(missing_facts),
            "path_count": path_count,
            "schema_count": schema_count,
        }

        # An outdated trusted baseline alone does not fail the PR.
        if missing_baseline or candidate_missing:
            exit_code = 1
        elif candidate_has_drift or missing_facts:
            exit_code = 1
        else:
            exit_code = 0

        return CliResult(
            exit_code=exit_code,
            candidate_markdown=candidate,
            baseline_markdown=baseline_markdown,
            report=report,
        )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate live OpenAPI documentation and detect drift.",
    )
    parser.add_argument(
        "--config",
        default=".github/doc-sync.yml",
        help="Repository-relative API sync configuration.",
    )
    parser.add_argument(
        "--report",
        default=None,
        help="Optional sanitized JSON report output path.",
    )
    parser.add_argument(
        "--patch",
        default=None,
        help="Optional sanitized unified-diff or replacement patch output path.",
    )
    parser.add_argument(
        "--app-root",
        default=None,
        help=(
            "Repository-relative application source root used for "
            "startup and candidate documentation."
        ),
    )
    parser.add_argument(
        "--baseline-root",
        default=None,
        help="Repository-relative trusted base checkout root used for docs/api.md.",
    )
    parser.add_argument(
        "--openapi-file",
        default=None,
        help=(
            "Use a saved OpenAPI document instead of starting the application."
        ),
    )
    parser.add_argument(
        "--canonical-model-file",
        default=None,
        help=(
            "Use a validated canonical facts artifact instead of starting "
            "the application."
        ),
    )
    parser.add_argument(
        "--protected-config",
        default=None,
        help="Trusted base-branch configuration for authentication policy.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    try:
        result = run(
            args.config,
            args.app_root,
            args.baseline_root,
            args.openapi_file,
            args.protected_config,
            args.canonical_model_file,
        )
    except ApiDocSyncError as error:
        print(
            f"{error.code}: {error.message}",
            file=sys.stderr,
        )
        return 1
    except Exception:
        print(
            "Unexpected API documentation synchronization failure.",
            file=sys.stderr,
        )
        return 1

    if args.report:
        try:
            report_path = Path(args.report)
            write_report_json(str(report_path), result.report)
        except ArtifactError as error:
            print(
                f"{error.code}: {error.message}",
                file=sys.stderr,
            )
            return 1

    if args.patch:
        try:
            patch_path = Path(args.patch)

            if result.baseline_markdown is None:
                write_patch_text(
                    str(patch_path),
                    result.candidate_markdown,
                )
            else:
                diff = build_unified_diff(
                    result.baseline_markdown,
                    result.candidate_markdown,
                )
                write_patch_text(
                    str(patch_path),
                    diff.text,
                )
        except ArtifactError as error:
            print(
                f"{error.code}: {error.message}",
                file=sys.stderr,
            )
            return 1

    print(json.dumps(result.report, sort_keys=True))
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
