# Hapa Wiki Growth Agent

<!-- HAPA_ECOSYSTEM_CONTEXT_START -->
## Hapa ecosystem context

Unless this repository explicitly declares a narrower, evidence-backed maturity for a particular capability, treat its Hapa-facing work as **First Pass / Prototype Stage**. Interfaces and workflows may change. There is no general promise of stability, compatibility, uptime, production support, or fitness for a particular use. A label such as **Core** describes current ecosystem importance, not production readiness; a declared release, verified state, MVP, scaffold, or archive status applies only to the named surface and supporting evidence.

Use Hapa as an artist kit. Apps and nodes are work surfaces or specialized paints; Cards and Decks are reusable swatches, recipes, constraints, and remembered techniques; agents are paintbrushes that apply and combine them; Hapa protocols keep the canvas attributable, bounded, and reversible. Start from the closest existing app, Card, agent pattern, or protocol as a **jump-off point**, adapt that pre-existing wisdom to the new problem, verify the result, and preserve source ownership, custody, licenses, attribution, and lineage.

Calder welcomes **for-profit and nonprofit teams and organizations** to suggest a clearly attributed ecosystem presence, service integration, public-interest pilot, connector, Card/Deck, agent route, or future decentralized-commerce experiment. This is an open invitation to explore, not a promise of partnership, acceptance, compatibility, decentralization, funding, commerce capability, or commercial outcome. Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_CONTEXT_END -->

Local-first repeatable agent for incrementally processing the Hapa Worldbuilding Wiki's `Cards/`, `Artifacts/`, and `MassiveHistory/` materials.

It is intentionally bounded: each pass selects only a small unprocessed slice, asks local MTPLX/Qwen for synthesis, validates the output shape, writes controlled draft pages, and records a historic ledger.

## Prerequisites and local setup

Use Python 3 with the standard library; the entry script has no third-party
Python imports and this checkout has no Node/web dependency install. Begin
with source inspection and CLI help:

```sh
python3 bin/hapa_wiki_growth_pass.py --help
```

Before a real pass, resolve the authorized wiki through `HAPA_WIKI_ROOT` and
the intended private state/prompt workspace through `HAPA_GROWTH_AGENT_ROOT`.
Model-backed runs additionally need a configured local OpenAI-compatible text
endpoint. Media and Dev Proto registration are separate integrations with
separate output/database authority; do not infer permission from default paths.

This version supports `--planning-only`. Even with `--dry-run`, planning
archives a prompt and a planning ledger under the configured workspace. Use a
temporary synthetic wiki/workspace for source verification; this is not a
strictly read-only command. Without `--planning-only`, a dry run can still call
the local text model. `--no-media` and `--no-register` do not disable that model.

## Standards posture

This repo is an active local-first Python agent/CLI, not a Node.js/web node app. The 2026-05-26 Hapa node-app standards audit flagged “API not evident”; after inspection, that gap is resolved here as an explicit parity exception rather than by adding a fake API surface.

Why no exposed API/UI today:

- Core operation is a local bounded pass that reads/writes the Hapa Worldbuilding Wiki filesystem.
- It already consumes local APIs (`MTPLX_QWEN_BASE_URL`, optional `HAPA_LTX_URL`) and optionally writes a hapa-dev-proto manifest/SQLite projection.
- Exposing these writes through HTTP would require auth, job controls, idempotency, and local-file safety design that this repo does not currently need.
- There is no `package.json`, app server, or browser UI in the repo.

Human and AI-agent operating notes live in `AGENTS.md`. Parity details and the README/Markdown-viewer exception are tracked in `docs/FEATURE_PARITY.md`. If a UI is introduced later, it must include a Docs/README/Protocol/Help surface that renders `README.md` with provenance and sanitized Markdown behavior.

Main paths:

- Wiki: `HAPA_WIKI_ROOT` or `~/Desktop/Hapa_Worldbuilding_Wiki`
- Workspace: this repository root or `HAPA_GROWTH_AGENT_ROOT`
- Local runner: `bin/hapa_wiki_growth_pass.py`
- Local state: `state/processed.json`, `state/ledger.jsonl`
- Local prompt archive: `prompts/`
- Wiki ledger: `Operations/Hapa Wiki Growth Ledger.md`
- Draft articles: `Development/Auto Growth/`
- Lore media accounts: `Lore/Media Accounts/`
- Draft cards: `Cards/Agent Drafted Cards/`

Run local one-pass smoke:

For discovery without a pass, run `python3 bin/hapa_wiki_growth_pass.py --help`.
The dry-run command below can call the local text model and writes prompt
state. See the [CLI contract](docs/INTERFACES.md) before running it.

```bash
python3 bin/hapa_wiki_growth_pass.py --dry-run --planning-only --max-files 1 --char-budget 9000 --no-media --no-register
```

`--planning-only` selects the bounded source slice, archives the prompt, and records a planning ledger without calling the local text model. Omit it for a model-backed dry run.

Run and write one bounded pass:

```bash
python3 bin/hapa_wiki_growth_pass.py --max-files 2 --char-budget 14000
```

Optional operator cron wrappers should live outside the public repo, for example under a local automation/script directory.


Each pass can also generate card media through the local Hapa LTX Node:

- card image: `Assets/Hapa Wiki Growth Cards/<pass-id>/<card-slug>.png`
- looping card video: `Assets/Hapa Wiki Growth Cards/<pass-id>/<card-slug>-loop.mp4`
- media prompt/provenance sidecars in the same folder

