# Architecture: Automated API Documentation Sync

## 1. Purpose and scope

This architecture implements the approved requirements in
[requirements.md](./requirements.md). It provides a pull-request dry-run that
starts a locally running application, reads its live OpenAPI document,
generates a candidate `docs/api.md`, detects API documentation drift, and
reports the result without committing or pushing documentation.

The approved Patient API contract is a concrete API contract consumed by this
documentation workflow. It does not request a new patient-service
implementation. The requirements source is EPAM Knowledge Base page
3024974607, “Automated API Documentation Synchronization”.

The Patient API is the concrete contract documented and checked by this
workflow; this does not establish a production Patient API service in this
repository. The independent Technical Profile Generator remains in
`src/doc_sync_capstone/`.

## 2. Approved decisions and architecture principles

- The main pull-request workflow has one read-only Windows job for fetch and
  analysis. The protected `workflow_run` reporter remains a separate workflow.
- Only a sanitized summary and suggested patch are uploaded. Raw OpenAPI
  response content is not uploaded or included in artifacts.
- Baseline drift cannot be suppressed by PR-head documentation. Baseline and
  candidate drift are computed separately and either detected drift fails the
  required check.
- PR configuration supplies non-secret run settings. Protected base-branch
  configuration controls authentication policy, secret mappings, and
  credential-eligible destinations.
- `tests/integration/mock_app.py` remains an additional workflow trigger; it
  is not part of the FR-4 path list.
- Execute PR code with read-only repository permissions.
- Never pass secrets to PR code or command-line arguments.
- Do not use `pull_request_target` for untrusted PR execution.
- The Patient API contract is unauthenticated. The sync tool retains its
  separately configured authentication capabilities for other API sources.
- Do not invent OAuth2/OIDC provider details that are not configured.
- Use GitHub Actions and Python; avoid databases, queues, and external services.
- Keep modules small and responsibilities separate.
- Preserve all approved numeric limits and output filenames exactly.
- Never silently replace or expand an approved requirement.
- Never upload or retain the raw OpenAPI response as a workflow artifact.

## 3. Current Implementation

### 3.1 Applications and components

The API sync application is in `src/api_doc_sync/`. Its components include
configuration loading, application lifecycle management, OpenAPI retrieval
and parsing, fact extraction, Markdown generation, drift calculation, and
report/patch generation.

The Technical Profile Generator is separate. It reads public GitHub
repository metadata and selected files, then generates local Markdown. It
does not participate in API synchronization or implement the Patient API.
The declared runtime dependency is PyYAML; the implementation uses Python
standard-library JSON, HTTP, process, temporary-file, and diff facilities.

### 3.2 Current PR workflow

The current
[api-doc-sync.yml](../.github/workflows/api-doc-sync.yml) has two Windows jobs:

1. `fetch-openapi` checks out the trusted sync engine and PR application,
   starts the PR application, fetches and validates its OpenAPI document,
   writes the raw response to `build/openapi.json`, and uploads it as
   `openapi-spec` for one day.
2. `analyze-docs` downloads that artifact, checks out the trusted engine, base
   documentation, and PR documentation, then generates the report and patch.
   It uploads all of `build/` as `api-doc-sync-report` for five days.

The second upload can consequently contain the downloaded raw OpenAPI
document. A separate protected
[api-doc-sync-report.yml](../.github/workflows/api-doc-sync-report.yml)
`workflow_run` workflow validates the report and creates or updates a
summary-only bot comment.

The current path filters include the approved FR-4 patterns and sync workflow
files. They also include `tests/integration/mock_app.py`, an additional
current trigger.

### 3.3 Current configuration, authentication, and drift behavior

The fetch job reads `pr-app/.github/doc-sync.yml`; the normal analysis path
reads `.github/doc-sync.yml` from the trusted-engine checkout. Fetch and
analysis can therefore use different configurations.

`src/api_doc_sync/config.py` supports no-auth, Bearer, Basic, API-key, and
OAuth2 client-credentials modes. The workflow does not wire credentials or
OIDC into the fetch path, and `src/api_doc_sync/fetch_artifact.py` supplies an
empty environment mapping to the fetcher. A credential sent to an OpenAPI
endpoint served by PR-controlled code would nevertheless be received by that
code.

`src/api_doc_sync/cli.py` computes baseline drift (live API versus base-commit
docs) and candidate drift (live API versus PR-head docs). The current exit
result is based on candidate drift; baseline drift is report-only, so
base-only drift can pass.

The Patient API appears in
[mock_app.py](../tests/integration/mock_app.py), a test fixture, not a
production service implementation.

## 4. Identified Gaps

