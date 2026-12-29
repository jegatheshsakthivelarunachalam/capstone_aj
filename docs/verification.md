# Verification Evidence

## 1. Local automated test suite

Command:

```powershell
python -m unittest discover -s tests -v
```

Fresh validation result:

**178 tests passed**, exit code `0`.

This fresh full-suite result includes:

- **7 integration tests**.
- **28 Technical Profile tests**.

The suite covers the API Documentation Sync implementation, Technical Profile
functionality, configuration, OpenAPI processing, semantic drift detection,
reporting, security controls, and integration behavior.

This result is not a fresh execution of the earlier **162-test** or
**176-test** historical snapshots. The 162 and 176 counts remain historical
records and must not be presented as this run.

## 2. Python compilation

Command:

```powershell
python -m compileall -q src tests
```

Recorded result: **Passed.**

## 3. Git diff validation

Command:

```powershell
git diff --check
```

Recorded result: **Passed** in this remediation.

## 4. YAML validation

Command:

```powershell
python -c "import yaml, pathlib; files=['.github/workflows/api-doc-sync.yml','.github/workflows/api-doc-sync-report.yml','.github/doc-sync.yml']; [yaml.safe_load(pathlib.Path(f).read_text(encoding='utf-8')) for f in files]; print('YAML valid')"
```

Fresh validation result: **All Actions workflows and the sync configuration
YAML parsed successfully.**

## 5. Local API documentation drift demonstration

The mock application exposes:

- `GET /health`
- `GET /patients`
- A `Patient` schema with `patient_id`, `first_name`, `email`, and `phone` fields.

The generated drift report recorded:

- Added path: `/patients`
- Added operation: `GET /patients`
- Added schema: `Patient`
- Added schema fields: `email`, `first_name`, `patient_id`, and `phone`
- Changed fact groups: `paths`, `operations`, and `schemas`
- `has_drift`: `true`
- `missing_baseline`: `false`
- `missing_facts`: empty

The CLI returned exit code `1`, as expected when documentation drift is detected.

A separate clean-baseline scenario was also tested and returned exit code `0`.

## 6. Hosted GitHub Actions demonstration (before remediation)

Pull request:

[PR #4 Demo: Detect API documentation drift](https://github.com/jegatheshsakthivelarunachalam/capstone_aj/pull/4)

Recorded historical workflow behavior:

- **Generate and check API documentation:** Failed as expected because the demonstration intentionally introduces API documentation drift.
- **Report API documentation drift:** Succeeded.
- The pull-request comment displayed detailed changes, including `GET /patients` and the added `Patient` schema fields.

The historical demonstration validates drift detection and the former
reporting workflow only; it does not verify the current protected reporter.

PR #4 is intentionally a drift demonstration. It must not be merged as-is because it introduces deliberate drift.

## 7. GitHub Copilot SDLC assets

The repository includes:

- Project-wide Copilot instructions.
- Requirements Analyst agent.
- API Documentation Sync Engineer agent.
- SDLC Reviewer agent.
- Technical Profile Builder agent.
- Requirements, architecture, design review, implementation plan, implementation, PR description, and verification prompts.
- API Documentation Sync skill.
- GitHub Technical Profile skill.

These assets provide structured guidance for the development lifecycle. Their presence does not by itself prove that every agent, prompt, or skill was executed during implementation.

## 8. Known limitations and unresolved risks

1. **Workflow trust boundary:** The PR build uses read-only permissions and
   trusted default-branch engine code; write-capable reporting is isolated in a
   default-branch `workflow_run` workflow. Its input artifact remains
   untrusted. The reporter validates size/schema and only publishes bounded
   status/counts, but it does not independently recompute API facts. Require
   the API Documentation Sync check and maintainer review for changes to the
   PR build workflow before relying on its result.
2. **Fork pull requests:** Repository secrets are not available to fork pull
   requests. Comment delivery still depends on repository permission settings.
3. **No automatic documentation commits:** The system generates reports and patches but does not automatically commit or push generated documentation.
4. **Python version coverage:** Python 3.10 was not available for local verification. Refer to the hosted test workflow for its version-specific result.

## 9. Remediation follow-up

The approved remediation addressed request-body extraction, tags and declared
OpenAPI ordering, summary-only comments, missing-fact counts, and workflow
permissions/reporting isolation. It preserved compatibility with existing
metadata that has no tag or missing-fact fields.

Post-remediation checks actually executed:

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -v` | **178 passed** |
| `python -m unittest discover -s tests\integration -v` | **7 passed** |
| `python -m compileall -q src tests` | **Passed** |
| Parse both workflows and `.github/doc-sync.yml` with PyYAML | **Passed** |
| `git diff --check` | **Passed** |
| `git status -- docs/api.md src/doc_sync_capstone` | **No changes** |
| Hosted execution of the new protected reporter | **NOT VERIFIED** |

The 7 integration tests and 28 Technical Profile tests are subsets of the fresh
178-test full-suite result. The 162-test and 176-test counts are historical
snapshots and were not re-executed as part of this validation.

The committed API documentation baseline was not overwritten. No files under
`src/doc_sync_capstone/` were changed. No commit, push, merge, or PR was
created.

## 10. Overall verification status

The local remediation suite, integration tests, compilation, YAML validation,
and whitespace check passed. The updated GitHub Actions workflow has only been
validated locally; no hosted run of the protected reporter was available in
this remediation.

The earlier hosted PR demonstration confirms that the former build detected
intentional drift. The new protected reporter's hosted execution remains
**NOT VERIFIED**.

The remaining trust limitation is documented above: the report artifact is
untrusted and the PR build workflow can be changed by a contributor, so
repository branch protection and review policy are required.
