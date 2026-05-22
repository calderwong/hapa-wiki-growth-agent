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
- README screenshots: not yet captured in this normalization pass unless an existing screenshot section above says otherwise.
