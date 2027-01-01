"""Content-addressed incremental scene render cache for `agent-motion-video`.

Hashes each scene's manifest slice, audio/cue timing, scoped `shots.js` body,
`studio.html` + local scripts, referenced visual/video assets, and render settings
so re-rendering a multi-scene film after tweaking one scene reuses cached H.264
scene chunks losslessly (`-c:v copy` splice) and re-renders only dirty scenes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from .authoring import STUDIO_FORMAT

SCENE_CACHE_VERSION = "amv-scene-cache-v1"
DEFAULT_CACHE_RELDIR = Path(".amv_cache") / "scenes"
_LARGE_ASSET_HASH_THRESHOLD = 8 * 1024 * 1024  # 8 MiB
_CHUNK_SAMPLE_BYTES = 256 * 1024

_SCRIPT_SRC_RE = re.compile(r'<script\b[^>]*\bsrc\s*=\s*["\']([^"\']+)["\']', re.IGNORECASE)
_GLOBAL_TIMELINE_REF_RE = re.compile(
    r"\b(?:globalSec|globalFrame|totalSec|timeline_seconds|progress)\b"
)

_ASSETS_DIR = Path(__file__).with_name("assets")
_BUILTIN_ASSETS = (
    _ASSETS_DIR / "amv_craft.js",
    _ASSETS_DIR / "amv_recipes.js",
    _ASSETS_DIR / "launch.js",
)

# Top-level manifest keys that can affect rendered pixels (independent of audio mix/BGM)
_VISUAL_MANIFEST_KEYS = (
    "format",
    "profile",
    "mode",
    "example",
    "film_id",
    "title",
    "brand",
    "theme",
    "palette",
    "aspect",
    "tag",
    "footer",
    "viewport_title",
    "look",
    "post_fx",
    "chrome",
    "subtitle",
    "subtitle_theme",
    "subtitle_style",
    "subtitle_motion",
    "fonts",
    "init_hook",
    "init_data_json",
    "reframe",
)

_VISUAL_RENDER_KEYS = (
    "motion_blur_samples",
    "shutter_span",
    "scene_scale",
    "shutter_samples",
)


def default_scene_cache_dir(project_dir: Path) -> Path:
    """Return the default per-project incremental scene cache directory."""
    return (Path(project_dir).resolve() / DEFAULT_CACHE_RELDIR).resolve()


def hash_file_fast(path: Path) -> str:
    """Deterministic digest of a project asset (exact SHA-256 <= 8 MiB; sampled+stat for huge B-roll)."""
    resolved = Path(path).resolve()
    st = resolved.stat()
    size = st.st_size
    h = hashlib.sha256()
    if size <= _LARGE_ASSET_HASH_THRESHOLD:
        with resolved.open("rb") as fh:
            for block in iter(lambda: fh.read(131072), b""):
                h.update(block)
        return f"sha256:{h.hexdigest()}"

    h.update(f"sampled:{size}:{st.st_mtime_ns}:".encode())
    with resolved.open("rb") as fh:
        h.update(fh.read(_CHUNK_SAMPLE_BYTES))
        mid = max(0, (size // 2) - (_CHUNK_SAMPLE_BYTES // 2))
        fh.seek(mid)
        h.update(fh.read(_CHUNK_SAMPLE_BYTES))
        fh.seek(max(0, size - _CHUNK_SAMPLE_BYTES))
        h.update(fh.read(_CHUNK_SAMPLE_BYTES))
    return f"sampled256:{h.hexdigest()}"


def _skip_js_string(text: str, idx: int) -> int:
    """Advance past a single/double/template JS string starting at text[idx]."""
    quote = text[idx]
    n = len(text)
    i = idx + 1
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if quote == "`" and ch == "$" and i + 1 < n and text[i + 1] == "{":
            # Nested template expression
            i += 2
            depth = 1
            while i < n and depth > 0:
                c = text[i]
                if c in ("'", '"', "`"):
                    i = _skip_js_string(text, i)
                    continue
                if c == "/" and i + 1 < n and text[i + 1] in ("/", "*"):
                    i = _skip_js_comment(text, i)
                    continue
                if c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                i += 1
            continue
        if ch == quote:
            return i + 1
        i += 1
    return n


def _skip_js_comment(text: str, idx: int) -> int:
    """Advance past a // or /* */ JS comment starting at text[idx]."""
    n = len(text)
    if idx + 1 < n and text[idx + 1] == "/":
        nl = text.find("\n", idx + 2)
        return n if nl == -1 else nl + 1
    if idx + 1 < n and text[idx + 1] == "*":
        end = text.find("*/", idx + 2)
        return n if end == -1 else end + 2
    return idx + 1


