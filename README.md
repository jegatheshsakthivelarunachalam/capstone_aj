# API Documentation Sync

An automated API documentation quality gate for real-world development workflows. It detects when an application's live OpenAPI contract changes but its committed API documentation is not updated.

## How it works

1. A developer changes an API endpoint or schema.
2. The developer raises a GitHub pull request.
3. GitHub Actions starts the application and retrieves its OpenAPI specification.
4. The documentation sync engine generates candidate Markdown documentation.
5. The engine compares the candidate against the committed documentation baseline.
6. If semantic drift is detected, the PR check fails and a report and patch are produced.
7. The developer reviews and updates the API documentation before merging.

**Expected outcomes:**
- No API/documentation drift: check passes.
- API changes without matching documentation updates: drift is reported and the check fails.

## Project structure

- `src/api_doc_sync/` — documentation synchronization engine.
- `tests/` — unit and integration tests.
- `tests/integration/mock_app.py` — sample API application for integration testing.
- `tests/fixtures/` — reusable OpenAPI and test fixtures.
- `docs/api.md` — committed API documentation baseline.
- `.github/workflows/` — GitHub Actions workflows.
- `.github/doc-sync.yml` — application and OpenAPI configuration.
- `build/` — generated reports and patch outputs.

## Requirements

- Python 3.10 or later
- PyYAML
- Network access to the configured OpenAPI endpoint
- GitHub Actions for pull-request checks and reporting

## Installation

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Configuration

Configure `.github/doc-sync.yml`:

```yaml
startup_command: "python tests/integration/mock_app.py --port 8000 --mode success"
openapi_url: "http://127.0.0.1:8000/openapi.json"
output_path: "docs/api.md"
health_check_url: "http://127.0.0.1:8000/health"
shell: "pwsh"
```

## Run locally

```powershell
python -m api_doc_sync --help
```

Run the configured synchronization process:

```powershell
python -m api_doc_sync --config .github/doc-sync.yml --report build/report.json --patch build/docs-api.patch
```

## GitHub pull-request workflow

The automated workflow:

- Runs for configured API-related file changes.
- Retrieves and validates the OpenAPI specification.
- Compares generated documentation with the committed baseline.
- Detects semantic changes rather than formatting-only differences.
- Fails the PR check when documentation drift is detected.
- Produces a JSON report and unified-diff patch.
- Publishes a summary-only PR comment through the reporting workflow.
- Does not automatically commit or push generated documentation.

See [API Sync Usage](docs/api-sync-usage.md) for configuration and security details.

## Security

Supported authentication modes include `none`, `bearer`, `basic`, `api_key`, and `oauth2_client_credentials`.

Credentials must be supplied through trusted environment variables or OIDC. Secret values must not be committed to configuration or exposed in reports.

The PR workflow uses `pull_request`. Since PR changes can affect workflow behavior, this must not be treated as a fully trusted verification boundary. See the security documentation for the limitations and required protections.

## Tests

Run the test suite:

```powershell
python -m pytest -q
```

## Supporting utility: Technical Profile Generator

The repository also retains a Technical Profile generator under `src/doc_sync_capstone/`.

It reads public GitHub repository information and generates a local Markdown technical profile. It is a supporting utility, separate from the API Documentation Sync engine.

## AI-assisted SDLC Orchestration

The repository includes a GitHub Copilot SDLC Orchestrator and specialist agents to support requirements analysis, architecture, implementation planning, code review, testing, and documentation.

Human approval is required at defined SDLC gates. External actions such as committing, pushing, merging, deployment, and publishing require separate approval.

See [SDLC Orchestration](docs/sdlc-orchestration.md) for details.

## Documentation

Refer to the `docs/` directory for requirements, architecture, design reviews, implementation planning, verification evidence, and usage guidance.
