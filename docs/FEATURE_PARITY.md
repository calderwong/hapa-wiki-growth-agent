# Feature Parity and Standards Posture

Last reviewed: 2026-05-26

## Classification

`hapa-wiki-growth-agent` is an active local-first Python agent/CLI, not a Node.js/web node app. The audit gap was “API not evident.” After inspection, the gap is resolved as an explicit parity exception rather than by adding a fake API.

Reasoning:

- The core capability is a bounded one-pass local workflow in `bin/hapa_wiki_growth_pass.py`.
- The workflow reads the local Hapa wiki, calls a local OpenAI-compatible model endpoint, optionally calls the Hapa LTX media node, writes wiki drafts/ledgers, and optionally projects card records into hapa-dev-proto.
- A new HTTP API would need authentication, local filesystem write guards, idempotency rules, and operator controls before it could be safer than the current CLI.
- No `package.json`, app server, browser app, or UI source is present in this repo.

## Surface matrix

| Capability | CLI | API | UI | Status |
| --- | --- | --- | --- | --- |
| Select a bounded wiki slice | `--max-files`, `--char-budget` | Exception: no local server API | Exception: no browser UI | Verified CLI-only |
| Archive prompts and raw model output | Automatic under `prompts/` | Exception | Exception | Verified CLI-only |
| Write draft wiki pages/cards/ledgers | Default run | Exception: direct filesystem writes intentionally not network-exposed | Exception | Verified CLI-only |
| Dry-run/safe smoke | `--dry-run`, `--no-media`, `--no-register` | Exception | Exception | Verified CLI-only |
| Media generation via Hapa LTX | Optional client integration | Consumes external local API, does not expose one | Exception | Partial/service-dependent |
| hapa-dev-proto registration | Optional manifest + SQLite projection | Direct local write, no exposed API | Exception | Partial/service-dependent |
| README/Protocol/Help viewer | README + `--help` | Not applicable | Exception until/if UI exists | Documented exception |

## README / Markdown viewer requirement

The Hapa node-app standard requires active UI apps to expose Docs/README/Protocol/Help with safe Markdown rendering. This repo has no UI runtime, so the requirement is not implemented here. If a UI is introduced later, acceptance criteria are:

- It exposes a Docs/README/Protocol/Help route or panel.
- It renders this repo’s `README.md` and links `docs/FEATURE_PARITY.md` and `AGENTS.md`.
- It shows provenance: repository path, rendered file path, and last-updated timestamp.
- It sanitizes Markdown output: no raw HTML/script execution, safe links, no automatic local-file writes.
- It warns that growth passes can write into the local wiki and optional app database.

## Compliance verdict

Compliance status: exception / verified CLI-only.

This repo should remain an agent/CLI unless an operator asks for a service surface with concrete auth, job control, and local-file safety requirements. The standards gap is healed by documenting the exception truthfully in `README.md`, `AGENTS.md`, this file, and the 2026-05-26 Operations audit.

## Focused checks

Read the [project guide](../README.md) and [agent instructions](../AGENTS.md) before checking this source edition. The steps below are for verification. They do not establish a live deployment or release approval.


| Capability | UI | API | CLI | Data source | Authorization | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Preview a bounded selection | Deliberately absent | Deliberately absent | `python3 bin/hapa_wiki_growth_pass.py --dry-run --max-files 1 --char-budget 9000 --no-media --no-register` | Permitted wiki fixture | Use an isolated workspace with no private imports | Check the selected file and character limit. Confirm no media job or app registration was requested. | CLI only. Keep generated drafts and prompt records local. |
| Discover pass options | No application UI | No service API | `python3 bin/hapa_wiki_growth_pass.py --help` | Argument parser | Local read access | Confirm the media, selection and registration switches before any pass | Help only |