| Gap | Current condition | Required architecture alignment |
|---|---|---|
| Raw OpenAPI exposure | The fetch job uploads `build/openapi.json`; the analysis job uploads all of `build/`. | Process the response within one job and upload only the sanitized report and patch. |
| Split workflow data handoff | Raw data is transferred between jobs as an artifact. | Combine fetch and analysis in one read-only PR job. |
| Drift gate | Candidate drift controls the current exit result; base-only drift can pass. The protected reporter also validates aggregate `has_drift` against `candidate_has_drift`, so it cannot represent baseline-only drift as the aggregate result. | Apply the approved baseline rule in section 8; report baseline and candidate results separately and validate aggregate drift as their logical OR. |
| Configuration mismatch | The two jobs may read different `.github/doc-sync.yml` files. | Use one validated effective configuration and separate PR settings from protected auth policy. |
| Credential boundary | Auth modes exist but workflow credentials are not wired; sending credentials to the PR app would expose them to PR-controlled code. | Permit credentials only for a trusted destination using protected policy; fail closed otherwise. |
| Patient API status | Confirmed operations and schema are in a mock fixture, not a production Patient service. | Treat the Patient API as test/mock contract data only. |
| Patient error/workflow details | Only confirmed success responses are documented. | Preserve exact 4xx/5xx contracts and patient business rules/workflows as unresolved. |

## 5. Proposed Target Architecture

```mermaid
flowchart LR
    PR[Pull Request] --> WF[Single read-only Windows sync job]

    subgraph ReadOnlyBuild[Fetch and analysis in one job]
        WF --> CFG[Configuration Loader]
        CFG --> LIFE[Application Lifecycle]
        LIFE --> APP[Local Application]
        APP --> OAS[Configured OpenAPI Endpoint]
        OAS --> FETCH[OpenAPI Fetcher]
        FETCH --> VAL[Validator and Extractor]
        VAL --> REF[Local $ref Resolver]
        REF --> MODEL[Canonical JSON Fact Model]
        MODEL --> MD[Markdown Generator]
        MD --> DRIFT[Semantic Drift Engine]
        BASE[Base-commit docs/api.md] --> DRIFT
        CANDIDATE[PR-head docs/api.md] --> DRIFT
    end

    DRIFT --> DIFF[Sanitized Unified Diff and Summary]
    DIFF --> ART[Five-day report and patch artifact]
    WF -->|workflow_run completed| REPORT[Protected Default-Branch Reporter]
    ART -->|validated summary data only| REPORT
    REPORT --> COMMENT[Summary-only PR Comment]
    DIFF --> CHECK[PR Check Result]
```

The single read-only PR job starts the application, fetches and processes its
live OpenAPI document, compares generated facts with base and PR-head
documentation, and emits only a sanitized report and patch. The raw OpenAPI
response remains in the job's temporary processing context and is not uploaded
as an artifact. The protected reporting component is isolated from PR code,
secret-bearing configuration, and raw OpenAPI content.

## 6. Security and trust boundaries

### 6.1 Fork pull requests

The workflow uses the `pull_request` event, never `pull_request_target`.

- A fork pull request does not receive repository secrets.
- The workflow does not grant PR code access to pull-request write permissions.
- Secret values and OIDC credentials are never exposed to PR-controlled code.
- A credentialed fetch is allowed only when protected policy establishes a
  trusted destination and keeps the credential unavailable to PR code. If
  that isolation cannot be guaranteed, the workflow fails closed.
- The workflow does not grant OIDC access to untrusted PR code.
- An unauthenticated local OpenAPI endpoint is the supported capstone mode.
- If authentication is required but secrets are unavailable, the workflow
  fails clearly; it does not run a guessed token flow.

The PR build job is read-only at the repository boundary. It sets
`contents: read`, checks out the sync engine from the protected default branch,
the baseline from the PR base commit, and the application and its
`.github/doc-sync.yml` from the PR head into separate paths. These checkouts
are used in the same job; the raw OpenAPI response is not transferred through
a GitHub artifact. The job does not persist checkout credentials or grant
PR-write permissions. Application startup must be treated as execution of
untrusted pull-request code.

Commenting is isolated in `api-doc-sync-report.yml`, a `workflow_run` workflow
loaded from the protected default branch. It does not check out or execute PR
code. It downloads only the named report artifact, enforces a size limit and a
strict schema, and uses only bounded status/count fields and GitHub-generated
links. The artifact remains untrusted data; no report values are executed or
rendered as API identifiers. Repository branch protection must require the
read-only API Documentation Sync check and require review for changes to
`.github/workflows/api-doc-sync.yml`, because the PR workflow can be modified
by the PR author and the reporter is informational.

### 6.2 Trusted configuration and secrets

- Repository secrets and OIDC values are never passed to `startup_command`.
- Credentials are not included in environment variables exported to all process
  descendants.
- Credentials are not passed through command-line arguments.
- PR configuration supplies non-secret run settings. Protected base-branch
  configuration governs auth mode, secret-name mappings, OAuth2 settings, and
  destinations permitted to receive credentials. PR changes cannot broaden
  or redirect credential access.
