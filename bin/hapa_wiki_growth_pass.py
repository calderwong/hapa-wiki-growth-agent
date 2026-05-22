#!/usr/bin/env python3
"""Bounded local Hapa wiki growth pass.

Reads a tiny unprocessed slice from Cards/, Artifacts/, and MassiveHistory/;
asks local MTPLX/Qwen for structured synthesis; writes controlled draft pages;
and records an append-only ledger. Designed for repeatable Hermes cron use.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import textwrap
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

WIKI = Path(os.environ.get("HAPA_WIKI_ROOT", "/Users/calderwong/Desktop/Hapa_Worldbuilding_Wiki"))
WORKSPACE = Path(os.environ.get("HAPA_GROWTH_AGENT_ROOT", "/Users/calderwong/Desktop/hapa-wiki-growth-agent"))
STATE_DIR = WORKSPACE / "state"
PROMPT_DIR = WORKSPACE / "prompts"
LOCAL_BASE_URL = os.environ.get("MTPLX_QWEN_BASE_URL", "http://127.0.0.1:8000/v1")
LOCAL_MODEL = os.environ.get("MTPLX_QWEN_MODEL", "mtplx-qwen36-27b-optimized-speed")
API_KEY = os.environ.get("MTPLX_QWEN_API_KEY", "local")

TARGET_ROOTS = ["Cards", "Artifacts", "MassiveHistory"]
SKIP_PARTS = {"Agent Drafted Cards", "Auto Growth", ".obsidian", ".git"}

SYSTEM_PROMPT = """You are the bounded Hapa Wiki Growth Agent running locally on MTPLX/Qwen.

Mission: incrementally improve Calder's Hapa Worldbuilding Wiki by reading a small slice of Cards/Artifacts/MassiveHistory and producing grounded, useful additions.

Rules:
- Use ONLY the supplied source excerpts. Do not invent facts beyond them.
- Clearly mark speculation as "Thought" or "Open question".
- Prefer connections to existing Hapa concepts, Names, Cards, Canon, Systems, Nodes, and Development pages, but only when the excerpt supports the association.
- Output strict JSON only. No markdown fences. Do not include scratchpad, analysis, or Thinking Process text.
- Keep each pass small, concrete, and useful.
- If source material is too fragmentary, say so and produce fewer additions.
- Every proposed wiki addition must include provenance listing the source relative paths.

Tone: careful archivist + creative lorekeeper. Respect uncertainty. Avoid grandiose overclaims.
"""

USER_TEMPLATE = """Process this bounded wiki slice.

Pass id: {pass_id}
Source files:
{source_list}

Excerpts:
{excerpts}