def _find_matching_brace(text: str, open_idx: int) -> int:
    """Find matching '}' for '{' at open_idx, ignoring strings and comments. Returns -1 if unmatched."""
    n = len(text)
    depth = 0
    i = open_idx
    while i < n:
        ch = text[i]
        if ch in ("'", '"', "`"):
            i = _skip_js_string(text, i)
            continue
        if ch == "/" and i + 1 < n and text[i + 1] in ("/", "*"):
            i = _skip_js_comment(text, i)
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _parse_top_level_object_properties(obj_body: str) -> dict[str, str] | None:
    """Parse top-level property entries of a JS object literal into {key: entry_source}.

    Returns None if syntax contains spreads or constructs that cannot be safely isolated.
    """
    props: dict[str, str] = {}
    n = len(obj_body)
    i = 0

    def _skip_ws_comments(pos: int) -> int:
        while pos < n:
            if obj_body[pos].isspace():
                pos += 1
                continue
            if obj_body[pos] == "/" and pos + 1 < n and obj_body[pos + 1] in ("/", "*"):
                pos = _skip_js_comment(obj_body, pos)
                continue
            break
        return pos

    while i < n:
        i = _skip_ws_comments(i)
        if i >= n:
            break
        if obj_body[i] == ",":
            i += 1
            continue
        if obj_body[i : i + 3] == "...":
            return None  # spread property cannot be cleanly partitioned

        entry_start = i
        # Optional async / get / set prefix
        for kw in ("async", "get", "set"):
            if obj_body.startswith(kw, i) and i + len(kw) < n and obj_body[i + len(kw)].isspace():
                i = _skip_ws_comments(i + len(kw))
                break

        # Property key: identifier or string literal
        if i >= n:
            return None
        if obj_body[i] in ("'", '"'):
            end_str = _skip_js_string(obj_body, i)
            key_name = obj_body[i + 1 : end_str - 1]
            i = end_str
        else:
            m = re.match(r"[A-Za-z_$][A-Za-z0-9_$]*", obj_body[i:])
            if not m:
                return None
            key_name = m.group(0)
            i += len(key_name)

        # Scan forward until top-level comma or end of object body
        brace_d = 0
        paren_d = 0
        brack_d = 0
        while i < n:
            ch = obj_body[i]
            if ch in ("'", '"', "`"):
                i = _skip_js_string(obj_body, i)
                continue
            if ch == "/" and i + 1 < n and obj_body[i + 1] in ("/", "*"):
                i = _skip_js_comment(obj_body, i)
                continue
            if ch == "{":
                brace_d += 1
            elif ch == "}":
                brace_d -= 1
            elif ch == "(":
                paren_d += 1
            elif ch == ")":
                paren_d -= 1
            elif ch == "[":
                brack_d += 1
            elif ch == "]":
                brack_d -= 1
            elif ch == "," and brace_d == 0 and paren_d == 0 and brack_d == 0:
                break
            i += 1

        if brace_d != 0 or paren_d != 0 or brack_d != 0:
            return None
        entry_src = obj_body[entry_start:i].strip()
        if key_name in props:
            return None
        props[key_name] = entry_src
        if i < n and obj_body[i] == ",":
            i += 1

    return props


