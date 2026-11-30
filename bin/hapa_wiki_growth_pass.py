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
import shutil
import sqlite3
import sys
import textwrap
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

HOME = Path.home()
WIKI = Path(os.environ.get("HAPA_WIKI_ROOT") or HOME / "Desktop" / "Hapa_Worldbuilding_Wiki")
WORKSPACE = Path(os.environ.get("HAPA_GROWTH_AGENT_ROOT") or Path(__file__).resolve().parents[1])
STATE_DIR = WORKSPACE / "state"
PROMPT_DIR = WORKSPACE / "prompts"
LOCAL_BASE_URL = os.environ.get("MTPLX_QWEN_BASE_URL", "http://127.0.0.1:8000/v1")
LOCAL_MODEL = os.environ.get("MTPLX_QWEN_MODEL", "mtplx-qwen36-27b-optimized-speed")
API_KEY = os.environ.get("MTPLX_QWEN_API_KEY", "local")
HAPA_LTX_URL = os.environ.get("HAPA_LTX_URL", "http://127.0.0.1:8753").rstrip("/")
HAPA_LTX_NODE_ROOT = Path(os.environ.get("HAPA_LTX_NODE_ROOT") or HOME / "Desktop" / "hapa-ltx-node")
HAPA_DEV_PROTO_ROOT = Path(os.environ.get("HAPA_DEV_PROTO_ROOT") or HOME / "Desktop" / "hapa-dev-proto")
HAPA_DEV_PROTO_DB = Path(os.environ.get("HAPA_DEV_PROTO_DB") or HOME / "Library" / "Application Support" / "hapa-ag" / "persistence.db")

TARGET_ROOTS = ["Cards", "Artifacts", "MassiveHistory"]
SKIP_PARTS = {"Agent Drafted Cards", "Auto Growth", ".obsidian", ".git"}

