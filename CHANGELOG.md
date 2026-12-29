# Changelog

## Unreleased

- **2026-12-29 Stage 2 trigger restoration:** Restore the API Documentation
  Sync `pull_request` trigger with scoped path filters after canonical
  artifact support became available on `main`. Remove the temporary manual
  dispatch trigger and PR-only job gates; retain trusted-engine checkout,
  read-only permissions, credential protections, canonical artifact
  preflight/validation, and the protected reporter. Hosted artifact and
  reporter verification remain pending.
- **2026-12-29 Stage 1 rollout pause:** Temporarily disable the automatic API
  Documentation Sync `pull_request` trigger until canonical artifact support
  is merged into `main`. Manual dispatch skips both PR-gated build jobs; the
  trusted-engine checks, artifact validation, and protected reporter remain
  unchanged. The focused workflow tests passed **4 tests**, and the full local
  suite passed **191 tests** (exit code 0).
- **2026-12-29 decoder-hardening validation:** Fresh local full-suite execution
  passed **189 tests**, including the 7 integration tests and 28 Technical
  Profile tests. Compilation, YAML parsing, and `git diff --check` passed.
  Hosted reporter behavior and actual artifact archives still require hosted
  verification.
- **2026-12-29 artifact-remediation validation:** An earlier local full-suite
  execution passed **183 tests**, including the 7 integration tests and 28
  Technical Profile tests. A local end-to-end sentinel check found no
  raw-response sentinel in the canonical facts, report JSON, or patch; workflow
  tests assert the configured artifact upload paths. No hosted workflow run or
  artifact archive was produced or inspected. Hosted reporter validation,
  branch protection, fork behavior, authentication/OIDC, and EPAM requirements
  access remain pending. The earlier 178-test result remains evidence from its
  separate prior run.
- **2026-12-29 validation clarification:** Fresh local validation passed
  178 tests, including 7 integration tests and 28 Technical Profile tests.
  Compilation and workflow/configuration YAML validation passed. This fresh
  execution supersedes neither the earlier historical 162-test record nor the
  later reconciliation record of 176 tests; those counts remain project history.
  Hosted reporter validation, branch protection, fork behavior, authentication,
  and EPAM requirements revalidation remain pending.
- Reconcile API Documentation Sync requirements, architecture, design review,
  implementation planning, verification evidence, and PR readiness without
  adding new runtime behavior.
- Record the 176-test reconciliation run and remaining credential-isolation,
  Confluence-revalidation, hosted-reporting, and README whitespace limitations.
- Add API Documentation Sync CLI, OpenAPI extraction, Markdown rendering,
  semantic drift detection, unified-diff reporting, and mock integration tests.
- Add GitHub Actions PR build/report jobs and package setup documentation.
- Add a read-only Python CLI that generates a secret-aware Markdown Technical
  Profile from a public GitHub repository.
- Add unit tests, GitHub Actions test workflow, and Copilot SDLC agents, prompts,
  and skill guidance.
- Document requirements, architecture, design decisions, and implementation
  evidence in `/docs`.
