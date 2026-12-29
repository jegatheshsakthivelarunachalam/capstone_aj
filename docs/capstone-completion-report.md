# Capstone Project Completion Report

## Project Title

**Automated Documentation Sync Using GitHub Copilot**

## 1. Executive Summary

This capstone demonstrates how GitHub Copilot can support structured software development and the automation of API documentation maintenance.

The primary project, API Documentation Sync, retrieves a running application's OpenAPI specification, generates Markdown API documentation, and detects semantic differences between the generated documentation and the committed baseline.

The repository also preserves an earlier Technical Profile Generator that creates a factual Markdown profile from public GitHub repository information.

The project combines Python development, automated testing, GitHub Actions, security controls, and GitHub Copilot SDLC guidance.

## 2. Problem Statement

API documentation can become outdated when application endpoints, operations, request or response schemas, and fields change without corresponding updates to the documentation.

Manual comparison is time-consuming and may allow inconsistencies to reach the main branch.

The project addresses this problem by automatically comparing live API information with committed documentation during pull requests and reporting detected differences.

## 3. Project Objectives

- Retrieve live OpenAPI 3.0 and 3.1 specifications.
- Generate Markdown API documentation.
- Maintain a committed documentation baseline.
- Detect added, removed, and modified API paths, operations, schemas, and schema fields.
- Generate machine-readable JSON drift reports.
- Generate unified-diff patches for review.
- Integrate documentation checks into GitHub pull requests.
- Protect credentials and sensitive information.
- Preserve the existing Technical Profile Generator.
- Apply structured GitHub Copilot-assisted SDLC practices.

## 4. Repository Projects

### 4.1 Primary project: API Documentation Sync

The API Documentation Sync implementation is located in:

`src/api_doc_sync/`

Its responsibilities include:

- Configuration loading and validation.
- Application startup and readiness checks.
- OpenAPI retrieval and validation.
- Markdown generation.
- Semantic baseline comparison.
- Detailed drift reporting.
- Unified-diff generation.
- Credential redaction and security handling.
- CLI execution.

### 4.2 Preserved project: Technical Profile Generator

The existing implementation remains under:

`src/doc_sync_capstone/`

It reads public GitHub repository information and produces a local Markdown Technical Profile.

It does not execute repository code or publish to Confluence. Unsupported facts are represented as `Not Found`.

## 5. System Architecture and Workflow

The primary API Documentation Sync workflow follows these stages:

1. Read the approved configuration.
2. Start the configured application.
3. Wait for the health and OpenAPI endpoints.
4. Retrieve and validate the OpenAPI specification.
5. Generate candidate Markdown documentation.
6. Load the committed documentation baseline.
7. Compare semantic API facts.
8. Generate a detailed JSON report and unified-diff patch.
9. Upload the report and patch from the read-only PR build, then publish
   status/counts through the protected workflow-run reporter.
10. Fail the documentation check when drift is detected.

The read-only PR workflow and protected `workflow_run` reporter are separate.
The reporter validates the bounded summary artifact, does not execute PR code,
and does not automatically commit or push generated documentation.

## 6. Technology Stack

- **Language:** Python
- **API specification:** OpenAPI 3.0 and 3.1
- **Documentation format:** Markdown
- **Configuration:** YAML
- **Testing:** Python unittest
- **Version control:** Git and GitHub
- **Automation:** GitHub Actions
- **Development assistance:** GitHub Copilot instructions, agents, prompts, and skills

## 7. GitHub Copilot SDLC Features

The repository contains structured Copilot guidance for the development lifecycle.

### Project instructions

`.github/copilot-instructions.md`

Defines shared project purpose, source-of-truth documents, development conventions, security rules, testing expectations, and human approval requirements.

### Agents

Located in `.github/agents/`:

- Requirements Analyst
- API Documentation Sync Engineer
- SDLC Reviewer
- Technical Profile Builder

These agents define focused responsibilities for requirements, implementation, review, and the preserved Technical Profile project.

### Prompts

Located in `.github/prompts/`:

- Requirements
- Architecture
- Design Review
- Implementation Plan
- Implementation
- PR Description
- Review and Verification

These prompts provide repeatable instructions for the relevant SDLC activities.

### Skills

Located in `.github/skills/`:

- `api-documentation-sync`
- `github-technical-profile`