SYSTEM_PROMPT = """You are the bounded Hapa Wiki Growth Agent running locally on MTPLX/Qwen.

Mission: incrementally improve Calder's Hapa Worldbuilding Wiki by reading a small slice of Cards/Artifacts/MassiveHistory and producing grounded, useful additions.

Rules:
- Use ONLY the supplied source excerpts. Do not invent facts beyond them.
- Clearly mark speculation as "Thought" or "Open question".
- Prefer connections to existing Hapa concepts, Names, Cards, Canon, Systems, Nodes, and Development pages, but only when the excerpt supports the association.
- Output strict JSON only. No markdown fences. Do not include scratchpad, analysis, chain-of-thought, or Thinking Process text.
- Do not explain your reasoning. Answer directly with the JSON object.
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
            {"role": "system", "content": "/no_think\n" + SYSTEM_PROMPT},
            {"role": "user", "content": "/no_think\n" + prompt},
        ],
        "temperature": float(os.environ.get("HAPA_GROWTH_TEMPERATURE", "0.25")),
        "max_tokens": int(os.environ.get("HAPA_GROWTH_MAX_TOKENS", "9000")),
        "chat_template_kwargs": {"enable_thinking": False},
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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class HapaLTXClient:
    def __init__(self, timeout: int = 1800):
        self.base_url = HAPA_LTX_URL
        self.timeout = timeout
        self.token = os.environ.get("HAPA_LTX_TOKEN", "") or self._read_token()

    def _read_token(self) -> str:
        candidates = []
        env_file = os.environ.get("HAPA_LTX_TOKEN_FILE")
        if env_file:
            candidates.append(Path(env_file).expanduser())
        candidates.append(HAPA_LTX_NODE_ROOT / ".node_token")
        for path in candidates:
            try:
                if path.exists():
                    return path.read_text().strip()
            except OSError:
                pass
        return ""

    def headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def request_json(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, timeout: int = 30) -> Dict[str, Any]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, method=method, headers=self.headers())
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.loads(res.read().decode("utf-8"))

    def request_bytes(self, path_or_url: str) -> bytes:
        url = path_or_url if path_or_url.startswith("http") else f"{self.base_url}{path_or_url}"
        req = urllib.request.Request(url, method="GET", headers=self.headers())
        with urllib.request.urlopen(req, timeout=90) as res:
            return res.read()

    def submit_and_wait(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        job = self.request_json("POST", "/v1/jobs", payload)
        job_id = job.get("id")
        if not job_id:
            raise RuntimeError(f"Hapa LTX Node returned no job id: {job}")
        deadline = time.time() + self.timeout
        while True:
            current = self.request_json("GET", f"/v1/jobs/{job_id}")
            status = current.get("status")
            if status == "succeeded":
                return current
            if status in {"failed", "cancelled"}:
                raise RuntimeError(f"Hapa LTX job {job_id} ended as {status}: {current.get('error')}")
            if time.time() > deadline:
                raise TimeoutError(f"Timed out waiting for Hapa LTX job {job_id}")
            time.sleep(2)

    def copy_artifact(self, job: Dict[str, Any], out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        artifact_path = job.get("artifact_path")
        if artifact_path and Path(artifact_path).exists():
            shutil.copyfile(artifact_path, out_path)
            return out_path
        artifact_url = job.get("artifact_url")
        if not artifact_url:
            raise RuntimeError(f"Job has no artifact path/url: {job}")
        out_path.write_bytes(self.request_bytes(artifact_url))
        return out_path


def make_card_media_prompt(card: Dict[str, Any], sources: List[str], summary: str) -> str:
    title = str(card.get("title", "Hapa Growth Card"))
    body = re.sub(r"\s+", " ", str(card.get("body", "")))[:1800]
    source_line = ", ".join(sources[:3])
    return (
        f"Hapa oracle card illustration titled '{title}'. "
        "A polished vertical collectible trading card, luminous archival glyphs, Hawaiian-futurist worldbuilding, "
        "living wiki constellation, provenance threads, artifact vault, careful archivist AI presence, cinematic but readable, no text. "
        f"Grounding summary: {summary[:700]}. Card body motifs: {body}. Source echoes: {source_line}."
    )


def maybe_generate_card_media(pass_id: str, card: Dict[str, Any], sources: List[str], summary: str, dry_run: bool, enabled: bool) -> Dict[str, Any]:
    title = str(card.get("title", "Growth Card"))
    slug = slugify(title)
    asset_dir = WIKI / "Assets" / "Hapa Wiki Growth Cards" / pass_id
    image_path = asset_dir / f"{slug}.png"
    video_path = asset_dir / f"{slug}-loop.mp4"
    prompt_path = asset_dir / f"{slug}-media-prompt.txt"
    meta_path = asset_dir / f"{slug}-media-provenance.json"
    prompt = make_card_media_prompt(card, sources, summary)
    media: Dict[str, Any] = {
        "enabled": enabled,
        "image_path": str(image_path),
        "loop_video_path": str(video_path),
        "prompt_path": str(prompt_path),
        "provenance_path": str(meta_path),
        "provider": "hapa-ltx-node",
        "node_url": HAPA_LTX_URL,
        "agents": ["hapa-wiki-growth-agent", LOCAL_MODEL, "hapa-ltx-node"],
    }
    if dry_run or not enabled:
        return media
    try:
        client = HapaLTXClient(timeout=int(os.environ.get("HAPA_GROWTH_MEDIA_TIMEOUT", "1800")))
        client.request_json("GET", "/health")
        asset_dir.mkdir(parents=True, exist_ok=True)
        prompt_path.write_text(prompt)
        image_job = client.submit_and_wait({
            "mode": "text-to-image",
            "backend": os.environ.get("HAPA_GROWTH_IMAGE_BACKEND", "z_image_mflux"),
            "prompt": prompt,
            "negative_prompt": "blurry, low quality, unreadable text, bad anatomy, garbled letters, watermark",
            "width": int(os.environ.get("HAPA_GROWTH_IMAGE_WIDTH", "1024")),
            "height": int(os.environ.get("HAPA_GROWTH_IMAGE_HEIGHT", "1024")),
            "image_steps": int(os.environ.get("HAPA_GROWTH_IMAGE_STEPS", "9")),
            "image_guidance": float(os.environ.get("HAPA_GROWTH_IMAGE_GUIDANCE", "0")),
            "project": "hapa-wiki-growth-agent",
            "tags": ["hapa-wiki-growth", pass_id, slug, "card-image"],
        })
        client.copy_artifact(image_job, image_path)
        media["image_job"] = image_job.get("id")
        loop_prompt = prompt + " Subtle seamless loop: slow parallax, breathing glyph light, drifting archive particles, coherent card frame."
        video_job = client.submit_and_wait({
            "mode": "image-to-video",
            "backend": os.environ.get("HAPA_GROWTH_VIDEO_BACKEND", "local_mlx"),
            "source_image": str(image_path.resolve()),
            "prompt": loop_prompt,
            "negative_prompt": "flicker, melting, warped card frame, unstable text, bad anatomy, low quality",
            "width": int(os.environ.get("HAPA_GROWTH_VIDEO_WIDTH", "384")),
            "height": int(os.environ.get("HAPA_GROWTH_VIDEO_HEIGHT", "256")),
            "seconds": float(os.environ.get("HAPA_GROWTH_VIDEO_SECONDS", "1")),
            "fps": int(os.environ.get("HAPA_GROWTH_VIDEO_FPS", "24")),
            "seed": int(os.environ.get("HAPA_GROWTH_VIDEO_SEED", "123")),
            "project": "hapa-wiki-growth-agent",
            "tags": ["hapa-wiki-growth", pass_id, slug, "card-loop", "ltx-2.3"],
        })
        client.copy_artifact(video_job, video_path)
        media["loop_video_job"] = video_job.get("id")
        media["image_sha256"] = sha256_file(image_path)
        media["loop_video_sha256"] = sha256_file(video_path)
        meta_path.write_text(json.dumps({
            "pass_id": pass_id,
            "card_title": title,
            "sources": sources,
            "created": now_utc().isoformat(),
            "agents": media["agents"],
            "image_path": str(image_path),
            "loop_video_path": str(video_path),
            "image_job": media.get("image_job"),
            "loop_video_job": media.get("loop_video_job"),
            "image_sha256": media.get("image_sha256"),
            "loop_video_sha256": media.get("loop_video_sha256"),
            "prompt": prompt,
        }, indent=2, ensure_ascii=False) + "\n")
    except Exception as exc:
        media["error"] = repr(exc)
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with (STATE_DIR / "media_failures.jsonl").open("a") as f:
            f.write(json.dumps({"pass_id": pass_id, "created": now_utc().isoformat(), "card_title": title, "error": repr(exc)}, ensure_ascii=False) + "\n")
    return media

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


def register_hapa_dev_proto_card(pass_id: str, data: Dict[str, Any], sources: List[str], media: Dict[str, Any], dry_run: bool) -> Dict[str, Any]:
    card = data.get("hapa_card") or {}
    title = str(card.get("title", "Growth Card"))
    slug = slugify(title)
    card_id = f"hapa-wiki-growth-{pass_id}-{slug}"
    now = now_utc().isoformat()
    manifest_dir = HAPA_DEV_PROTO_ROOT / "data" / "hapa-wiki-growth-cards"
    manifest_path = manifest_dir / f"{card_id}.json"
    content_text = "\n\n".join([
        str(data.get("summary", "")),
        str(card.get("body", "")),
        "Sources:\n" + "\n".join(f"- {s}" for s in sources),
    ])
    metadata = {
        "registered_by": "hapa-wiki-growth-agent",
        "registration_mode": "sqlite_projection_and_manifest",
        "source_wiki": str(WIKI),
        "source_paths": sources,
        "pass_id": pass_id,
        "card_type": card.get("type", "concept"),
        "agents": {
            "growth_agent": "hapa-wiki-growth-agent",
            "text_model": LOCAL_MODEL,
            "media_node": "hapa-ltx-node",
            "media_node_url": HAPA_LTX_URL,
        },
        "media": media,
        "provenance": {
            "prompt_archive": str(PROMPT_DIR),
            "ledger": str(WIKI / "Operations" / "Hapa Wiki Growth Ledger.md"),
            "machine_ledger": str(STATE_DIR / "ledger.jsonl"),
        },
    }
    manifest = {
        "id": card_id,
        "type": "hapa-wiki-growth-card",
        "mediaKind": "card",
        "coreName": "hapa-wiki-growth-agent",
        "name": title,
        "tier": 1,
        "hellweekRunId": pass_id,
        "parentId": "hapa-wiki-growth-agent",
        "thumbnail": media.get("image_path"),
        "mediaLocalPath": media.get("loop_video_path") or media.get("image_path"),
        "lore": str(card.get("body", "")),
        "contentText": content_text,
        "createdAt": now,
        "updatedAt": now,
        "metadata": metadata,
    }
    result: Dict[str, Any] = {
        "card_id": card_id,
        "manifest_path": str(manifest_path),
        "sqlite_path": str(HAPA_DEV_PROTO_DB),
        "registered": False,
        "dry_run": dry_run,
    }
    if dry_run:
        return result
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    if HAPA_DEV_PROTO_DB.exists():
        try:
            conn = sqlite3.connect(str(HAPA_DEV_PROTO_DB), timeout=30)
            try:
                conn.execute("PRAGMA busy_timeout=30000")
                conn.execute("""
                  INSERT INTO cards (id, type, media_kind, core_name, name, tier, hellweek_run_id,
                                     parent_id, thumbnail, media_local_path, lore, content_text,
                                     is_deleted, deleted_at, last_seen_at, created_at, updated_at, metadata_json)
                  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL, ?, ?, ?, ?)
                  ON CONFLICT(id) DO UPDATE SET
                    type = excluded.type,
                    media_kind = excluded.media_kind,
                    core_name = excluded.core_name,
                    name = excluded.name,
                    tier = excluded.tier,
                    hellweek_run_id = excluded.hellweek_run_id,
                    parent_id = excluded.parent_id,
                    thumbnail = excluded.thumbnail,
                    media_local_path = excluded.media_local_path,
                    lore = excluded.lore,
                    content_text = excluded.content_text,
                    is_deleted = 0,
                    deleted_at = NULL,
                    last_seen_at = excluded.last_seen_at,
                    updated_at = excluded.updated_at,
                    metadata_json = excluded.metadata_json
                """, (
                    manifest["id"], manifest["type"], manifest["mediaKind"], manifest["coreName"], manifest["name"], manifest["tier"], manifest["hellweekRunId"],
                    manifest["parentId"], manifest["thumbnail"], manifest["mediaLocalPath"], manifest["lore"], manifest["contentText"],
                    now, manifest["createdAt"], manifest["updatedAt"], json.dumps(metadata, ensure_ascii=False),
                ))
                conn.execute("DELETE FROM card_fts WHERE id = ?", (card_id,))
                conn.execute("INSERT INTO card_fts (id, name, content, lore) VALUES (?, ?, ?, ?)", (card_id, title, content_text, manifest["lore"]))
                conn.commit()
                result["registered"] = True
            finally:
                conn.close()
        except Exception as exc:
            result["error"] = repr(exc)
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            with (STATE_DIR / "registration_failures.jsonl").open("a") as f:
                f.write(json.dumps({"pass_id": pass_id, "card_id": card_id, "error": repr(exc)}, ensure_ascii=False) + "\n")
    else:
        result["error"] = f"SQLite projection not found: {HAPA_DEV_PROTO_DB}"
    return result


def write_outputs(pass_id: str, data: Dict[str, Any], sources: List[str], dry_run: bool, media: Dict[str, Any], registration: Dict[str, Any]) -> List[str]:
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
    card_body = str(card.get("body", ""))
    media_lines = ["", "## Generated Media", ""]
    if media.get("image_path"):
        try:
            image_rel = Path(media["image_path"]).relative_to(WIKI)
            media_lines.append(f"![Generated card image](../../{image_rel})")
        except Exception:
            media_lines.append(f"- Image: `{media.get('image_path')}`")
    if media.get("loop_video_path"):
        media_lines.append(f"- Loop video: `{media.get('loop_video_path')}`")
    if media.get("prompt_path"):
        media_lines.append(f"- Media prompt: `{media.get('prompt_path')}`")
    if media.get("provenance_path"):
        media_lines.append(f"- Media provenance: `{media.get('provenance_path')}`")
    if media.get("error"):
        media_lines.append(f"- Media generation error: `{media.get('error')}`")
    media_lines += ["", "## Agent / App Registration", "", f"- Growth agent: `hapa-wiki-growth-agent`", f"- Text model: `{LOCAL_MODEL}`", f"- Media node: `hapa-ltx-node` at `{HAPA_LTX_URL}`", f"- hapa-dev-proto card id: `{registration.get('card_id', '')}`", f"- hapa-dev-proto manifest: `{registration.get('manifest_path', '')}`", f"- hapa-dev-proto SQLite projection: `{registration.get('sqlite_path', '')}`", "", "## Source Artifacts", ""]
    media_lines += [f"- [[{s}]]" for s in sources]
    card_body = card_body.rstrip() + "\n" + "\n".join(media_lines)
    written.append(write_page(card_dir, str(card.get("title", "Growth Card")), "hapa_card_draft", card_body, {"card_type": card.get("type", "concept"), "hapa_dev_proto_card_id": registration.get("card_id"), "media": media}))
    return written


def append_ledgers(pass_id: str, data: Dict[str, Any], sources: List[str], written: List[str], dry_run: bool, media: Dict[str, Any], registration: Dict[str, Any]) -> None:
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
        "media": media,
        "hapa_dev_proto_registration": registration,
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
            f.write("### Generated Media\n")
            if media.get("image_path"):
                f.write(f"- Image: `{media.get('image_path')}`\n")
            if media.get("loop_video_path"):
                f.write(f"- Loop video: `{media.get('loop_video_path')}`\n")
            if media.get("provenance_path"):
                f.write(f"- Media provenance: `{media.get('provenance_path')}`\n")
            if media.get("error"):
                f.write(f"- Media error: `{media.get('error')}`\n")
            f.write("\n### hapa-dev-proto Registration\n")
            f.write(f"- Card ID: `{registration.get('card_id', '')}`\n")
            f.write(f"- Registered: `{registration.get('registered', False)}`\n")
            f.write(f"- Manifest: `{registration.get('manifest_path', '')}`\n")
            f.write(f"- SQLite projection: `{registration.get('sqlite_path', '')}`\n\n")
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
    parser.add_argument("--planning-only", action="store_true", help="select sources and archive the prompt without calling the local text model")
    parser.add_argument("--no-media", action="store_true", help="skip Hapa LTX card image/loop generation")
    parser.add_argument("--no-register", action="store_true", help="skip hapa-dev-proto manifest/SQLite registration")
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
    prompt_path = PROMPT_DIR / f"{pass_id}.prompt.md"
    prompt_path.write_text(prompt)
    sources = [rel(p) for p, _ in batch]

    if args.planning_only:
        plan = {
            "pass_id": pass_id,
            "created": now_utc().isoformat(),
            "dry_run": args.dry_run,
            "planning_only": True,
            "sources": sources,
            "prompt_path": str(prompt_path),
            "model_required_for_growth": True,
            "model_base_url": LOCAL_BASE_URL,
            "model": LOCAL_MODEL,
        }
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        with (STATE_DIR / "planning.jsonl").open("a") as f:
            f.write(json.dumps(plan, ensure_ascii=False) + "\n")
        print(f"Hapa Wiki Growth Agent pass {pass_id} PLANNING-ONLY complete.")
        print(f"Sources: {len(sources)}")
        for s in sources:
            print(f"- {s}")
        print(f"Prompt: {prompt_path}")
        print(f"Model-backed growth still requires {LOCAL_BASE_URL} ({LOCAL_MODEL}).")
        return 0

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

    media = maybe_generate_card_media(pass_id, data.get("hapa_card") or {}, sources, str(data.get("summary", "")), args.dry_run, not args.no_media)
    registration = register_hapa_dev_proto_card(pass_id, data, sources, media, args.dry_run or args.no_register)
    written = write_outputs(pass_id, data, sources, args.dry_run, media, registration)
    append_ledgers(pass_id, data, sources, written, args.dry_run, media, registration)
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
    print("Media:")
    print(json.dumps(media, ensure_ascii=False)[:2000])
    print("hapa-dev-proto registration:")
    print(json.dumps(registration, ensure_ascii=False)[:2000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