def extract_scene_shots_scope(shots_js_text: str, scene_key: str) -> tuple[str, bool]:
    """Isolate shared preamble/epilogue + `scene_key` body from `window.shots = { ... }`.

    Returns `(scoped_source, is_scoped)`. Falls back conservatively to the full
    file whenever `shots.js` uses dynamic assignment, spreads, or cross-scene calls.
    """
    matches = list(re.finditer(r"\bwindow\.shots\s*=\s*\{", shots_js_text))
    if len(matches) != 1:
        return shots_js_text, False
    match = matches[0]
    open_idx = match.end() - 1
    close_idx = _find_matching_brace(shots_js_text, open_idx)
    if close_idx < 0:
        return shots_js_text, False

    obj_body = shots_js_text[open_idx + 1 : close_idx]
    props = _parse_top_level_object_properties(obj_body)
    if props is None or scene_key not in props:
        return shots_js_text, False

    own_src = props[scene_key]
    # Conservatively fall back to full file if this scene calls another scene directly
    other_keys = [k for k in props if k != scene_key]
    for other in other_keys:
        if re.search(rf"\bshots\s*(?:\.\s*{re.escape(other)}\b|\[\s*['\"]{re.escape(other)}['\"]\s*\])", own_src):
            return shots_js_text, False

    preamble = shots_js_text[: match.start()]
    epilogue = shots_js_text[close_idx + 1 :]
    scoped = f"{preamble}\n/*__AMV_SCENE_SCOPE:{scene_key}__*/\n{own_src}\n/*__AMV_EPILOGUE__*/\n{epilogue}"
    return scoped, True


def _collect_local_scripts(studio_html: Path, project_dir: Path) -> list[Path]:
    """Collect local JS scripts referenced by `studio.html` in declaration order."""
    root = project_dir.resolve()
    html_text = studio_html.read_text(encoding="utf-8")
    scripts: list[Path] = []
    seen: set[Path] = set()
    for match in _SCRIPT_SRC_RE.finditer(html_text):
        src = match.group(1).strip()
        if not src or src.startswith(("http://", "https://", "//", "data:")):
            continue
        candidate = (studio_html.parent / src).resolve()
        if candidate.is_relative_to(root) and candidate.is_file() and candidate not in seen:
            seen.add(candidate)
            scripts.append(candidate)
    return scripts


def _scene_depends_on_global_timeline(manifest: dict, scoped_js: str) -> bool:
    """Detect whether global film position (`start_frame`, `total_frames`) can affect pixels."""
    chrome = manifest.get("chrome")
    if isinstance(chrome, dict) and chrome.get("progress_bar") is True:
        return True
    if manifest.get("profile") in ("launch", "tutorial"):
        return True
    if manifest.get("format") != STUDIO_FORMAT:
        return True
    return bool(_GLOBAL_TIMELINE_REF_RE.search(scoped_js))