- The authentication adapter may use credentials only when preparing a
  request to a trusted destination. A credentialed request to the PR
  application or its local endpoint is rejected; the Patient API mock uses
  `auth.mode: none`.
- The current workflow does not wire credentials or OIDC into the fetch path.
  Until a protected credential context is available, a required credential
  results in a sanitized failure rather than an anonymous fallback.
- OAuth2 client-credentials support requires explicit provider configuration.
  OIDC is a credential source, not an implicit token endpoint, audience, or
  identity configuration.
- OIDC provider-specific values and the trusted execution context are not
  inferred here. An untrusted PR process must not receive OIDC credentials.
- Redirects must not cause credentials to be sent outside the protected
  destination policy.
- Raw OpenAPI response bodies and authorization headers are not logged.
- Generated Markdown, unified diffs, PR comments, and workflow logs pass a
  redaction and allowlisted-output boundary.
- Raw OpenAPI response bodies are not uploaded or included in artifacts.

### 6.3 PR reporting

PR comments require `issues: write` and `pull-requests: write`. These
permissions are held only by the protected `workflow_run` reporter, not by the
PR build.

The reporter must therefore:

- validate a bounded report artifact and fail visibly if it is missing or
  invalid;
- show a failure when the originating workflow failed and never alter its
  required check result;
- retain the failing check and patch artifact when artifact upload is
  available;
- include only path/schema/missing-fact counts and workflow/artifact links in
  comments;
- never include endpoint identifiers, raw specs, authorization values, or
  startup command output in comments.

The reporter must not receive repository secrets, raw OpenAPI response content,
or a PR-controlled startup process environment.

## 7. Component design

### 7.1 GitHub Actions workflow

The workflow is activated for pull requests matching the approved path filters:

- `src/**`
- `app/**`
- `openapi/**`
- `docs/api.md`
- `.github/doc-sync.yml`
- `package.json`
- `pom.xml`
- `requirements.txt`
- `.github/workflows/api-doc-sync.yml`
- `.github/workflows/api-doc-sync-report.yml`
- `tests/integration/mock_app.py` (additional trigger)

Responsibilities:

- check out the protected default-branch sync engine, PR base documentation,
  and PR application separately within the single read-only job;
- configure read-only build permissions;
- load one validated effective configuration; use PR configuration only for
  non-secret run settings and protected base-branch configuration for
  credential policy;
- start the application;
- fetch and process the live OpenAPI document in the same job;
- fail on drift;
- upload only the sanitized report and suggested patch for 5 days for the
  protected reporter, using an explicit file allowlist rather than all of
  `build/`.

The workflow never commits or pushes `docs/api.md`. It must not upload the raw
OpenAPI response as an intermediate artifact. The artifact contains only the
bounded summary and sanitized patch; it excludes the raw specification,
candidate Markdown, canonical model, and unbounded logs. If a patch cannot be
sanitized without becoming misleading, withhold it and report a safe failure
instead of uploading sensitive or misleading content.

### 7.2 Configuration loader

The loader reads `.github/doc-sync.yml` and validates:

- required `startup_command`;
- required absolute `openapi_url`;
- required `output_path`;
- optional `health_check_url`;
- optional shell selection;
- optional environment-variable overrides;
- optional authentication mapping.

The configuration contains no credential values; it may contain only
environment-variable or secret-name references in the approved mapping.
Non-secret PR settings are validated once and shared by readiness, retrieval,
generation, and output-path handling. Protected base-branch configuration is
the authority for authentication policy and credential-eligible destinations.
PR settings cannot change those protected values.
The workflow reads non-secret run settings from the PR version and reads the
credential policy and secret mapping from the protected base-branch version.

```yaml
startup_command: "application-specific command"
openapi_url: "http://localhost:<port>/openapi.json"
output_path: "docs/api.md"
```

Environment overrides may replace non-secret configuration. Secret mapping is
not required for the initial unauthenticated implementation.

### 7.3 Application lifecycle

The lifecycle component starts `startup_command` with the configured shell and
starts readiness polling.

Readiness:

1. use `health_check_url` when configured;
2. otherwise poll `openapi_url`;
3. stop after the approved 5-minute startup timeout;
4. always terminate the process and clean temporary resources.

Cleanup must terminate the complete process tree, not only the shell process
that launched it. On Windows, this may require a process job or explicit
process-tree termination. Cleanup is exception-safe and runs after startup
failures, readiness failures, fetch failures, and successful checks. Cleanup
tests must cover ordinary exit, timeout, and an application that spawns a
child process.

The application process is unprivileged and receives no elevated PR write
permission. It may receive only the declared non-secret environment needed by
the application.

Process output is truncated and filtered. The component does not print secret
values or raw endpoint content.