These describe domain-specific workflows, security requirements, and verification expectations.

The repository includes these reusable assets. Their presence alone should not be interpreted as evidence that every asset was invoked during implementation.

## 8. Testing and Verification

The complete test suite had a fresh local validation run:

```powershell
python -m unittest discover -s tests -v
```

**Fresh result: 178 tests passed**, exit code `0`.

The fresh full-suite run included:

- **7 integration tests**.
- **28 Technical Profile tests**.

Earlier verification records of **162 tests passed** and later reconciliation
records of **176 tests passed** are preserved as historical evidence. They
describe earlier snapshots and are not the result of the fresh 178-test
execution recorded above.

Additional recorded verification:

| Verification | Result |
|---|---|
| Python compilation | Passed |
| Both Actions workflows and sync configuration YAML validation | Passed |
| Git diff whitespace validation | Passed |
| Local drift detection scenario | Passed |
| Local clean-baseline scenario | Passed |
| Hosted drift reporting job (before remediation) | Passed |

The drift scenario returned exit code `1`, as expected when semantic drift was detected.

The clean-baseline scenario returned exit code `0`.

Python 3.10 was not available for local verification; refer to the hosted CI workflow for version-specific evidence.

## 9. Practical Demonstration

The project includes an intentional API documentation drift demonstration.

Pull request:

[PR #4 â€” Demo: Detect API documentation drift](https://github.com/jegatheshsakthivelarunachalam/capstone_aj/pull/4)

The mock application introduces:

- A new `GET /patients` endpoint.
- A new `Patient` schema.
- Four fields: `patient_id`, `first_name`, `email`, and `phone`.

The workflow detects these additions and reports the affected paths, operations, schemas, and fields.

Recorded historical hosted behavior before the summary-only remediation:

- Generate and check API documentation job: failed as expected because drift was introduced.
- Report API documentation drift job: succeeded.
- Detailed pull-request comment: successfully displayed the detected changes.

The protected summary-only reporter was added after this hosted run. Its
hosted execution is **NOT VERIFIED** in the remediation.

**Important:** PR #4 is an intentional demonstration and must not be merged as-is because it contains deliberate documentation drift.

## 10. Security Considerations

The implementation includes the following security measures:

- Credential values are sourced from trusted environment variables or approved secret/OIDC mechanisms.
- Secrets are not passed through command-line arguments or startup commands.
- Sensitive content is redacted from generated documentation, metadata, reports, and patches.
- External OpenAPI `$ref` references are not fetched.
- Input sizes, processing limits, and timeouts are constrained.
- Build permissions are read-only.
- Generated documentation is not automatically committed or pushed.

### Remaining workflow trust boundary

The PR build remains PR-modifiable even though it runs read-only and uses the
protected default-branch sync engine. Its report artifact is untrusted. The
separate default-branch `workflow_run` reporter does not check out or execute PR
code, validates the report size/schema, and publishes only summary counts and
status. It does not independently recompute API facts.

Require the API Documentation Sync check and maintainer review for changes to
the PR build workflow before relying on its result. The new reporter's hosted
execution was **NOT VERIFIED** during remediation.

## 11. Project Deliverables

The repository contains:

- Python implementation for both projects.
- OpenAPI documentation generation and drift detection.
- GitHub Actions automation.
- Mock integration application and automated tests.
- Copilot project instructions, agents, prompts, and skills.
- Requirements, architecture, design review, and implementation plan.
- API usage guide.
- Code review and verification documents.
- Pull-request demonstration.
- This capstone completion report.

## 12. Conclusion

The capstone demonstrates an automated approach to detecting API documentation drift during software development.

It combines OpenAPI processing, semantic comparison, Markdown generation, test automation, GitHub Actions reporting, and security-aware implementation practices.

The historical pull-request demonstration confirms that the system identified
intentional API changes. The current comment format is summary-only.

The project also demonstrates structured use of GitHub Copilot SDLC assets while preserving the existing Technical Profile Generator.

The remaining trust boundary is documented and requires repository branch
protection and review policy before production enforcement.

## 13. Repository Reference

**GitHub repository:**

https://github.com/jegatheshsakthivelarunachalam/capstone_aj

**Demonstration pull request:**

https://github.com/jegatheshsakthivelarunachalam/capstone_aj/pull/4
