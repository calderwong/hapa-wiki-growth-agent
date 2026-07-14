# Hapa Wiki Growth Agent — AI Operating Context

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
- A commit does not authorize a push, merge, deployment, or other external action; those require the task's explicit authority.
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