### 7.4 OpenAPI fetcher

The fetcher:

- accepts only absolute HTTP or HTTPS URLs;
- sends `Accept: application/json, application/yaml`;
- allows 180 seconds per request;
- makes four total requests: one initial request and three retries;
- waits one fixed second between attempts;
- accepts JSON and YAML OpenAPI responses;
- streams response data with a cumulative limit of 10 MB plus one byte;
- rejects a response when the limit is exceeded before JSON/YAML parsing;
- supports no-auth, Bearer, Basic, API-key, and OAuth2 client credentials.

Authentication support is implemented through one small authentication
adapter with explicit modes:

- `none`: no authorization header;
- `bearer`: configured Bearer token;
- `basic`: configured username and password;
- `api_key`: configured header name and value;
- `oauth2_client_credentials`: token endpoint, client identity, and scope,
  obtained from trusted repository secrets or OIDC only.

The standard secret-name mapping is read from protected base-branch
configuration. Credential values are supplied only to the fetch component in
the approved secrets/OIDC context, never to the PR-controlled startup command
or command-line arguments. Authenticated requests are permitted only to the
protected destination policy; credentials are never sent to the PR app.
OAuth2/OIDC provider-specific values must be explicitly configured; the
architecture does not invent a token endpoint, audience, identity, or OIDC
execution context.

For fork pull requests, no repository credential is available. If a
credentialed request cannot run in an approved trusted context, the workflow
fails with a sanitized configuration/authentication error instead of running
an anonymous fallback. The Patient API specifically uses `none`
authentication.

### 7.5 OpenAPI validator and extractor

The validator accepts OpenAPI 3.0 and 3.1 JSON/YAML.

Behavior:

- malformed JSON/YAML or unsafe root structure: fail closed;
- valid operations with invalid individual fields: render affected facts as
  `Not Found`;
- more than 500 paths: fail closed;
- more than 500 schemas: fail closed;
- more than 10 MB: fail closed;
- duplicate tags/IDs: preserve source data and mark ambiguous facts explicitly
  rather than guessing.

The extractor returns:

- path;
- HTTP method;
- top-level and operation tags;
- parameters;
- headers;
- request body;
- request body schema;
- response status;
- response schema.

Operation summaries are included when present. Missing summary, parameters,
request body, headers, response facts, and schemas are represented as
`Not Found` where required. Descriptions are retained as source facts when
present and escaped/redacted before rendering.

### 7.6 Local reference resolver

The resolver:

- follows local JSON pointer references only;
- does not fetch external `$ref` URLs;
- marks external references `Not Found`;
- allows no more than 6 resolution levels;
- detects circular references;
- stops before recursive expansion or exponential growth.

### 7.7 Canonical JSON fact model

The canonical model is an internal Python dataclass/dictionary. It represents
supported facts and explicit expected/invalid/unresolved missing facts. It is used for:

- deterministic Markdown generation;
- semantic drift comparison;
- path and schema counts;
- missing-fact reporting.

No separate JSON repository artifact is required or proposed. `docs/api.md`
remains the only committed API documentation output. Sanitized summary and
patch files are temporary workflow artifacts; the raw OpenAPI response is
never uploaded.

The Markdown document embeds deterministic HTML-comment metadata for the
canonical fact model. The metadata is generated from the same canonical model
as visible Markdown and contains the model/schema version plus stable
machine-readable API facts needed for inverse parsing. It must not contain
credentials, raw response bodies, or unredacted secret-like values.

The baseline parser and candidate renderer use the same canonical model and
metadata parser. That shared implementation prevents Markdown formatting and
whitespace from affecting semantic drift and prevents renderer/parser
divergence.

The model is illustrative:

```json
{
  "paths": [],
  "schemaCount": 0,
  "missingFacts": []
}
```

No JSON schema is committed as an additional artifact.

### 7.8 Markdown generator

The Markdown generator:

- writes `docs/api.md` or the configured `output_path`;
- preserves declared OpenAPI source order;
- documents methods, paths, parameters, headers, request bodies, and responses;
- writes `Not Found` for missing facts;
- escapes Markdown and HTML-sensitive text;
- limits output to 5 MB and 50,000 lines;
- fails if the candidate exceeds either approved limit.

It does not invent a summary, description, example, authentication detail,
schema name, or runtime fact.

### 7.9 Drift engine

The drift engine:

- reads committed `docs/api.md` from the pull request's base commit;
- generates a normalized candidate fact model;
- compares only supported API facts;
- ignores whitespace and formatting-only differences;
- detects endpoint, parameter, header, request-body, response, and schema drift;
- distinguishes changed facts from missing facts;
- produces a unified diff and summary counts.

Baseline drift is the difference between live generated facts and
`docs/api.md` at the PR base commit. Candidate drift is the difference between
live generated facts and `docs/api.md` at the PR head. The two comparisons are
reported separately. A candidate documentation update cannot suppress
baseline drift, and candidate drift cannot be hidden by a matching baseline.

