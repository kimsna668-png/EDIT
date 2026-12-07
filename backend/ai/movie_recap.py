import json
from pathlib import Path
from typing import Any, Callable, Coroutine, Dict, List, Optional

import httpx

from ai.translator import translate_batch_nmt, translate_batch_openai_compatible
from ai.tts_khmer import synthesize_tts

RECAP_STYLES: List[str] = [
    "Short Summary",
    "Detailed Summary",
    "Cinematic Storytelling",
    "YouTube Movie Recap",
    "TikTok Shorts",
    "Episode Summary",
]


def chunk_dialogue_chronologically(
    segments: List[Dict[str, Any]],
    window_seconds: float = 300.0,
) -> List[Dict[str, Any]]:
    """Group timestamped dialogue segments into ordered chronological chunks."""
    ordered = sorted(segments, key=lambda s: float(s.get("start", 0.0)))
    chunks: List[Dict[str, Any]] = []
    if not ordered:
        return chunks

    current_bucket: List[Dict[str, Any]] = []
    bucket_start = float(ordered[0].get("start", 0.0))

    for seg in ordered:
        t = float(seg.get("start", 0.0))
        if current_bucket and (t - bucket_start) >= window_seconds:
            chunks.append(
                {
                    "chunk_index": len(chunks) + 1,
                    "start": bucket_start,
                    "end": float(current_bucket[-1].get("end", t)),
                    "segments": current_bucket,
                }
            )
            current_bucket = []
            bucket_start = t
        current_bucket.append(seg)

    if current_bucket:
        chunks.append(
            {
                "chunk_index": len(chunks) + 1,
                "start": bucket_start,
                "end": float(current_bucket[-1].get("end", bucket_start)),
                "segments": current_bucket,
            }
        )
    return chunks


async def _summarize_chunk_llm(
    chunk: Dict[str, Any],
    *,
    style: str,
    api_key: str,
    base_url: str = "https://api.openai.com/v1",
    model: str = "gpt-4o-mini",
) -> Dict[str, Any]:
    lines = [
        f"[{s.get('start', 0):.1f}s] {s.get('speaker', 'Speaker 1')}: {s.get('text', '')}"
        for s in chunk["segments"]
    ]
    prompt = (
        f"Style: {style}. Chunk #{chunk['chunk_index']} ({chunk['start']:.1f}s - {chunk['end']:.1f}s).\n"
        "STRICT RULES:\n"
        "1. Preserve exact chronological order.\n"
        "2. ONLY state events, characters, and facts explicitly present in the dialogue below. Do NOT invent events.\n"
        "Return JSON with keys: characters (list[str]), events (list[str]), narration (str).\n\n"
        + "\n".join(lines)
    )
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "temperature": 0.2,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a factual chronological movie recap writer.",
                    },
                    {"role": "user", "content": prompt},
                ],
            },
        )
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        return json.loads(raw)


def _summarize_chunk_extractive(chunk: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic chronological summary grounded strictly in observed dialogue."""
    chars = sorted({str(s.get("speaker", "Speaker 1")) for s in chunk["segments"]})
    events: List[str] = []
    for s in chunk["segments"]:
        txt = str(s.get("text", "")).strip()
        if txt:
            events.append(f"[{float(s.get('start', 0.0)):.1f}s] {s.get('speaker', 'Speaker 1')}: {txt}")
    narration = " ".join(
        str(s.get("text", "")).strip() for s in chunk["segments"] if str(s.get("text", "")).strip()
    )
    return {"characters": chars, "events": events, "narration": narration}


async def build_movie_recap(
    *,
    project_id: str,
    segments: List[Dict[str, Any]],
    style: str = "YouTube Movie Recap",
    target_language: str = "km",
    api_key: Optional[str] = None,
    voice: str = "km-KH-SreymomNeural",
    narration_wav_path: Optional[Path] = None,
    on_progress: Optional[Callable[[float, str], Coroutine[Any, Any, None]]] = None,
) -> Dict[str, Any]:
    """Generate a chronological chunk-based movie recap and optional AI narration."""
    chunks = chunk_dialogue_chronologically(segments)
    all_characters: List[str] = []
    all_events: List[str] = []
    narration_parts: List[str] = []

    total = max(1, len(chunks))
    for idx, chunk in enumerate(chunks, start=1):
        if api_key:
            summary = await _summarize_chunk_llm(chunk, style=style, api_key=api_key)
        else:
            summary = _summarize_chunk_extractive(chunk)

        for ch in summary.get("characters", []):
            if ch not in all_characters:
                all_characters.append(ch)
        all_events.extend(summary.get("events", []))
        if summary.get("narration"):
            narration_parts.append(str(summary["narration"]).strip())

        if on_progress:
            await on_progress(
                0.6 * (idx / total),
                f"Analyzed chronological chunk {idx}/{total}",
            )

    script = "\n\n".join(narration_parts)
    if target_language and target_language != "en" and narration_parts:
        if on_progress:
            await on_progress(0.75, f"Translating recap narration to {target_language}")
        if api_key:
            translated_parts = await translate_batch_openai_compatible(
                narration_parts,
                source_language="auto",
                target_language=target_language,
                api_key=api_key,
            )
        else:
            translated_parts = translate_batch_nmt(
                narration_parts,
                source_language="auto",
                target_language=target_language,
            )
        script = "\n\n".join(translated_parts)

    audio_out: Optional[str] = None
    if narration_wav_path is not None and script.strip():
        if on_progress:
            await on_progress(0.9, "Generating AI recap narration audio")
        await synthesize_tts(
            text=script,
            voice=voice,
            output_path=narration_wav_path,
            output_format="wav",
        )
        audio_out = str(narration_wav_path)

    return {
        "project_id": project_id,
        "style": style,
        "target_language": target_language,
        "chunk_count": len(chunks),
        "characters": all_characters,
        "events": all_events,
        "narration_script": script,
        "narration_audio_path": audio_out,
    }
