# Hapa Wiki Growth CLI contract

Run `python3 bin/hapa_wiki_growth_pass.py --help` for command discovery.
This checkout uses Python 3 with the standard library. Its interface is a
local CLI. See the [parity exception](FEATURE_PARITY.md).

Set `HAPA_WIKI_ROOT` to an authorized wiki and `HAPA_GROWTH_AGENT_ROOT`
to its intended prompt and state workspace before a pass.

The public runner supports `--dry-run`, `--no-media` and `--no-register`.
A dry run still writes a prompt archive and can call the configured text
model. The media and registration switches govern those integrations only.
This version has no `--planning-only` option. Use `--help` for verification
that should stop before wiki reads, state writes or model calls.