The required check fails when either comparison detects drift, when either
required document is missing, or when required facts remain missing:

| Baseline drift | Candidate drift | Required check |
|---|---|---|
| No | No | Pass if required documents and facts are present |
| Yes | No | Fail; candidate documentation does not suppress baseline drift |
| No | Yes | Fail; PR-head documentation is inconsistent with live facts |
| Yes | Yes | Fail |

This is the approved strict-baseline interpretation. Its consequence is that a
PR may remain failing when it updates candidate documentation but the
base-commit documentation is still stale. The unified diff is generated
against the base-commit documentation for manual application.

Before canonical serialization, Markdown generation, unified-diff generation,
temp artifacts, logs, and PR reporting, redaction is applied consistently.
Candidate and baseline text may contain secret-like descriptions or schema
values; these values must be redacted before they reach any diff or report
artifact. The diff is an explicitly requested generated documentation patch,
not a raw response dump.

Missing base or PR-head `docs/api.md` is an explicit validation failure. The
workflow emits a sanitized failure summary and, if candidate generation
completes successfully, creates a replacement patch. Missing fields within
either document are compared using the same canonical fact representation.

### 7.10 GitHub reporting

The protected workflow-run reporting component:

- creates or updates one bot comment when permission is available;
- uses a stable hidden marker to identify its existing comment;
- includes only status, changed-fact group counts, path/schema/missing-fact
  counts, and links;
- validates the downloaded summary artifact's size, fields, and count ranges;
- accepts only the sanitized summary fields; the patch is linked as an
  artifact and is never embedded in the comment;
- does not check out or execute pull-request files or artifact content;
- links to the unified-diff artifact retained for 5 days;
- reports the originating workflow result without changing its check status;
- does not commit or push Markdown.

If the GitHub comment API is unavailable, the reporter workflow reports that
failure visibly. It cannot change the result of the original required
read-only sync check, whose pass/fail result is based on the approved baseline
and candidate comparisons. The report's aggregate drift status is true when
either comparison detects drift, and the reporter schema must validate that
relationship.

## 8. Technology selection

| Technology | Responsibility | Rationale |
|---|---|---|
| Python 3.10+ | CLI, parsing, generation, process control | Existing repository runtime and a small capstone implementation |
| Python standard library | JSON, `urllib` HTTP, subprocess, temp files, diff generation | Existing implementation; minimizes dependencies |
| `PyYAML` | YAML OpenAPI parsing | Required for JSON and YAML format support |
| `unittest` | Unit and security tests | Repository convention |
| GitHub Actions | PR trigger, runner, artifact, checks, protected summary reporter | Approved CI/CD platform |

The current `pyproject.toml` declares PyYAML as the runtime dependency. The
implementation uses Python standard-library JSON/HTTP/process facilities and
does not currently declare `jsonschema` or `requests`; this architecture does
not add either dependency.

Enterprise SDK or framework authentication libraries are not required for the
initial implementation.

## 9. Package and source boundaries

Existing Technical Profile code remains in `src/doc_sync_capstone/` and is not
deleted or replaced.

The API synchronization implementation uses a separate
`src/api_doc_sync/` package:

- `config.py`;
- `lifecycle.py`;
- `openapi.py`;
- `markdown.py`;
- `drift.py`;
- `github_report.py`.

The existing Technical Profile and new API synchronization entry points retain
separate responsibilities and output models.

The Technical Profile Generator remains an independent CLI flow: it reads
public GitHub repository metadata and selected files, sanitizes and summarizes
the evidence, and produces local Markdown. It does not execute repository
code, publish to Confluence, or participate in the Patient API sync workflow.

## 10. Runner selection

The approved requirements specify `windows-latest` for the API sync PR
application job. This architecture retains that runner and does not propose a
runner change. The protected `workflow_run` reporter may use its separately
configured runner; it does not start the application.

## 11. Pull-request data flow