Return JSON with exactly these keys:
{{
  "summary": "3-6 sentence grounded summary of what this pass learned",
  "articles": [
    {{
      "title": "short wiki article title",
      "body": "markdown body with sections: Summary, Evidence, Connections, Thoughts, Tasks, Open Questions, Provenance",
      "tags": ["hapa", "auto-growth"]
    }}
  ],
  "connections": [
    {{"from": "source or concept", "to": "target concept/page", "reason": "grounded reason", "confidence": "low|medium|high"}}
  ],
  "tasks": ["concrete follow-up task"],
  "open_questions": ["question that needs human or future-agent review"],
  "lore_media_account": {{
    "title": "creative lore dispatch title",
    "body": "first-person or field-report style markdown account of what the agent learned and did; 500-900 words max; must remain grounded in the source excerpts"
  }},
  "hapa_card": {{
    "title": "card title encapsulating the pass",
    "type": "artifact|concept|protocol|theme|event|identity|character",
    "body": "markdown card with sections: Card Text, Meaning, Signals, Reversed/Failure Mode, Source Echoes, Links To, Provenance"
  }}
}}
"""


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def slugify(text: str, max_len: int = 80) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return (text or "untitled")[:max_len].strip("-")


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def save_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def rel(path: Path) -> str:
    return str(path.relative_to(WIKI))


def candidate_files() -> List[Path]:
    out: List[Path] = []
    for root_name in TARGET_ROOTS:
        root = WIKI / root_name
        if not root.exists():
            continue
        for path in root.rglob("*.md"):
            if any(part in SKIP_PARTS for part in path.parts):
                continue
            if path.stat().st_size < 80:
                continue
            out.append(path)
    # Oldest mtime first within major roots, then path for stable chewing.
    out.sort(key=lambda p: (p.parts[len(WIKI.parts)] if len(p.parts) > len(WIKI.parts) else "", p.stat().st_mtime, str(p)))
    return out


def select_batch(max_files: int, char_budget: int) -> List[Tuple[Path, str]]:
    processed = set(load_json(STATE_DIR / "processed.json", []))
    batch: List[Tuple[Path, str]] = []
    used = 0
    for path in candidate_files():
        rp = rel(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        key = f"{rp}:{digest}"
        if key in processed:
            continue
        try:
            text = path.read_text(errors="replace")
        except Exception:
            continue
        text = text.strip()
        if not text:
            continue
        excerpt_budget = max(1200, min(5000, char_budget - used))
        excerpt = text[:excerpt_budget]
        batch.append((path, excerpt))
        used += len(excerpt)
        if len(batch) >= max_files or used >= char_budget:
            break
    return batch


def build_prompt(pass_id: str, batch: List[Tuple[Path, str]]) -> str:
    source_list = "\n".join(f"- {rel(p)} ({p.stat().st_size} bytes)" for p, _ in batch)
    chunks = []
    for p, excerpt in batch:
        chunks.append(f"\n--- SOURCE: {rel(p)} ---\n{excerpt}\n")
    return USER_TEMPLATE.format(pass_id=pass_id, source_list=source_list, excerpts="\n".join(chunks))


def call_local_qwen(prompt: str, timeout: int = 900) -> str:
    url = LOCAL_BASE_URL.rstrip("/") + "/chat/completions"
    payload = {
        "model": LOCAL_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.45,
        "max_tokens": 6000,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def parse_json_response(text: str) -> Dict[str, Any]:
    text = text.strip()
    # Local reasoning models sometimes prepend visible scratchpad ending in </think>.
    # Ignore everything before that marker when present.
    if "</think>" in text:
        text = text.split("</think>", 1)[1].strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    # Prefer a JSON object that starts at the beginning of a line; avoid pseudo-JSON
    # examples in model scratchpads such as `{title: ...}`.
    match = re.search(r"(?m)^\s*\{", text)
    if not match:
        raise ValueError("no JSON object found")
    start = match.start()
    end = text.rfind("}")
    if end <= start:
        raise ValueError("unterminated JSON object")
    text = text[start:end+1]
    data = json.loads(text)
    required = ["summary", "articles", "connections", "tasks", "open_questions", "lore_media_account", "hapa_card"]
    for key in required:
        if key not in data:
            raise ValueError(f"missing key {key}")
    return data


def frontmatter(title: str, kind: str, pass_id: str, sources: List[str], extra: Dict[str, Any] | None = None) -> str:
    extra = extra or {}
    lines = ["---", f"title: {json.dumps(title, ensure_ascii=False)}", f"type: {kind}", "status: draft", "generated_by: hapa-wiki-growth-agent", f"pass_id: {pass_id}", f"created: {now_utc().isoformat()}", "sources:"]
    lines += [f"  - {json.dumps(s, ensure_ascii=False)}" for s in sources]
    for k, v in extra.items():
        lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    lines.append("---\n")
    return "\n".join(lines)


def write_outputs(pass_id: str, data: Dict[str, Any], sources: List[str], dry_run: bool) -> List[str]:
    written: List[str] = []
    stamp = pass_id
    article_dir = WIKI / "Development" / "Auto Growth"
    lore_dir = WIKI / "Lore" / "Media Accounts"
    card_dir = WIKI / "Cards" / "Agent Drafted Cards"

    def write_page(folder: Path, title: str, kind: str, body: str, extra: Dict[str, Any] | None = None) -> str:
        path = folder / f"{stamp}-{slugify(title)}.md"
        content = frontmatter(title, kind, pass_id, sources, extra) + f"# {title}\n\n" + body.strip() + "\n"
        if not dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        return str(path)

    for article in data.get("articles", [])[:2]:
        written.append(write_page(article_dir, str(article.get("title", "Growth Note")), "auto_growth_article", str(article.get("body", "")), {"tags": article.get("tags", [])}))

    lore = data.get("lore_media_account") or {}
    written.append(write_page(lore_dir, str(lore.get("title", "Growth Dispatch")), "lore_media_account", str(lore.get("body", ""))))

    card = data.get("hapa_card") or {}
    written.append(write_page(card_dir, str(card.get("title", "Growth Card")), "hapa_card_draft", str(card.get("body", "")), {"card_type": card.get("type", "concept")}))
    return written


def append_ledgers(pass_id: str, data: Dict[str, Any], sources: List[str], written: List[str], dry_run: bool) -> None:
    entry = {
        "pass_id": pass_id,
        "created": now_utc().isoformat(),
        "dry_run": dry_run,
        "sources": sources,
        "written": written,
        "summary": data.get("summary", ""),
        "connections": data.get("connections", [])[:20],
        "tasks": data.get("tasks", [])[:20],
        "open_questions": data.get("open_questions", [])[:20],
    }
    if not dry_run:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with (STATE_DIR / "ledger.jsonl").open("a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        ledger = WIKI / "Operations" / "Hapa Wiki Growth Ledger.md"
        ledger.parent.mkdir(parents=True, exist_ok=True)
        if not ledger.exists():
            ledger.write_text("---\ntitle: Hapa Wiki Growth Ledger\ntype: operations_ledger\nstatus: active\n---\n\n# Hapa Wiki Growth Ledger\n\n")
        with ledger.open("a") as f:
            f.write(f"\n## {pass_id}\n\n")
            f.write(f"Created: {entry['created']}\n\n")
            f.write("### Sources\n" + "\n".join(f"- [[{s}]]" for s in sources) + "\n\n")
            f.write("### Summary\n" + str(data.get("summary", "")) + "\n\n")
            f.write("### Written\n" + "\n".join(f"- {w}" for w in written) + "\n\n")
            if data.get("tasks"):
                f.write("### Tasks\n" + "\n".join(f"- [ ] {t}" for t in data.get("tasks", [])) + "\n\n")
            if data.get("open_questions"):
                f.write("### Open Questions\n" + "\n".join(f"- {q}" for q in data.get("open_questions", [])) + "\n")


def mark_processed(batch: List[Tuple[Path, str]], dry_run: bool) -> None:
    if dry_run:
        return
    processed = set(load_json(STATE_DIR / "processed.json", []))
    for p, _ in batch:
        digest = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        processed.add(f"{rel(p)}:{digest}")
    save_json(STATE_DIR / "processed.json", sorted(processed))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-files", type=int, default=int(os.environ.get("HAPA_GROWTH_MAX_FILES", "2")))
    parser.add_argument("--char-budget", type=int, default=int(os.environ.get("HAPA_GROWTH_CHAR_BUDGET", "14000")))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()

    if not WIKI.exists():
        print(f"ERROR: wiki not found: {WIKI}", file=sys.stderr)
        return 2
    pass_id = now_utc().strftime("%Y%m%dT%H%M%SZ")
    batch = select_batch(args.max_files, args.char_budget)
    if not batch:
        print("No unprocessed wiki files found for Hapa Wiki Growth Agent.")
        return 0
    prompt = build_prompt(pass_id, batch)
    PROMPT_DIR.mkdir(parents=True, exist_ok=True)
    (PROMPT_DIR / f"{pass_id}.prompt.md").write_text(prompt)
    sources = [rel(p) for p, _ in batch]

    try:
        raw = call_local_qwen(prompt, timeout=args.timeout)
        (PROMPT_DIR / f"{pass_id}.raw.txt").write_text(raw)
        data = parse_json_response(raw)
    except Exception as exc:
        fail = {"pass_id": pass_id, "created": now_utc().isoformat(), "sources": sources, "error": repr(exc)}
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with (STATE_DIR / "failures.jsonl").open("a") as f:
            f.write(json.dumps(fail, ensure_ascii=False) + "\n")
        print(f"Hapa Wiki Growth Agent failed on {pass_id}: {exc}")
        return 1

    written = write_outputs(pass_id, data, sources, args.dry_run)
    append_ledgers(pass_id, data, sources, written, args.dry_run)
    mark_processed(batch, args.dry_run)
    print(f"Hapa Wiki Growth Agent pass {pass_id} {'DRY-RUN ' if args.dry_run else ''}complete.")
    print(f"Sources: {len(sources)}")
    for s in sources:
        print(f"- {s}")
    print("Written/planned:")
    for w in written:
        print(f"- {w}")
    print("Summary:")
    print(str(data.get("summary", "")).strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
