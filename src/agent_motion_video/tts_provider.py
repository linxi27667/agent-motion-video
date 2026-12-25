"""Pluggable local TTS provider adapter with Voicebox discovery and graceful offline fallback.

Protocol compatible with Voicebox (MIT License, Copyright (c) 2026 Voicebox Contributors):
  - GET  {base_url}/health
  - GET  {base_url}/v1/audio/voices   (falls back to GET {base_url}/profiles)
  - POST {base_url}/v1/audio/speech   (OpenAI-compatible synchronous audio bytes response)

When Voicebox is offline or not installed, `auto` and `voicebox` (with fallback != 'none')
degrade cleanly to the requested fallback backend (`edge` or `silent`).
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .narration import (
    DEFAULT_RATE,
    DEFAULT_SAMPLE_RATE,
    DEFAULT_VOICE,
    estimate_speaking_duration,
    format_paced_tts_text,
    strip_html_tags,
    synthesize_tts_mp3,
    write_silent_wav,
)

DEFAULT_VOICEBOX_URL = "http://127.0.0.1:17493"
SUPPORTED_TTS_MODES = ("edge", "voicebox", "auto", "silent")
SUPPORTED_TTS_FALLBACKS = ("edge", "silent", "none")


@dataclass(frozen=True)
class VoiceboxProbeResult:
    """Health & voice catalog snapshot returned by probing a local Voicebox server."""

    available: bool
    url: str
    version: str | None = None
    voices: tuple[str, ...] = ()
    error: str | None = None

    def to_dict(self) -> dict:
        return {
            "available": self.available,
            "url": self.url,
            "version": self.version,
            "voices": list(self.voices),
            "error": self.error,
        }


def resolve_voicebox_url(explicit_url: str | None = None) -> str:
    """Normalize Voicebox base URL from explicit flag, env var, or loopback default."""
    raw = (explicit_url or os.environ.get("AMV_VOICEBOX_URL") or DEFAULT_VOICEBOX_URL).strip()
    return raw.rstrip("/")


def _parse_rate_multiplier(rate: str | float | None) -> float:
    """Convert edge-style '+5%' / '-10%' or float speed into a [0.25, 4.0] multiplier."""
    if rate is None:
        return 1.0
    if isinstance(rate, (int, float)):
        return max(0.25, min(4.0, float(rate)))
    text = str(rate).strip()
    if text.endswith("%"):
        try:
            pct = float(text[:-1])
            return max(0.25, min(4.0, 1.0 + pct / 100.0))
        except ValueError:
            return 1.0
    try:
        return max(0.25, min(4.0, float(text)))
    except ValueError:
        return 1.0


def _http_get_json(url: str, timeout_sec: float = 1.5) -> dict | list:
    req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        raw = resp.read()
    return json.loads(raw.decode("utf-8"))


def list_voicebox_voices(base_url: str | None = None, *, timeout_sec: float = 2.0) -> list[str]:
    """Query voice IDs/names from Voicebox `/v1/audio/voices` (fallback `/profiles`)."""
    root = resolve_voicebox_url(base_url)
    for endpoint in ("/v1/audio/voices", "/profiles"):
        try:
            payload = _http_get_json(f"{root}{endpoint}", timeout_sec=timeout_sec)
        except (OSError, ValueError, urllib.error.URLError):
            continue
        items = payload.get("data", []) if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
        names: list[str] = []
        for item in items:
            if isinstance(item, dict):
                vid = item.get("id") or item.get("name")
                if vid and str(vid) not in names:
                    names.append(str(vid))
            elif isinstance(item, str) and item not in names:
                names.append(item)
        if names:
            return names
    return []


def probe_voicebox(
    base_url: str | None = None,
    *,
    timeout_sec: float = 1.5,
    include_voices: bool = True,
) -> VoiceboxProbeResult:
    """Probe a local Voicebox server without raising on connection errors or timeouts."""
    root = resolve_voicebox_url(base_url)
    try:
        data = _http_get_json(f"{root}/health", timeout_sec=timeout_sec)
        version = None
        if isinstance(data, dict):
            raw_v = data.get("version") or data.get("app_version")
            version = str(raw_v) if raw_v is not None else None
        voices = tuple(list_voicebox_voices(root, timeout_sec=timeout_sec)) if include_voices else ()
        return VoiceboxProbeResult(available=True, url=root, version=version, voices=voices)
    except Exception as exc:
        return VoiceboxProbeResult(available=False, url=root, error=str(exc))


def synthesize_voicebox_audio(
    text: str,
    out_path: Path,
    *,
    base_url: str | None = None,
    voice: str = "",
    model: str = "tts-1",
    speed: float = 1.0,
    instructions: str | None = None,
    response_format: str = "wav",
    timeout_sec: float = 60.0,
    auto_pace: bool = True,
) -> Path:
    """Synthesize speech audio bytes from a running Voicebox OpenAI-compatible endpoint."""
    root = resolve_voicebox_url(base_url)
    cleaned = strip_html_tags(text)
    payload_text = format_paced_tts_text(cleaned) if auto_pace else cleaned.strip()
    if not payload_text:
        raise ValueError("Cannot synthesize empty narration text.")

    body: dict = {
        "model": model,
        "input": payload_text,
        "response_format": response_format,
        "speed": max(0.25, min(4.0, float(speed))),
    }
    if voice:
        body["voice"] = voice
    if instructions:
        body["instructions"] = instructions

    headers = {
        "Content-Type": "application/json",
        "X-Voicebox-Client-Id": "agent-motion-video",
    }
    api_key = os.environ.get("AMV_VOICEBOX_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        f"{root}/v1/audio/speech",
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(f"{out_path.suffix}.part")
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            audio_bytes = resp.read()
        if not audio_bytes:
            raise RuntimeError(f"Voicebox returned empty audio payload from {root}/v1/audio/speech")
        tmp_path.write_bytes(audio_bytes)
        os.replace(tmp_path, out_path)
    finally:
        tmp_path.unlink(missing_ok=True)
    return out_path


def resolve_tts_backend(
    requested_mode: str,
    *,
    voicebox_url: str | None = None,
    fallback: str = "edge",
    timeout_sec: float = 1.5,
) -> tuple[str, VoiceboxProbeResult | None]:
    """Resolve effective TTS backend ('edge', 'voicebox', or 'silent') with graceful degradation."""
    if requested_mode not in SUPPORTED_TTS_MODES:
        raise ValueError(
            f"Unsupported tts_mode '{requested_mode}' (expected one of {SUPPORTED_TTS_MODES})."
        )
    if fallback not in SUPPORTED_TTS_FALLBACKS:
        raise ValueError(
            f"Unsupported tts fallback '{fallback}' (expected one of {SUPPORTED_TTS_FALLBACKS})."
        )
    if requested_mode in {"edge", "silent"}:
        return requested_mode, None

    probe = probe_voicebox(voicebox_url, timeout_sec=timeout_sec)
    if probe.available:
        return "voicebox", probe

    if requested_mode == "auto":
        effective = "edge" if fallback == "none" else fallback
        return effective, probe

    # requested_mode == "voicebox"
    if fallback == "none":
        raise RuntimeError(
            f"Voicebox TTS server unreachable at {probe.url} ({probe.error}). "
            "Start Voicebox locally, set AMV_VOICEBOX_URL, or use --tts-fallback edge|silent."
        )
    print(
        f"[amv] Voicebox unreachable at {probe.url} ({probe.error}); falling back to '{fallback}'.",
        file=sys.stderr,
    )
    return fallback, probe


def estimate_word_marks(text: str, duration_sec: float) -> list[list]:
    """Generate monotonic proportional word marks when a local TTS backend omits WordBoundary events."""
    cleaned = strip_html_tags(text).strip()
    if not cleaned or duration_sec <= 0:
        return []
    tokens = [tok for tok in _tokenize_words(cleaned) if tok]
    if not tokens:
        return [[cleaned, 0.0, round(duration_sec, 4)]]
    weights = [max(0.5, float(len(tok))) for tok in tokens]
    total_w = sum(weights)
    marks: list[list] = []
    cursor = 0.0
    for tok, w in zip(tokens, weights, strict=True):
        dur = duration_sec * (w / total_w)
        marks.append([tok, round(cursor, 4), round(dur, 4)])
        cursor += dur
    return marks


def _tokenize_words(text: str) -> list[str]:
    import re

    return re.findall(r"[A-Za-z0-9_.\-+]+|[\u4e00-\u9fff]|[^\s]", text)


def synthesize_with_provider(
    text: str,
    out_path: Path,
    *,
    tts_mode: str = "edge",
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    auto_pace: bool = True,
    voicebox_url: str | None = None,
    voicebox_voice: str = "",
    voicebox_model: str = "tts-1",
    voicebox_instructions: str | None = None,
    fallback: str = "edge",
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    skip_probe: bool = False,
) -> tuple[Path, str]:
    """Synthesize speech using the resolved provider and return (audio_path, actual_backend)."""
    if skip_probe and tts_mode in {"edge", "voicebox", "silent"}:
        backend = tts_mode
    else:
        backend, _ = resolve_tts_backend(
            tts_mode,
            voicebox_url=voicebox_url,
            fallback=fallback,
        )
    if backend == "silent":
        est = max(0.35, estimate_speaking_duration(text, lead_in_sec=0.0, tail_pad_sec=0.0))
        target = out_path.with_suffix(".wav")
        return write_silent_wav(target, duration_sec=est, sample_rate=sample_rate), "silent"

    if backend == "voicebox":
        target = out_path.with_suffix(".wav")
        try:
            speed = _parse_rate_multiplier(rate)
            synthesize_voicebox_audio(
                text,
                target,
                base_url=voicebox_url,
                voice=voicebox_voice,
                model=voicebox_model,
                speed=speed,
                instructions=voicebox_instructions,
                response_format="wav",
                auto_pace=auto_pace,
            )
            return target, "voicebox"
        except Exception as exc:
            if fallback == "none":
                raise
            print(f"[amv] Voicebox synthesis failed ({exc}); falling back to '{fallback}'.", file=sys.stderr)
            if fallback == "silent":
                est = max(0.35, estimate_speaking_duration(text, lead_in_sec=0.0, tail_pad_sec=0.0))
                return write_silent_wav(target, duration_sec=est, sample_rate=sample_rate), "silent"
            return (
                synthesize_tts_mp3(text=text, out_mp3=out_path, voice=voice, rate=rate, auto_pace=auto_pace),
                "edge",
            )

    return (
        synthesize_tts_mp3(text=text, out_mp3=out_path, voice=voice, rate=rate, auto_pace=auto_pace),
        "edge",
    )