```mermaid
sequenceDiagram
    actor Developer
    participant PR as Pull Request
    participant GHA as Read-only PR Workflow
    participant App as Local Application
    participant Core as Python Sync Pipeline
    participant Base as Base docs/api.md
    participant Candidate as PR docs/api.md
    participant GitHub as PR APIs
    participant Reporter as Protected workflow_run Reporter

    Developer->>PR: Push or update PR
    PR->>GHA: Trigger matching changed-file workflow
    GHA->>GHA: Check out trusted engine, PR app/config, and base docs separately
    GHA->>GHA: Load PR run settings and protected auth policy
    GHA->>App: Start startup_command
    GHA->>App: Poll health or OpenAPI endpoint for 5 minutes
    alt Application ready
        App->>Core: Serve live OpenAPI document at absolute URL
        Core->>Core: Fetch bounded document (up to four attempts)
        Core->>Core: Validate and extract supported facts
        Core->>Core: Resolve local refs up to depth 6
        Core->>Core: Render candidate Markdown in temporary processing context
        Core->>Base: Read base-commit docs/api.md
        Core->>Candidate: Read PR-head docs/api.md
        Core->>Core: Compare baseline and candidate facts separately
        alt Drift
            Core->>GHA: Return sanitized summary and unified diff
            GHA->>GitHub: Upload only report and patch for 5 days
            GHA->>GitHub: Fail PR check
            GHA->>Reporter: workflow_run completed
            Reporter->>Reporter: Validate size-limited summary artifact
            Reporter-->>GitHub: Update summary-only PR comment
        else No drift
            GHA->>GitHub: Pass PR check
            GHA->>Reporter: workflow_run completed
            Reporter->>Reporter: Validate size-limited summary artifact
            Reporter-->>GitHub: Update summary-only PR comment
        end
    else Startup or readiness failure
        GHA->>GitHub: Fail PR check with generic error
    end
    GHA->>App: Stop process and clean temp storage
```

The raw OpenAPI response is processed within the read-only build job; it is not
uploaded as an artifact or passed to the reporter. Only a sanitized summary
and suggested patch cross the reporter boundary.

API changes become documentation through this flow:

1. The PR changes application code/configuration.
2. The path filter starts the workflow.
3. The workflow starts the PR application without credentials.
4. The live OpenAPI document is fetched.
5. Supported facts are normalized.
6. Candidate `docs/api.md` is generated.
7. Base-commit and PR-head `docs/api.md` are compared fact-by-fact.
8. Drift produces a failing check and patch artifact.
9. The developer manually applies the suggested patch.

## 12. Error handling

| Failure | Response | Result |
|---|---|---|
| Application startup failure | Generic lifecycle error and cleanup | Fail |
| Readiness timeout after 5 minutes | Stop process and polling | Fail |
| OpenAPI unavailable | Four attempts exhausted; no raw body output | Fail |
| Authentication unavailable | Explicit configuration/error result | Fail |
| Malformed JSON/YAML | Fail closed | Fail |
| Unsafe root structure | Reject before extraction | Fail |
| Invalid operation field | Mark affected fact `Not Found` | Continue or drift |
| Missing `docs/api.md` | Missing-baseline error | Fail |
| Drift | Summary, unified diff, failing check | Fail |
| External `$ref` | Mark `Not Found`, no network call | Continue or drift |
| Circular or depth-6+ `$ref` | Stop resolution and mark affected fact | Continue or drift |
| Spec exceeds 10 MB | Fail before full parsing | Fail |
| More than 500 paths | Fail closed | Fail |
| More than 500 schemas | Fail closed | Fail |
| Markdown exceeds 5 MB/50,000 lines | Reject candidate | Fail |
| Artifact upload failure | Generic upload error | Fail |
| PR comment denied/API unavailable | Reporter workflow reports the failure; original check remains unchanged | Required check result remains based on baseline and candidate drift |
| Unexpected generation/write failure | Sanitized error and nonzero result | Fail |

Logs emit sanitized stage identifiers and meaningful error codes for
`startup`, `readiness`, `fetch`, `parse`, `extract`, `generate`, `drift`,
`artifact`, and `report`. Raw process output, OpenAPI response bodies,
authorization headers, and credential values are not included.

## 13. Reproducibility and temp-file safety

- Use a unique temp directory per workflow run.
- Store candidate Markdown, normalized facts, bounded logs, and unified diff
  only in that temp directory.
- Clean temporary content on success and exception paths.
- Do not accept temp paths outside repository/temp boundaries.
- Preserve source order and normalize facts deterministically.
- Ensure identical input/configuration produces identical candidate Markdown.
- Do not include timestamps or runner-specific values in generated Markdown.

## 14. Testing architecture

### 14.1 Mandatory unit tests

`unittest` tests cover:

- configuration loading and environment overrides;
- startup and shell selection;
- OpenAPI 3.0/3.1 JSON/YAML parsing;
- $ref depth, cycles, and external references;
- paths, methods, parameters, headers, request bodies, and responses;
- `Not Found`;
- Markdown generation and escaping;
- 10 MB, 500-path, 500-schema, 5 MB, and 50,000-line limits;
- semantic drift and missing-fact counts;
- unified diff and summary counts;
- secret redaction;
- Patient API contract facts and the unauthenticated API configuration;
- baseline and candidate drift failure semantics, including the four result combinations.

### 14.2 GitHub Actions smoke test

The workflow smoke test verifies:

