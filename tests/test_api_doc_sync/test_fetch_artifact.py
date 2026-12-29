import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from src.api_doc_sync.cli import main
from src.api_doc_sync.fetch_artifact import run
from src.api_doc_sync.markdown import render_markdown
from src.api_doc_sync.model import deserialize_canonical_facts_artifact


class FetchArtifactTests(unittest.TestCase):
    def test_writes_canonical_facts_without_persisting_raw_response(self):
        raw_response = json.dumps(
            {
                "openapi": "3.1.0",
                "info": {"title": "Mock API", "version": "1.0"},
                "paths": {
                    "/health": {
                        "get": {
                            "responses": {
                                "200": {"description": "OK"},
                            },
                        },
                    },
                },
                "x-raw-response-sentinel": "private-raw-response-sentinel",
            },
        ).encode("utf-8")
        config = Mock(
            openapi_url="http://127.0.0.1:8000/openapi.json",
            auth=Mock(),
            output_path="docs/api.md",
        )
        lifecycle = Mock()
        fetcher = Mock()
        fetcher.fetch.return_value = raw_response

        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "canonical-facts.json"
            with (
                patch(
                    "src.api_doc_sync.fetch_artifact.load_config",
                    return_value=config,
                ),
                patch(
                    "src.api_doc_sync.fetch_artifact.ApplicationLifecycle",
                    return_value=lifecycle,
                ),
                patch(
                    "src.api_doc_sync.fetch_artifact.OpenAPIFetcher",
                    return_value=fetcher,
                ),
            ):
                run("config.yml", directory, str(output_path))

            artifact_bytes = output_path.read_bytes()
            artifact_text = artifact_bytes.decode("utf-8")
            model = deserialize_canonical_facts_artifact(artifact_bytes)
            self.assertNotEqual(artifact_bytes, raw_response)
            self.assertNotIn("private-raw-response-sentinel", artifact_text)
            self.assertNotIn("x-raw-response-sentinel", artifact_text)
            self.assertEqual(model.operations[0].path, "/health")

            app_root = Path(directory) / "pr-app"
            baseline_root = Path(directory) / "baseline"
            candidate_docs = app_root / "docs" / "api.md"
            baseline_docs = baseline_root / "docs" / "api.md"
            candidate_docs.parent.mkdir(parents=True)
            baseline_docs.parent.mkdir(parents=True)
            generated_markdown = render_markdown(model)
            candidate_docs.write_text(generated_markdown, encoding="utf-8")
            baseline_docs.write_text(generated_markdown, encoding="utf-8")

            report_dir = Path(directory) / "report-artifact"
            report_dir.mkdir()
            report_path = report_dir / "api-doc-sync-report.json"
            patch_path = report_dir / "docs-api.patch"
            with patch(
                "src.api_doc_sync.cli.load_config",
                return_value=config,
            ):
                exit_code = main(
                    [
                        "--config",
                        "config.yml",
                        "--app-root",
                        str(app_root),
                        "--baseline-root",
                        str(baseline_root),
                        "--canonical-model-file",
                        str(output_path),
                        "--report",
                        str(report_path),
                        "--patch",
                        str(patch_path),
                    ]
                )

            self.assertEqual(exit_code, 0)
            self.assertEqual(
                sorted(path.name for path in report_dir.iterdir()),
                ["api-doc-sync-report.json", "docs-api.patch"],
            )
            for artifact_path in (output_path, report_path, patch_path):
                self.assertNotIn(
                    "private-raw-response-sentinel",
                    artifact_path.read_text(encoding="utf-8"),
                )

        lifecycle.start_and_wait.assert_called_once()
        lifecycle.stop.assert_called_once()


if __name__ == "__main__":
    unittest.main()
