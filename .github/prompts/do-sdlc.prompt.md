---
description: Start or continue the complete project SDLC through the SDLC Orchestrator.
mode: agent
---

Use the **SDLC Orchestrator** custom agent as the sole coordinator for this request.

Take the requested feature, defect, or project outcome through the repository's end-to-end SDLC workflow. Begin with read-only discovery and scope confirmation. Follow the approval gates in `.github/agents/sdlc-orchestrator.agent.md` and the phase playbooks in `.github/prompts/`.

Do not skip requirements, architecture, design review, planning, implementation, independent review, testing, or closeout when those phases apply. Delegate bounded specialist work where supported, but remain responsible for sequencing, evidence, and the consolidated status.

Stop and wait for explicit user approval at every defined gate. Never commit, push, create/merge a PR, deploy, or publish externally without separate explicit approval. Do not claim a phase, delegation, test, or external action succeeded unless it actually did.
