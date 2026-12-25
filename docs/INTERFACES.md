# Hapa Wiki Growth Agent CLI Contract

Run `python3 bin/hapa_wiki_growth_pass.py --help`. Safe planning invocation: `--dry-run --planning-only --max-files 1 --char-budget 9000 --no-media --no-register`.

It writes local planning/prompt state and can later call local model/media/registration integrations only when explicitly enabled. There is no HTTP API or browser UI by design.

# Hapa Wiki Growth CLI contract

Run `python3 bin/hapa_wiki_growth_pass.py --help` for command discovery.
This checkout uses Python 3 with the standard library. Its interface is a
local CLI. See the [parity exception](FEATURE_PARITY.md).

Set `HAPA_WIKI_ROOT` to an authorized wiki and `HAPA_GROWTH_AGENT_ROOT`
to its intended prompt and state workspace before a pass.

The public runner supports `--dry-run`, `--no-media` and `--no-register`.
A dry run still writes a prompt archive and can call the configured text
model. The media and registration switches govern those integrations only.
Use `--planning-only` to select sources and archive a prompt and planning
receipt. It exits before model calls, draft publication, media generation, or
registration. Prompt archives include source excerpts and belong in the
configured workspace. Use `--help` to inspect the CLI before any local reads
or writes.
