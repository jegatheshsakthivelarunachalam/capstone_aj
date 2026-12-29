# API Documentation Sync Usage

## Configuration

Create or update `.github/doc-sync.yml`:

```yaml
startup_command: "python app.py"
openapi_url: "http://127.0.0.1:8000/openapi.json"
output_path: "docs/api.md"
health_check_url: "http://127.0.0.1:8000/health"
shell: "pwsh"

auth:
  mode: "none"
  secret_names: {}

environment_overrides:
  openapi_url: "DOC_SYNC_OPENAPI_URL"
  health_check_url: "DOC_SYNC_HEALTH_CHECK_URL"
```

`output_path` must be a repository-relative Markdown path. The initial approved
output is `docs/api.md`.

Environment overrides affect only non-secret configuration values. Secret names
may be mapped in configuration, but credential values must come from GitHub
Actions secrets or OIDC-provided environment values.

## Authentication examples

Bearer:

```yaml
auth:
  mode: "bearer"
  secret_names:
    token: "OPENAPI_BEARER_TOKEN"
```

Basic:

```yaml
auth:
  mode: "basic"
  secret_names:
    username: "OPENAPI_BASIC_USERNAME"
    password: "OPENAPI_BASIC_PASSWORD"
```

API key:

```yaml
auth:
  mode: "api_key"
  header_name: "X-API-Key"
  secret_names:
    header_value: "OPENAPI_API_KEY"
```

OAuth2 client credentials:

```yaml
auth:
  mode: "oauth2_client_credentials"
  token_url: "https://auth.example.com/oauth/token"
  scopes: ["read:api"]
  secret_names:
    client_id: "OAUTH_CLIENT_ID"
    client_secret: "OAUTH_CLIENT_SECRET"
```

Fork pull requests do not receive repository secrets. The workflow fails
explicitly if an authenticated mode requires unavailable credentials.

## Local execution

Install dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
```

Run the CLI:

```powershell
python -m api_doc_sync --config .github/doc-sync.yml --report build/report.json --patch build/docs-api.patch
```

Or use the configured console script:

```powershell
api-doc-sync --help
```

## Pull-request behavior

> **Temporary Stage 1 pause:** The automatic `pull_request` trigger is disabled
> until canonical artifact support is merged into `main`. The workflow is
> dispatch-only, and its jobs remain gated to `pull_request`, so a manual
> dispatch skips the build without fetching OpenAPI or uploading artifacts.
> The protected `workflow_run` reporter and its security validations are
> unchanged. Restore the PR trigger only after the canonical-support engine is
> available on `main`.

When enabled, the pull-request build uses separate, read-only fetch and
analysis jobs. It checks out the API sync engine from the protected default
branch, the baseline from the PR base revision, and the application separately
under `pr-app`. Checkout credentials are not persisted, and neither job has
PR-write permissions.

The fetch job keeps the raw OpenAPI response in memory and uploads only the
versioned, validated `canonical-facts.json` as the one-day
`api-doc-sync-facts` artifact. The analysis job uploads exactly
`api-doc-sync-report.json` and `docs-api.patch` in the five-day
`api-doc-sync-report` artifact; it does not upload the whole build directory
or the raw OpenAPI document. Canonical facts and the generated patch remain
API-derived and potentially sensitive. Use only the public mock API for hosted
demonstrations.

Commenting is handled by
[api-doc-sync-report.yml](../.github/workflows/api-doc-sync-report.yml), a
`workflow_run` workflow loaded from the default branch. It does not check out
or execute PR code. It enforces a 10 MB limit and strict report schema, and uses
only bounded status/count fields and GitHub-generated links. The artifact is
still untrusted input; it is never executed, and the comment is summary-only.
Require review for changes to `.github/workflows/api-doc-sync.yml` and
configure repository branch protection to require the **API Documentation
Sync** check. The reporter comment is informational and does not replace that
required check.

After Stage 1, the workflow will run on matching pull-request file changes and:

1. starts the configured application;
2. waits up to 5 minutes for health/OpenAPI readiness;
3. fetches and validates the OpenAPI response in memory;
4. extracts allowlisted canonical facts and transfers only those facts between
   the isolated jobs;
5. renders candidate facts and compares PR documentation with the committed
   baseline;
6. uploads the explicit summary report and unified-diff patch for 5 days;
7. fails the pull-request check when the PR candidate drifts;
8. lets the protected reporter update one summary-only PR comment.

The workflow never commits or pushes generated documentation.

## Security

- Never store credential values in `.github/doc-sync.yml`.
- Never pass credentials through `startup_command` or process arguments.
- Raw response bodies and authorization headers are not printed, written to a
  workflow file, or uploaded.
- The canonical transfer artifact has a strict versioned field allowlist,
  type validation, and size/nesting limits.
- Pattern-based redaction is defense in depth, not a guarantee: canonical
  facts, generated Markdown, and the documentation patch may contain sensitive
  API-derived information.
- External `$ref` values are not fetched.
- Fork build jobs use read-only repository permissions.
