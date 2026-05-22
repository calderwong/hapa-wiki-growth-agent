# Hapa Wiki Growth Agent

Local-first repeatable agent for incrementally processing the Hapa Worldbuilding Wiki's `Cards/`, `Artifacts/`, and `MassiveHistory/` materials.

It is intentionally bounded: each pass selects only a small unprocessed slice, asks local MTPLX/Qwen for synthesis, validates the output shape, writes controlled draft pages, and records a historic ledger.

Main paths:

- Wiki: `/Users/calderwong/Desktop/Hapa_Worldbuilding_Wiki`
- Workspace: `/Users/calderwong/Desktop/hapa-wiki-growth-agent`
- Local runner: `bin/hapa_wiki_growth_pass.py`
- State: `state/processed.json`, `state/ledger.jsonl`
- Wiki ledger: `Operations/Hapa Wiki Growth Ledger.md`
- Draft articles: `Development/Auto Growth/`
- Lore media accounts: `Lore/Media Accounts/`
- Draft cards: `Cards/Agent Drafted Cards/`

Run local one-pass smoke:

```bash
python3 /Users/calderwong/Desktop/hapa-wiki-growth-agent/bin/hapa_wiki_growth_pass.py --dry-run --max-files 1 --char-budget 9000
```

Run and write one bounded pass:

```bash
python3 /Users/calderwong/Desktop/hapa-wiki-growth-agent/bin/hapa_wiki_growth_pass.py --max-files 2 --char-budget 14000
```

The cron copy lives at:

```text
/Users/calderwong/.hermes/scripts/hapa_wiki_growth_local.py
```

Each pass can also generate card media through the local Hapa LTX Node:

- card image: `Assets/Hapa Wiki Growth Cards/<pass-id>/<card-slug>.png`
- looping card video: `Assets/Hapa Wiki Growth Cards/<pass-id>/<card-slug>-loop.mp4`
- media prompt/provenance sidecars in the same folder

Each generated Hapa Card also registers into hapa-dev-proto by writing:

- manifest: `/Users/calderwong/Desktop/hapa-dev-proto/data/hapa-wiki-growth-cards/<card-id>.json`
- SQLite projection row: `/Users/calderwong/Library/Application Support/hapa-ag/persistence.db -> cards.id = <card-id>`

Disable media for a cheap text-only pass:

```bash
python3 /Users/calderwong/Desktop/hapa-wiki-growth-agent/bin/hapa_wiki_growth_pass.py --no-media
```

Disable hapa-dev-proto registration:

```bash
python3 /Users/calderwong/Desktop/hapa-wiki-growth-agent/bin/hapa_wiki_growth_pass.py --no-register
```

<!-- HAPA-REPO-NORMALIZATION-2026-05-22 -->

## Hapa repo normalization status

- Classification: source repo.
- Purpose in ecosystem: Bounded local-agent workflow for expanding the Hapa Worldbuilding Wiki, tracking draft outputs, ledgers, media, and registry projections.
- License target: MIT under Hapa.ai / Calder Wong (`LICENSE`).
- Local-data policy: generated artifacts, dependencies, caches, databases, model weights, media exports, and secrets should stay out of git via `.gitignore`.
- Verification command to prefer: `Run repo-specific scripts/tests documented in README.md where available.`.
- README screenshots: not yet captured for this repo; capture a runtime screenshot when the UI can be launched safely and embed it under `docs/assets/screenshots/`.


<!-- HAPA-README-QUALITY-PASS-2026-05-22 -->

## Hapa ecosystem context

### Purpose

Bounded local-agent workflow for expanding the Hapa Worldbuilding Wiki with draft ledgers, generated pages, media hooks, and registry projections.

### Current status

- Status: **active wiki expansion agent**.
- Local source root: `/Users/calderwong/Desktop/hapa-wiki-growth-agent`.
- This README is intended to be useful to both human operators and future agents: it should explain what the node is for, what it consumes, what it emits, how it connects to other Hapa nodes, and what should stay out of git.

### Inputs

- Wiki pages/cards/artifacts, local model prompts, bounded growth-pass configuration, media-generation hooks

### Outputs

- Draft wiki expansions, ledger pages, card manifests/projections, generated media references

### Interfaces

- Python/scripts/agent workflow
- Hapa wiki folder
- Hapa LTX/media node integrations
- SQLite/manifest projections

### Related Hapa nodes

- [Hapa AG / Dev Proto](file:///Users/calderwong/Desktop/hapa-dev-proto) — Primary local-first app; many nodes feed it cards, assets, chat, debug, or projection data.
- [Hapa Worldbuilding Wiki](file:///Users/calderwong/Desktop/Hapa_Worldbuilding_Wiki) — Canonical Markdown graph for lore, nodes, names, cards, systems, and provenance.
- [Overwatch](file:///Users/calderwong/Desktop/.Overwatch) — Operations map: inventory, source index, task inbox, protocols, and runbooks.
- [Hapa Telemetry Node](file:///Users/calderwong/Desktop/hapa-telemetry-node) — Discovery/monitoring hub for node health, capabilities, launchers, and relationships.
- [Hapa Keys Node](file:///Users/calderwong/Desktop/hapa-keys-node) — Local key vault used by authenticated nodes and tools.
- [Hapa Lore Node](file:///Users/calderwong/Desktop/hapa-lore-node) — Chronicle/canon service for daily progress, lore, and searchable wisdom.
- [Hapa Anvil Node](file:///Users/calderwong/Desktop/hapa-anvil-node) — Card standardization/evaluation/forge node for turning raw card ideas into usable artifacts.
- [Hapa Janus World Node](file:///Users/calderwong/Desktop/hapa-janus-world-node) — World-state truth kernel and event tape for Janus/desktop simulation work.
- [Hapa MLX Station](file:///Users/calderwong/hapa-mlx-station) — Apple Silicon media-generation station that produces visual/audio assets for cards, wiki, and production runs.
- [Hapa Lance Node](file:///Users/calderwong/Desktop/hapa-lance-node) — Local indexing/projection layer for cards, wiki chunks, embeddings, and multimodal records.

### Operating contract

- Treat generated media, local databases, model weights, dependency folders, build outputs, app bundles, and secrets as runtime artifacts unless this README explicitly says otherwise.
- Prefer loopback/local operation first; expose network services only with explicit auth and operator intent.
- When this node produces artifacts for another node, record enough provenance for the receiving node or wiki page to recover the source path, command, prompt, or API request.
- Keep `README.md`, `LICENSE`, `NOTICE.md` where applicable, and repo-local screenshots current as the node evolves.