- matching PR path filters;
- read-only PR permissions and protected workflow-run reporter permissions;
- read-only build permissions;
- no secret exposure to fork PR code;
- no credentials sent to the PR application;
- protected auth configuration cannot be overridden by PR configuration;
- Windows runner selection;
- startup and cleanup;
- unauthenticated local OpenAPI fetch;
- drift pass/fail;
- protected reporter summary comment behavior;
- patch artifact upload;
- no raw OpenAPI response artifact upload;
- use of the base-commit `docs/api.md` as the required drift baseline.

### 14.3 Mandatory security tests

- credentials cannot appear in Markdown, logs, comments, or diffs;
- authorization headers and raw response bodies are excluded;
- external $ref resolution performs no network call;
- cyclic/deep $ref resolution terminates;
- temporary files are cleaned;
- fork PR execution has no write permission or repository secret.

Integration and semantic-drift tests are optional unless separately approved.

## 15. Requirement traceability

| Requirement | Architecture component | Trace evidence |
|---|---|---|
| FR-1 | Configuration loader | Reads startup command, absolute URL, and output path |
| FR-2 | Configuration loader | Environment overrides for non-secret values |
| FR-3 | Application lifecycle | Configurable shell |
| FR-4 | GitHub Actions workflow | Approved pull-request path filters |
| FR-5 | Application lifecycle | Start app, 5-minute Windows runner startup |
| FR-6 | Application lifecycle | Health URL or OpenAPI readiness |
| FR-7 | OpenAPI fetcher | Absolute URL only |
| FR-8 | OpenAPI validator | JSON and YAML |
| FR-9 | OpenAPI validator | OpenAPI 3.0/3.1 |
| FR-10 | OpenAPI fetcher authentication adapter | no-auth, Bearer, Basic, API key, and OAuth2 modes |
| FR-11 | Trusted secret/config boundary | Secret names mapped in config; values from secrets/OIDC; never in PR code |
| FR-12 | OpenAPI fetcher | 180 seconds, four attempts, fixed 1-second delay |
| FR-13 | Extractor and Markdown generator | Four approved field groups |
| FR-14 | Extractor and renderer | `Not Found` |
| FR-15 | Local ref resolver | Depth 6, local-only, external marked Not Found |
| FR-16 | Validator | Fail closed or mark invalid operation fields |
| FR-17 | Markdown generator | Declared source order |
| FR-18 | Security boundary | No secrets/raw bodies in outputs |
| FR-19 | Drift engine | Compare generated facts with committed documentation; distinguish base and PR-head copies |
| FR-20 | Drift engine | Semantic fact comparison |
| FR-21 | Workflow/check reporting | Any detected baseline or candidate drift fails the required PR check |
| FR-22 | GitHub reporting | One comment only when permission is available |
| FR-23 | GitHub reporting | Workflow and artifact links |
| FR-24 | Drift reporter | Unified-diff patch |
| FR-25 | Artifact upload | 5-day retention |
| FR-26 | GitHub workflow permissions | Read-only build and protected summary reporting |
| PAC-FR-01 | Parser/extractor/model | Patient API OpenAPI version is 3.1.0 |
| PAC-FR-02 | Patient API contract in `docs/api.md` | GET /health, 200 OK; unspecified request/response facts remain Not Found |
| PAC-FR-03 | Patient API contract in `docs/api.md` | GET /patients, List patients, 200 Patient list, application/json array of Patient |
| PAC-FR-04 | Canonical model and renderer | Patient schema field names and types |
| PAC-FR-05 | Patient API configuration/contract | No authentication for the Patient API; sync tool auth modes remain independent |
| PAC-FR-06 | Patient API contract | No additional validation behavior is assumed |
| PAC-FR-07 | Patient API contract | No pagination, filtering, or sorting is assumed |
| PAC-FR-08 | Extractor and renderer | Missing Patient API facts remain Not Found |
| PAC-AC-01–06 | Workflow/API reference and focused tests | Verify version, routes, success facts, schema, and no inferred behavior |

## 16. Numeric limit verification

| Limit | Source | Handling |
|---|---|---|
| 10 MB raw OpenAPI | requirements.md NFR | Hard fetch/parser limit |
| 500 paths | requirements.md NFR | Reject the 501st path |
| 500 schemas | requirements.md NFR | Reject the 501st schema |
| $ref depth 6 | requirements.md NFR | Maximum resolver depth |
| 5 MB Markdown | requirements.md NFR | Hard renderer limit |
| 50,000 Markdown lines | requirements.md NFR | Hard renderer limit |
| 5-minute startup | requirements.md NFR | Hard readiness deadline |
| 180 seconds/request | requirements.md NFR | Fetch timeout |
| 4 total attempts | requirements.md FR-12 | Initial + three retries |
| 1-second retry delay | requirements.md FR-12 | Fixed delay |
| 5-day artifact retention | requirements.md FR-25 | Artifact action setting |

No proposed engineering default adds a mandatory limit.

## 17. Output verification

