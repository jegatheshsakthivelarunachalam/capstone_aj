import unittest
from pathlib import Path

import yaml


WORKFLOW_DIR = Path(".github/workflows")


class WorkflowTests(unittest.TestCase):
    def test_pull_request_build_is_read_only_and_uses_trusted_engine(self):
        workflow_path = WORKFLOW_DIR / "api-doc-sync.yml"
        workflow_text = workflow_path.read_text(encoding="utf-8")
        workflow = yaml.safe_load(workflow_text)
        triggers = workflow.get("on", workflow.get(True))

        self.assertEqual(list(triggers), ["pull_request"])
        self.assertEqual(
            triggers["pull_request"]["paths"],
            [
                "src/**",
                "app/**",
                "openapi/**",
                "docs/api.md",
                ".github/doc-sync.yml",
                ".github/workflows/api-doc-sync-report.yml",
                ".github/workflows/api-doc-sync.yml",
                "package.json",
                "pom.xml",
                "requirements.txt",
                "tests/integration/mock_app.py",
            ],
        )
        self.assertNotIn("workflow_dispatch", triggers)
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
        self.assertIn("github.event.pull_request.base.sha", workflow_text)
        self.assertIn("baseline", workflow_text)
        self.assertIn("github.event.pull_request.head.sha", workflow_text)
        self.assertIn("github.event.pull_request.head.repo.full_name", workflow_text)
        self.assertIn("--baseline-root baseline", workflow_text)
        self.assertNotIn("pull_request_target:", workflow_text)
        self.assertNotIn("git push", workflow_text)
        self.assertNotIn("git commit", workflow_text)
        self.assertNotIn("reporting:", workflow_text)
        self.assertNotIn("openapi-spec", workflow_text)
        self.assertNotIn("build/openapi.json", workflow_text)
        self.assertNotIn("path: build/\n", workflow_text)
        self.assertEqual(
            list(workflow["jobs"]),
            ["fetch-openapi", "analyze-docs"],
        )

        fetch_job = workflow["jobs"]["fetch-openapi"]
        analysis_job = workflow["jobs"]["analyze-docs"]
        self.assertNotIn("if", fetch_job)
        self.assertNotIn("if", analysis_job)
        for job in (fetch_job, analysis_job):
            trusted_checkout = next(
                step
                for step in job["steps"]
                if step.get("name") == "Checkout trusted API sync engine"
            )
            self.assertEqual(
                trusted_checkout["with"]["ref"],
                "${{ github.event.repository.default_branch }}",
            )
            self.assertFalse(trusted_checkout["with"]["persist-credentials"])

        fetch_steps = fetch_job["steps"]
        engine_check_index = next(
            index
            for index, step in enumerate(fetch_steps)
            if step.get("name") == "Check trusted engine canonical artifact support"
        )
        fetch_openapi_index = next(
            index
            for index, step in enumerate(fetch_steps)
            if step.get("name") == "Start PR application and fetch OpenAPI"
        )
        engine_check = fetch_steps[engine_check_index]
        self.assertLess(engine_check_index, fetch_openapi_index)
        self.assertIn("deserialize_canonical_facts_artifact", engine_check["run"])
        self.assertIn("build_arg_parser", engine_check["run"])
        self.assertIn("--canonical-model-file", engine_check["run"])

        self.assertEqual(fetch_job["permissions"], {"contents": "read"})
        self.assertEqual(analysis_job["permissions"], {"contents": "read"})

        self.assertIn("python -m api_doc_sync.fetch_artifact", workflow_text)
        self.assertIn("--output build/canonical-facts.json", workflow_text)
        self.assertIn("name: api-doc-sync-facts", workflow_text)
        validate_facts_step = next(
            step
            for step in fetch_job["steps"]
            if step.get("name") == "Validate canonical facts before upload"
        )
        facts_upload_step = next(
            index
            for index, step in enumerate(fetch_job["steps"])
            if step.get("name") == "Upload canonical API facts"
        )
        validate_facts_index = next(
            index
            for index, step in enumerate(fetch_job["steps"])
            if step.get("name") == "Validate canonical facts before upload"
        )
        self.assertLess(validate_facts_index, facts_upload_step)
        self.assertIn(
            "deserialize_canonical_facts_artifact",
            validate_facts_step["run"],
        )
        self.assertEqual(analysis_job["needs"], "fetch-openapi")
        self.assertIn(
            "--canonical-model-file build/facts/canonical-facts.json",
            workflow_text,
        )
        self.assertIn("--config .github/doc-sync.yml", workflow_text)

        upload_steps = [
            step
            for job in workflow["jobs"].values()
            for step in job["steps"]
            if step.get("uses", "").startswith("actions/upload-artifact@")
        ]
        self.assertEqual(len(upload_steps), 2)
        facts_upload = upload_steps[0]["with"]
        report_upload = upload_steps[1]["with"]
        self.assertEqual(facts_upload["name"], "api-doc-sync-facts")
        self.assertEqual(facts_upload["path"], "build/canonical-facts.json")
        self.assertEqual(facts_upload["retention-days"], 1)
        self.assertEqual(report_upload["name"], "api-doc-sync-report")
        self.assertEqual(
            [line.strip() for line in report_upload["path"].splitlines() if line.strip()],
            [
                "build/api-doc-sync-report.json",
                "build/docs-api.patch",
            ],
        )
        self.assertEqual(report_upload["retention-days"], 5)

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
        self.assertIn("candidate_missing", workflow_text)
        self.assertIn("Trusted baseline drift", workflow_text)
        self.assertIn("parsed.missing_fact_count > 0", workflow_text)
        self.assertIn("parsed.changed_fact_group_count", workflow_text)
        self.assertIn("parsed.format_version === 1", workflow_text)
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
        self.assertNotIn("report.changes", workflow_text)
        self.assertNotIn("report.missing_facts", workflow_text)
        self.assertEqual(workflow_text.count("continue-on-error: true"), 1)
        self.assertIn("reportInvalid = true", workflow_text)
        self.assertIn("core.setFailed", workflow_text)

    def test_reporter_aggregate_drift_is_baseline_or_candidate(self):
        workflow_text = (
            WORKFLOW_DIR / "api-doc-sync-report.yml"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "parsed.has_drift ===\n"
            "                      (parsed.baseline_has_drift || parsed.candidate_has_drift)",
            workflow_text,
        )
        self.assertNotIn(
            "parsed.has_drift === parsed.candidate_has_drift",
            workflow_text,
        )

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
        self.assertIn("fetch-openapi", workflow["jobs"])
        self.assertIn("analyze-docs", workflow["jobs"])
        self.assertIsInstance(reporter, dict)
        self.assertIn("jobs", reporter)
        self.assertIn("report", reporter["jobs"])
        self.assertIsInstance(config, dict)
        self.assertIn("startup_command", config)
        self.assertIn("openapi_url", config)
        self.assertIn("output_path", config)


if __name__ == "__main__":
    unittest.main()
