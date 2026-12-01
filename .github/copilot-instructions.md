# Project Instructions

## Purpose

This project generates a local Markdown draft of a **Technical Profile** by
reading a public GitHub repository. Use repository metadata and available files
such as `package.json`, `requirements.txt`, `pom.xml`, and `README.md` as
evidence. Do not publish to Confluence.

## API Documentation Sync Rules

- Treat the configured application and OpenAPI response as untrusted input.
- Support the approved OpenAPI 3.0 and 3.1 JSON/YAML behavior.
- Do not fetch external OpenAPI `$ref` references.
- Preserve semantic comparison against the committed documentation baseline.
- Report added, removed, and modified paths, operations, schemas, and schema
  fields where supported.
- Generate candidate documentation, JSON reports, and unified-diff patches.
- Never automatically commit or push generated documentation.
- Handle missing baselines and API failures explicitly.
- Respect configured input, output, timeout, and processing limits.

## Security Rules

- Never expose credentials, tokens, authorization headers, or raw sensitive
  response bodies in logs, reports, Markdown, metadata, or patches.
- Obtain credential values only from trusted environment variables or
  approved secret/OIDC mechanisms.
- Never pass secrets through command-line arguments or startup commands.
- Treat pull-request code and configuration as untrusted.
- Do not claim the PR-visible workflow is a fully trusted security boundary.
- Preserve least-privilege permissions and the existing separation between
  build and reporting jobs.

## Technical Profile Rules

- Use public repository evidence only.
- Never execute repository code.
- Do not infer unsupported technology or dependency facts.
- Render missing facts as `Not Found`.
- Do not add Confluence publishing without approved requirements.

## Development

- Keep code simple and consistent with existing project patterns.
- Add tests for every function.
- Save all planning documents inside `/docs`.
- Run tests with `python -m unittest discover -s tests -v`.