The approved repository output is `docs/api.md`. The architecture adds no
committed JSON artifact, additional Markdown document, or Confluence publish
step.

The unified diff is a workflow artifact rather than a repository file. The
workflow may upload a patch and create a conditional PR comment. It never
commits candidate documentation.

## 18. Unresolved requirements and boundaries

1. **Fork PR authentication:** Fork PRs cannot receive repository secrets.
   Authenticated OpenAPI access therefore cannot be guaranteed for fork PRs.
   The workflow fails explicitly when an authenticated mode has no credential.
2. **OAuth2/OIDC provider details:** FR-10/FR-11 specify a configurable
   authentication boundary, but workflow credential injection is not currently
   wired. Provider-specific token endpoint, audience, identity, and secret
   mapping values must be supplied through the approved trusted context; none
   are inferred here.
3. **Patient API error contract:** Standard 4xx/5xx handling may be required,
   but exact status codes, response schemas, and bodies for the Patient API
   remain unresolved. The API fetcher's HTTP error/retry behavior is separate
   from this API response contract.
4. **Patient API business behavior:** Business rules, workflows, and field
   constraints beyond the confirmed names and types remain unresolved.
5. **PR comment permissions:** The reporter requires the configured GitHub
   permissions. If unavailable, it reports its own failure; it cannot change
   the original sync check result.
6. **No hard overall timeout:** No extra job timeout is introduced.
7. **Internal JSON model:** It is not a required output artifact and will not
   be committed or uploaded as the raw OpenAPI response.

## 19. Patient API contract

The Patient API is the API content documented and checked by the sync pipeline;
this architecture does not create a patient-service implementation. The
contract is sourced from EPAM Knowledge Base page 3024974607,
“Automated API Documentation Synchronization”.

| Operation/schema | Confirmed contract |
|---|---|
| OpenAPI | Version 3.1.0 |
| `GET /health` | `200 OK`; parameters, request body, response headers, and response schema are not documented |
| `GET /patients` | Summary `List patients`; `200 Patient list`; `application/json` array whose items reference `Patient`; parameters and request body are not documented |
| `Patient` | Object with `patient_id: integer`, `first_name: string`, `email: string`, and `phone: string` |
| Authentication | None for this Patient API |
| Validation and list behavior | No additional validation rules, pagination, filtering, or sorting are confirmed |

The sync application's general support for Bearer, Basic, API-key, and OAuth2
client-credentials modes is independent of the Patient API's no-auth contract.
Any unspecified fact is represented as `Not Found`, not inferred.

Standard 4xx/5xx handling may be required, but exact statuses, schemas, and
bodies are intentionally unresolved. Patient business rules, workflows, and
further field constraints are also intentionally unresolved. The mock API in
`tests/integration/mock_app.py` is a test fixture representing the confirmed
OpenAPI facts; it is not evidence that a production Patient API server is
implemented in this repository.

## 20. Implementation status against target

These are differences between the approved requirements/target architecture
and the implementation reviewed for this document. They are recorded for
architecture and implementation planning; this architecture update does not
modify implementation files.

| Gap | Current evidence | Required architectural alignment |
|---|---|---|
| Raw OpenAPI artifact | The current PR workflow uploads `build/openapi.json` as `openapi-spec` for one day. | Process the live response in the read-only build job and transfer only the sanitized report and patch; do not upload the raw response. |
| Drift check result | The CLI computes baseline and candidate drift, but its exit code is based on candidate drift. A stale base baseline alone can therefore pass. The reporter currently checks aggregate `has_drift` against `candidate_has_drift`. | Fail the required check when either baseline or candidate drift is detected; report both separately and set aggregate drift to their logical OR. |
| Authentication wiring | Config and authentication adapter types exist, but the workflow does not provide secrets/OIDC credentials; the artifact-fetch path uses an empty environment mapping. | Supply only approved mapped credentials to the fetch component in permitted contexts; do not pass them to PR application code. |
| Declared dependencies | `pyproject.toml` declares PyYAML; `requests` and `jsonschema` are not declared and the implementation uses standard-library HTTP/JSON utilities. | Document the actual dependency set; do not imply undeclared packages are in use. |
| Reporter failure policy | Existing architecture text gives conflicting guidance on comment API failures. | Keep reporter failure visible in its workflow while leaving the required sync-check result unchanged. |
| Patient API authentication fact | The Patient API fixture has no security requirement, but the canonical model does not represent API security declarations. | Keep `auth.mode: none` for the Patient API and verify the source contract does not add authentication; do not infer security schemes. |
| Patient API implementation status | Patient operations and schema are present in the integration mock fixture, not a separate production service. | Treat these as contract/test data only; do not claim a patient service has been implemented. |
| Error-response contract | The mock and source document only the specified success responses. | Preserve that standard 4xx/5xx handling may be required without selecting exact codes or payloads. |
