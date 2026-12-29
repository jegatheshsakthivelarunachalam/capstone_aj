# End-to-End SDLC Orchestration

## Purpose

The **SDLC Orchestrator** is the single entry point and workflow owner for taking a project request through the applicable SDLC phases. It coordinates specialist agents and phase prompts; it does not replace their specialist responsibilities.

This is a GitHub Copilot workspace workflow. It does not add a runtime orchestrator to either Python application and does not change the API Documentation Sync or Technical Profile Generator execution paths.

## Components

| Component | Responsibility |
|---|---|
| `.github/agents/sdlc-orchestrator.agent.md` | Owns intake, sequencing, delegation, approval gates, evidence, and closeout. |
| `.github/agents/requirements-analyst.agent.md` | Confluence-backed requirements analysis and approved requirements documentation. |
| `.github/agents/sdlc-reviewer.agent.md` | Evidence-based design and code review. |
| `.github/agents/technical-profile-builder.agent.md` | Approved implementation work for the independent Technical Profile Generator. |
| `.github/prompts/*.prompt.md` | Playbooks for architecture, design review, implementation planning, implementation, verification, and PR description. |
| `.github/copilot-instructions.md` | Repository-wide constraints and shared engineering rules. |
| `.mcp.json` | Read-only `epam-kb` Confluence MCP connection used by Requirements Analyst. |

Only the four agent files listed above exist in this project after this change. Architecture, design review, planning, implementation, verification, and PR-description are prompt-driven phases, not additional agent identities.

## End-to-end flow

```mermaid
flowchart TD
    A[User request] --> B[Orchestrator: read-only discovery and scope]
    B --> C[Requirements Analyst: source retrieval and analysis]
    C --> D{User approves requirements?}
    D -- No --> C
    D -- Yes --> E[Architecture prompt]
    E --> F{User approves architecture?}
    F -- No --> E
    F -- Yes --> G[Design review prompt]
    G --> H{User approves design?}
    H -- No --> G
    H -- Yes --> I[Implementation plan prompt]
    I --> J{User approves plan?}
    J -- No --> I
    J -- Yes --> K[Implementation: approved scope only]
    K --> L[SDLC Reviewer: independent review]
    L --> M[Verification prompt and actual tests]
    M --> N{User approves release preparation?}
    N -- No --> K
    N -- Yes --> O[Docs and PR description]
    O --> P[Orchestrator closeout]
    P --> Q[Separate approval for commit, push, PR, merge, deploy, publish]
```

The orchestrator may loop back when review or tests identify defects. Material scope or requirement changes return to the relevant approval gate.

## Approval gates

| Gate | Required approval before proceeding |
|---|---|
| R1 | Create/update the approved requirements baseline. |
| A1 | Proceed from architecture to design review. |
| D1 | Proceed from reviewed design to implementation planning. |
| P1 | Begin code, test, or runtime-configuration changes. |
| I1 | Continue after a material scope, dependency, or security-boundary change. |
| V1 | Proceed from verified implementation to release/PR preparation. |
| G1 | Stage/commit, push, create/update/merge PR, deploy, or publish externally. Each action requires its own explicit approval. |

Silence, a specialist response, or a successful tool call is not approval.

## Delegation model

The orchestrator can delegate bounded tasks to the existing custom agents:
- Requirements Analyst
- SDLC Reviewer
- Technical Profile Builder

The `agents` allow-list in the orchestrator profile limits its custom-agent subagent choices to those three names. The orchestrator uses prompt files for phases that do not currently have a specialist agent definition.

Custom-agent subagent invocation requires a compatible VS Code Copilot harness and `chat.customAgentInSubagent.enabled`. The project enables `chat.customAgentInSubagent.enabled` in `.vscode/settings.json` at the repository root. If the selected harness does not expose subagent invocation, the orchestrator must disclose that and must not claim delegation occurred.

## Invocation

1. Open the repository root in VS Code.
2. Select **SDLC Orchestrator** in the Copilot agent picker.
3. Describe the requested feature, defect, or project outcome.
4. Alternatively, run the `do-sdlc` prompt from `.github/prompts/do-sdlc.prompt.md`.
5. Review each phase result and explicitly approve each gate before the orchestrator continues.

## Boundaries

- The orchestrator coordinates the SDLC; it is not part of either Python application's runtime.
- The API Documentation Sync and Technical Profile Generator remain independent.
- Requirements retrieval uses the configured read-only Confluence MCP tools. No Confluence write/publish capability is added.
- The workflow does not automatically stage, commit, push, create/merge PRs, deploy, or publish.
- Agent instructions are not a security sandbox. Tool permissions, repository permissions, and human review remain necessary.
- No unverified test result, delegation, or external action may be reported as successful.