def compute_scene_cache_key(
    *,
    manifest: dict,
    plan: dict,
    studio_html: Path,
    project_dir: Path,
    width: int,
    height: int,
    fps: int,
    capture: str,
    supersample: float,
    crf: int,
    jpeg_quality: int,
    total_frames: int,
) -> dict[str, Any]:
    """Compute a deterministic SHA-256 content key for a single rendered scene chunk."""
    root = Path(project_dir).resolve()
    html_path = Path(studio_html).resolve()
    sk = str(plan["scene_key"])
    scenes = manifest.get("scenes") or []
    scene_cfg = next((sc for sc in scenes if isinstance(sc, dict) and sc.get("key") == sk), {})

    # 1. Global visual manifest subset (ignoring unrelated scenes and pure audio mix keys)
    global_visual: dict[str, Any] = {}
    for k in _VISUAL_MANIFEST_KEYS:
        if k in manifest:
            global_visual[k] = manifest[k]
    render_cfg = manifest.get("render") or {}
    render_visual = {k: render_cfg[k] for k in _VISUAL_RENDER_KEYS if k in render_cfg}

    # 2. Studio HTML & referenced scripts (with smart per-scene scoping on shots.js)
    html_digest = hash_file_fast(html_path)
    script_hashes: dict[str, str] = {}
    combined_js_for_scan: list[str] = []
    scoped_shots_used = False

    for script_path in _collect_local_scripts(html_path, root):
        rel = script_path.relative_to(root).as_posix()
        if script_path.name == "shots.js":
            raw_js = script_path.read_text(encoding="utf-8", errors="replace")
            scoped_src, is_scoped = extract_scene_shots_scope(raw_js, sk)
            scoped_shots_used = is_scoped
            combined_js_for_scan.append(scoped_src)
            script_hashes[rel] = (
                f"scoped:{hashlib.sha256(scoped_src.encode('utf-8')).hexdigest()}"
                if is_scoped
                else f"full:{hashlib.sha256(raw_js.encode('utf-8')).hexdigest()}"
            )
        else:
            script_hashes[rel] = hash_file_fast(script_path)
            if script_path.name not in ("amv_3d.js", "amv_craft.js", "amv_recipes.js"):
                try:
                    combined_js_for_scan.append(script_path.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass

    # Built-in assets injected dynamically by stage.py
    builtin_hashes: dict[str, str] = {}
    for asset_file in _BUILTIN_ASSETS:
        if asset_file.is_file():
            builtin_hashes[asset_file.name] = hash_file_fast(asset_file)

    # 3. Referenced files (studio_assets, fonts, init_data_json, scene figures & video track)
    asset_hashes: dict[str, str] = {}
    for name, rel_path in sorted((manifest.get("studio_assets") or {}).items()):
        if isinstance(rel_path, str) and not Path(rel_path).is_absolute():
            fp = (root / rel_path).resolve()
            if fp.is_relative_to(root) and fp.is_file():
                asset_hashes[f"studio_asset:{name}"] = hash_file_fast(fp)

    if init_rel := manifest.get("init_data_json"):
        if isinstance(init_rel, str):
            fp = (root / init_rel).resolve()
            if fp.is_relative_to(root) and fp.is_file():
                asset_hashes["init_data_json"] = hash_file_fast(fp)

    for idx, font_entry in enumerate(manifest.get("fonts") or []):
        if isinstance(font_entry, dict) and isinstance(font_entry.get("src"), str):
            fp = (root / font_entry["src"]).resolve()
            if fp.is_relative_to(root) and fp.is_file():
                asset_hashes[f"font:{idx}:{font_entry['src']}"] = hash_file_fast(fp)

    for field_name in ("figure", "before", "after"):
        ref = scene_cfg.get(field_name)
        if isinstance(ref, str) and ref.strip():
            fp = (root / ref.strip()).resolve()
            if fp.is_relative_to(root) and fp.is_file():
                asset_hashes[f"scene:{field_name}:{ref.strip()}"] = hash_file_fast(fp)

    raw_video = scene_cfg.get("video")
    if raw_video:
        vid_rel = raw_video if isinstance(raw_video, str) else raw_video.get("file")
        if isinstance(vid_rel, str) and vid_rel.strip():
            fp = (root / vid_rel.strip()).resolve()
            if fp.is_relative_to(root) and fp.is_file():
                asset_hashes[f"scene:video:{vid_rel.strip()}"] = hash_file_fast(fp)

    # 4. Plan timing slice
    global_sensitive = _scene_depends_on_global_timeline(manifest, "\n".join(combined_js_for_scan))
    cues_norm = [[round(float(cs), 6), round(float(ce), 6), str(sh)] for cs, ce, sh in (plan.get("cues") or [])]
    cut_secs_norm = [round(float(c), 6) for c in (plan.get("cut_secs") or [])]
    plan_slice: dict[str, Any] = {
        "scene_key": sk,
        "n_frames": int(plan["n_frames"]),
        "tail_overlap_frames": int(plan.get("tail_overlap_frames", 0)),
        "stage_sec": round(float(plan.get("stage_sec", int(plan["n_frames"]) / max(1, fps))), 6),
        "caption_end": plan.get("caption_end"),
        "has_cuts_timescale": "cuts" in plan,
        "cut_secs": cut_secs_norm,
        "cues": cues_norm,
    }
    if global_sensitive:
        plan_slice["start_frame"] = int(plan.get("start_frame", 0))
        plan_slice["total_frames"] = int(total_frames)

    # Strip pure-audio recording path if present so re-recording without timing change doesn't confuse visual key?
    # Keep scene_cfg as-is except pure audio-only keys that cannot alter visual frames.
    scene_visual = {k: v for k, v in scene_cfg.items() if k not in ("recording", "music_gain")}

    payload = {
        "schema_version": SCENE_CACHE_VERSION,
        "dimensions": {"width": int(width), "height": int(height), "fps": int(fps)},
        "encode": {
            "capture": str(capture).lower(),
            "supersample": round(float(supersample), 4),
            "crf": int(crf),
            "jpeg_quality": int(jpeg_quality),
            "has_video": bool(raw_video),
        },
        "global_visual": global_visual,
        "render_visual": render_visual,
        "scene": scene_visual,
        "plan": plan_slice,
        "studio_html": html_digest,
        "scripts": script_hashes,
        "builtins": builtin_hashes,
        "assets": asset_hashes,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return {
        "digest": digest,
        "short_key": digest[:16],
        "scene_key": sk,
        "scoped_shots": scoped_shots_used,
        "global_timeline_sensitive": global_sensitive,
    }


class SceneRenderCache:
    """Disk-backed content-addressed store for rendered per-scene H.264 MP4 chunks."""

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = Path(cache_dir).resolve()

    def _safe_prefix(self, scene_key: str, digest: str) -> str:
        safe_sk = re.sub(r"[^a-zA-Z0-9_-]+", "_", scene_key)[:40] or "scene"
        return f"{safe_sk}_{digest[:16]}"

    def entry_paths(self, scene_key: str, digest: str) -> tuple[Path, Path]:
        stem = self._safe_prefix(scene_key, digest)
        return self.cache_dir / f"{stem}.mp4", self.cache_dir / f"{stem}.json"

    def lookup(self, scene_key: str, digest: str) -> Path | None:
        """Return cached MP4 path if present and verified, else None."""
        mp4_path, meta_path = self.entry_paths(scene_key, digest)
        if not mp4_path.is_file() or not meta_path.is_file():
            return None
        try:
            if mp4_path.stat().st_size <= 0:
                return None
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if meta.get("schema_version") != SCENE_CACHE_VERSION:
            return None
        if meta.get("digest") != digest or meta.get("scene_key") != scene_key:
            return None
        return mp4_path

    def store(self, scene_key: str, digest: str, rendered_mp4: Path, meta: dict[str, Any]) -> Path:
        """Atomically persist a rendered scene chunk MP4 + metadata into the cache."""
        src = Path(rendered_mp4).resolve()
        if not src.is_file() or src.stat().st_size <= 0:
            raise FileNotFoundError(f"Cannot cache missing or empty scene chunk: {src}")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        mp4_path, meta_path = self.entry_paths(scene_key, digest)

        # Atomic copy into cache_dir then replace
        fd_mp4, tmp_mp4_name = tempfile.mkstemp(prefix=".tmp_chunk_", suffix=".mp4", dir=self.cache_dir)
        os.close(fd_mp4)
        tmp_mp4 = Path(tmp_mp4_name)
        try:
            shutil.copy2(src, tmp_mp4)
            os.replace(tmp_mp4, mp4_path)
        except BaseException:
            tmp_mp4.unlink(missing_ok=True)
            raise

        record = {
            "schema_version": SCENE_CACHE_VERSION,
            "scene_key": scene_key,
            "digest": digest,
            "size_bytes": mp4_path.stat().st_size,
            "created_at": round(time.time(), 3),
            **meta,
        }
        fd_meta, tmp_meta_name = tempfile.mkstemp(prefix=".tmp_meta_", suffix=".json", dir=self.cache_dir)
        os.close(fd_meta)
        tmp_meta = Path(tmp_meta_name)
        try:
            tmp_meta.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp_meta, meta_path)
        except BaseException:
            tmp_meta.unlink(missing_ok=True)
            raise
        return mp4_path

    def inspect(self) -> dict[str, Any]:
        """Return cache inventory summary."""
        if not self.cache_dir.is_dir():
            return {"cache_dir": str(self.cache_dir), "entries": 0, "total_bytes": 0}
        mp4s = sorted(self.cache_dir.glob("*.mp4"))
        total_bytes = sum(p.stat().st_size for p in mp4s if p.is_file())
        return {
            "cache_dir": str(self.cache_dir),
            "entries": len(mp4s),
            "total_bytes": total_bytes,
            "total_mb": round(total_bytes / (1024 * 1024), 3),
        }

    def clear(self) -> int:
        """Remove all cached scene chunks and metadata files, returning count removed."""
        if not self.cache_dir.is_dir():
            return 0
        removed = 0
        for item in self.cache_dir.iterdir():
            if item.is_file() and item.suffix in (".mp4", ".json"):
                item.unlink(missing_ok=True)
                removed += 1
        return removed