Each generated Hapa Card also registers into hapa-dev-proto by writing:

- manifest: `HAPA_DEV_PROTO_ROOT/data/hapa-wiki-growth-cards/<card-id>.json`
- SQLite projection row: `HAPA_DEV_PROTO_DB -> cards.id = <card-id>`

Disable media for a cheap text-only pass:

```bash
python3 bin/hapa_wiki_growth_pass.py --no-media
```

Disable hapa-dev-proto registration:

```bash
python3 bin/hapa_wiki_growth_pass.py --no-register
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

<p>
  <img src="docs/assets/hapa-ecosystem-context/overview.jpg" alt="Hapa ecosystem context visual showing modular nodes, human and AI-agent interfaces, Hapa Cards, avatar-agents, Second Brain, and wiki enrichment loop" width="100%">
</p>

### Shared ecosystem pattern

Hapa is built as a constellation of modular nodes. Each node owns a focused capability, but participates in a shared protocol for provenance, handoff, cards, memory, and operations.

Every node is designed for both human operators and AI agents. The target contract is three surfaces: a UI for direct human review/control, an API for node-to-node and agent calls, and a CLI for scripted runs, audits, and handoffs. Individual repos may be at different maturity levels, but the public contract is that humans and agents can inspect, operate, and verify the node.

Hapa nodes power AI agents and avatar-agents that build new nodes and enhance existing ones. As work moves through the ecosystem, it is mined for utility, wisdom, and repeatable logic, then distilled into Hapa Cards: portable packets of skills, context, memories, and operational patterns.

Humans and AIs use Hapa Cards to discuss, ideate, prototype, and deploy increasingly complex workflows through a playable, card-collecting mechanic. Collaboration history, skills, work artifacts, and canonical decisions are stored in [hapa-second-brain](https://github.com/calderwong/hapa-second-brain), enriched into [Hapa Worldbuilding Wiki](https://github.com/calderwong/hapa-worldbuilding-wiki) entries, and converted back into cards. Avatar-agents can also be combined or specialized into purpose-built identities with their own storage, lore, canon, card decks, skills, and protocols.

### Purpose

Bounded local-agent workflow for expanding the Hapa Worldbuilding Wiki with draft ledgers, generated pages, media hooks, and registry projections.

### Current status

- Status: **active wiki expansion agent**.
- Local source root: this repository root.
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

- [Hapa AG / Dev Proto](https://github.com/calderwong/hapa-dev-proto-private) — Primary local-first app; many nodes feed it cards, assets, chat, debug, or projection data.
- [Hapa Worldbuilding Wiki](https://github.com/calderwong/hapa-worldbuilding-wiki) — Canonical Markdown graph for lore, nodes, names, cards, systems, and provenance.
- [Overwatch](https://github.com/calderwong/overwatch) — Operations map: inventory, source index, task inbox, protocols, and runbooks.
- [Hapa Telemetry Node](https://github.com/calderwong/hapa-telemetry-node) — Discovery/monitoring hub for node health, capabilities, launchers, and relationships.
- [Hapa Keys Node](https://github.com/calderwong/hapa-keys-node) — Local key vault used by authenticated nodes and tools.
- [Hapa Lore Node](https://github.com/calderwong/hapa-lore-node) — Chronicle/canon service for daily progress, lore, and searchable wisdom.
- [Hapa Anvil Node](https://github.com/calderwong/hapa-anvil-node) — Card standardization/evaluation/forge node for turning raw card ideas into usable artifacts.
- [Hapa Janus World Node](https://github.com/calderwong/hapa-janus-world-node) — World-state truth kernel and event tape for Janus/desktop simulation work.
- [Hapa MLX Station](https://github.com/calderwong/hapa-mlx-station) — Apple Silicon media-generation station that produces visual/audio assets for cards, wiki, and production runs.
- [Hapa Lance Node](https://github.com/calderwong/hapa-lance-node) — Local indexing/projection layer for cards, wiki chunks, embeddings, and multimodal records.

### Operating contract

- Treat generated media, local databases, model weights, dependency folders, build outputs, app bundles, and secrets as runtime artifacts unless this README explicitly says otherwise.
- Treat `state/` and `prompts/` as local runtime/provenance directories. They may contain local wiki paths, model outputs, and generated pass history; keep them out of public Git and represent them through vault manifests or sanitized fixtures if needed.
- Prefer loopback/local operation first; expose network services only with explicit auth and operator intent.
- When this node produces artifacts for another node, record enough provenance for the receiving node or wiki page to recover the source path, command, prompt, or API request.
- Keep `README.md`, `LICENSE`, `NOTICE.md` where applicable, and repo-local screenshots current as the node evolves.

## Documentation

Use the [documentation index](docs/INDEX.md) for setup, parity and write boundaries.

<!-- HAPA_NODE_ATLAS_DEMO:START -->
## See It In Action

<a href="https://calderwong.github.io/hapa-node-atlas/">
  <img src="https://calderwong.github.io/hapa-node-atlas/assets/atalas-hero-loop-poster.jpg" alt="Hapa Node Atlas live demo" width="360">
</a>

[Open the Hapa Node Atlas demo](https://calderwong.github.io/hapa-node-atlas/)
<!-- HAPA_NODE_ATLAS_DEMO:END -->

See the [source documentation index](docs/INDEX.md) for interfaces and write effects.
