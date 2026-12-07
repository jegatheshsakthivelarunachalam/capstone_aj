import unittest
from pathlib import Path

import yaml


WORKFLOW_DIR = Path(".github/workflows")


class WorkflowTests(unittest.TestCase):
    def test_pull_request_build_is_read_only_and_uses_trusted_engine(self):
        workflow_path = WORKFLOW_DIR / "api-doc-sync.yml"
        workflow_text = workflow_path.read_text(encoding="utf-8")
        workflow = yaml.safe_load(workflow_text)

        self.assertIn("pull_request:", workflow_text)
        self.assertIn("windows-latest", workflow_text)
        self.assertIn("contents: read", workflow_text)
        self.assertNotIn("pull-requests: write", workflow_text)
        self.assertNotIn("checks: write", workflow_text)
        self.assertIn("persist-credentials: false", workflow_text)
        self.assertIn("python -m pip install -e .", workflow_text)
        self.assertNotIn("python -m pip install -e pr-app", workflow_text)
        self.assertIn("python -m api_doc_sync", workflow_text)
        self.assertIn("retention-days: 5", workflow_text)
        self.assertIn("github.event.repository.default_branch", workflow_text)
        self.assertIn("tests/integration/mock_app.py", workflow_text)
        self.assertIn("github.event.pull_request.base.sha", workflow_text)
        self.assertIn("baseline", workflow_text)
        self.assertIn("github.event.pull_request.head.sha", workflow_text)
        self.assertIn("github.event.pull_request.head.repo.full_name", workflow_text)
        self.assertIn('--app-root "pr-app"', workflow_text)
        self.assertIn('--baseline-root "baseline"', workflow_text)
        self.assertIn(".github/workflows/api-doc-sync-report.yml", workflow_text)
        self.assertNotIn("pull_request_target:", workflow_text)
        self.assertNotIn("git push", workflow_text)
        self.assertNotIn("git commit", workflow_text)
        self.assertNotIn("reporting:", workflow_text)
        self.assertEqual(
            list(workflow["jobs"]),
            ["api-doc-sync"],
        )
        build_job = workflow["jobs"]["api-doc-sync"]
        self.assertEqual(build_job["permissions"], {"contents": "read"})
        self.assertIn("github.event.pull_request.base.sha", workflow_text)
        self.assertIn("github.event.pull_request.head.sha", workflow_text)
        self.assertIn("--baseline-root", workflow_text)
        self.assertIn("--app-root", workflow_text)
        self.assertIn("--report", workflow_text)
        self.assertIn("--patch", workflow_text)
        self.assertIn("--protected-config", workflow_text)
        self.assertIn(
            'Join-Path $env:GITHUB_WORKSPACE "baseline/.github/doc-sync.yml"',
            workflow_text,
        )
        self.assertNotIn("openapi-spec", workflow_text)
        self.assertNotIn("fetch-openapi", workflow_text)
        self.assertNotIn("analyze-docs", workflow_text)
        self.assertIn("api-doc-sync-report.json", workflow_text)
        self.assertIn("docs-api.patch", workflow_text)

        trusted_checkout = next(
            step
            for step in build_job["steps"]
            if step.get("name") == "Checkout protected API sync engine"
        )
        self.assertEqual(
            trusted_checkout["with"]["ref"],
            "${{ github.event.repository.default_branch }}",
        )
        self.assertNotIn("path", trusted_checkout["with"])
        baseline_checkout = next(
            step
            for step in build_job["steps"]
            if step.get("name") == "Checkout pull-request base documentation"
        )
        self.assertEqual(
            baseline_checkout["with"]["ref"],
            "${{ github.event.pull_request.base.sha }}",
        )
        self.assertEqual(baseline_checkout["with"]["path"], "baseline")
        self.assertIn(
            "--config \"pr-app/.github/doc-sync.yml\"",
            workflow_text,
        )

    def test_protected_workflow_run_reporter_validates_artifact_and_only_summarizes(self):
        workflow_path = WORKFLOW_DIR / "api-doc-sync-report.yml"
        workflow_text = workflow_path.read_text(encoding="utf-8")
        workflow = yaml.safe_load(workflow_text)
        triggers = workflow.get("on", workflow.get(True))

        self.assertIn("workflow_run:", workflow_text)
        self.assertEqual(
            triggers["workflow_run"]["workflows"],
            ["API Documentation Sync"],
        )
        self.assertEqual(
            triggers["workflow_run"]["types"],
            ["completed"],
        )
        self.assertIn("github.event.workflow_run.event == 'pull_request'", workflow_text)
        self.assertNotIn("actions/checkout", workflow_text)
        self.assertNotIn("pull_request_target:", workflow_text)
        self.assertIn("actions: read", workflow_text)
        self.assertIn("baseline_has_drift", workflow_text)
        self.assertIn("candidate_has_drift", workflow_text)
        self.assertIn(
            "parsed.has_drift ===",
            workflow_text,
        )
        self.assertIn(
            "parsed.baseline_has_drift || parsed.candidate_has_drift",
            workflow_text,
        )
        self.assertIn("candidate_missing", workflow_text)
        self.assertIn("Trusted baseline drift", workflow_text)
        self.assertIn("parsed.missing_facts.length > 0", workflow_text)
        self.assertIn("issues: write", workflow_text)
        self.assertIn("pull-requests: write", workflow_text)
        self.assertIn("10 * 1024 * 1024", workflow_text)
        self.assertIn("Number.isSafeInteger", workflow_text)
        self.assertIn("api-doc-sync-report.json", workflow_text)
        self.assertIn("listWorkflowRunArtifacts", workflow_text)
        self.assertIn("Suggested patch", workflow_text)
        self.assertIn('comment.user.login === "github-actions[bot]"', workflow_text)
        self.assertIn("Changed fact groups", workflow_text)
        self.assertIn("Missing facts", workflow_text)
        self.assertNotIn("Detected changes", workflow_text)
        self.assertNotIn("appendList", workflow_text)
        self.assertNotIn("report.changes", workflow_text)
        self.assertEqual(workflow_text.count("continue-on-error: true"), 1)
        self.assertIn("reportInvalid = true", workflow_text)
        self.assertIn("core.setFailed", workflow_text)

    def test_workflow_and_doc_sync_yaml_are_valid(self):
        workflow = yaml.safe_load(
            (WORKFLOW_DIR / "api-doc-sync.yml").read_text(encoding="utf-8")
        )
        reporter = yaml.safe_load(
            (WORKFLOW_DIR / "api-doc-sync-report.yml").read_text(
                encoding="utf-8"
            )
        )
        config = yaml.safe_load(
            Path(".github/doc-sync.yml").read_text(encoding="utf-8")
        )

        self.assertIsInstance(workflow, dict)
        self.assertIn("jobs", workflow)
        self.assertIn("api-doc-sync", workflow["jobs"])
        self.assertIsInstance(reporter, dict)
        self.assertIn("jobs", reporter)
        self.assertIn("report", reporter["jobs"])
        self.assertIsInstance(config, dict)
        self.assertIn("startup_command", config)
        self.assertIn("openapi_url", config)
        self.assertIn("output_path", config)


if __name__ == "__main__":
    unittest.main()
