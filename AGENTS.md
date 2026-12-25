# Hapa Wiki Growth Agent — AI Operating Context

<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_START -->
## Ecosystem stage and claim discipline

- Treat this repository's Hapa-facing work as **First Pass / Prototype Stage** unless the owning docs explicitly declare a narrower, evidence-backed maturity for the capability in scope. Never imply a general stability, compatibility, availability, support, or production-readiness guarantee.
- `Core` means important to current ecosystem operation, not production-ready. Preserve explicit local states such as released, verified, MVP, scaffold, deprecated, or archive/reference, and keep each claim bounded to its evidence.
- Use Hapa as an artist kit: apps/nodes are work surfaces or specialized paints, Cards/Decks are reusable swatches and recipes, agents are paintbrushes, and protocols keep the canvas attributable and reversible. Begin from the nearest existing app, Card, agent pattern, or protocol as a jump-off point; inspect it, adapt it, verify it, and write useful evidence back.
- Preserve origin ownership, custody, authority, privacy, licenses, upstream attribution, and lineage. Hapa presence or integration never transfers upstream ownership.
- The open invite to for-profit and nonprofit teams is exploratory. Do not imply partnership, endorsement, acceptance, compatibility, decentralization, funding, nonprofit status, commerce capability, or commercial terms without separate evidence and explicit human approval.
- Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_AGENT_CONTEXT_END -->

## Classification

This repository is an active local-first Python agent/CLI for bounded Hapa Worldbuilding Wiki growth passes. It is not currently a Node.js/web node app and does not expose an HTTP API or browser UI.

## Primary command

```bash
python3 bin/hapa_wiki_growth_pass.py --dry-run --planning-only --max-files 1 --char-budget 9000 --no-media --no-register
```

Use `--planning-only`, `--no-media`, and `--no-register` for cheap/safe recurring checks that avoid the local text model, external Hapa LTX media jobs, and hapa-dev-proto database writes.

## Human + AI safety rules

- Inspect the repo and wiki paths before editing; do not assume the local services are running.
- Treat `HAPA_WIKI_ROOT` or `~/Desktop/Hapa_Worldbuilding_Wiki` as the canonical wiki graph.
- Keep generated runtime state out of git unless explicitly asked: `state/*.json`, `state/*.jsonl`, prompt archives, generated media, local databases, secrets, and model outputs.
- Do not add a network API just to satisfy a parity checkbox. This agent writes directly to local files, appends ledgers, and may register cards into another local app database; a public API would add safety risk unless there is a concrete operator workflow and auth boundary.
- When a real UI is later added, it must include Docs/README/Protocol/Help that renders `README.md` with provenance, sanitized Markdown, no raw HTML/script execution, and clear local-data warnings.

## Completion Commit Protocol

- A source or documentation task is not complete until its intended changes are verified and recorded in a focused commit.
- Before committing, inspect the worktree and staged diff, then stage only the files intended for the task.
- Never commit credentials, runtime databases, logs, generated media, build outputs, private payloads, or workstation-specific absolute paths.
- Use a focused commit message, preserve the repository's configured identity, and never rewrite global Git identity settings.
- Push what you commit, at once. Code and documentation always sync to this repository's home on GitHub, public or private, and nobody asks Calder about it. Data that a running copy made follows `.hapa/sync.json`; without a rule it stays. Keys never go. Never force. The rule: [Code, documentation and data](https://github.com/calderwong/hapa/blob/main/docs/CODE_DOCS_AND_DATA.md).
- If required verification fails, the task is not complete: keep the failure visible and report the blocker.

## Important environment variables

- `HAPA_WIKI_ROOT` — defaults to `~/Desktop/Hapa_Worldbuilding_Wiki`.
- `HAPA_GROWTH_AGENT_ROOT` — defaults to this repo.
- `MTPLX_QWEN_BASE_URL` / `MTPLX_QWEN_MODEL` / `MTPLX_QWEN_API_KEY` — local OpenAI-compatible text model endpoint.
- `HAPA_LTX_URL` / `HAPA_LTX_TOKEN` — optional local media generation node.
- `HAPA_DEV_PROTO_ROOT` / `HAPA_DEV_PROTO_DB` — optional app registration target.

## Verification

Minimum repo-local checks that do not require long-running services:

```bash
python3 -m py_compile bin/hapa_wiki_growth_pass.py
python3 bin/hapa_wiki_growth_pass.py --help
python3 bin/hapa_wiki_growth_pass.py --dry-run --planning-only --max-files 1 --char-budget 9000 --no-media --no-register
```

Optional service-dependent smoke:

```bash
python3 bin/hapa_wiki_growth_pass.py --dry-run --max-files 1 --char-budget 9000 --no-media --no-register
```

This optional smoke still calls the configured local text model if an unprocessed wiki file is found.


## New Application Build Gate

Whenever an agent picks up, resumes, or receives a handoff for a new application build task, it MUST complete this gate before implementation:

1. Re-read `$HAPA_FRONT_DOOR_ROOT/docs/HAPA_PROTOCOL_STANDARDS.md` on every pickup, resume, or handoff; a prior task review does not carry forward.
2. Confirm the intended app root and repository boundary. Every new standalone app MUST be initialized as its own Git repository before implementation files are created. If the app intentionally belongs in a monorepo, verify that the app path is tracked by that repository before implementation; do not create an accidental nested repository.
3. Inspect `git status --short --branch`, then establish or update the app README and `AGENTS.md` so Hapa standards remain visible inside the repository.
4. Record the standards review and verified repository root in the task, handoff, session note, or append-only board evidence.
