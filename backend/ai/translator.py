import json
from typing import Any, Callable, Coroutine, Dict, List, Optional

import httpx


async def translate_batch_openai_compatible(
    texts: List[str],
    *,
    source_language: str,
    target_language: str,
    api_key: str,
    base_url: str = "https://api.openai.com/v1",
    model: str = "gpt-4o-mini",
) -> List[str]:
    """Context-aware batch subtitle translation via OpenAI-compatible chat completions."""
    prompt = (
        f"Translate the following numbered subtitle lines from {source_language} to {target_language}. "
        "Keep translations natural for spoken dubbing, preserve character names, and return ONLY a JSON array of strings "
        "with the exact same length and order.\n\n"
        + json.dumps(texts, ensure_ascii=False)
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
                        "content": "You are a professional film subtitle & dubbing translator.",
                    },
                    {"role": "user", "content": prompt},
                ],
            },
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        # Strip markdown fences if present
        if content.startswith("```"):
            content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        parsed = json.loads(content)
        if isinstance(parsed, list) and len(parsed) == len(texts):
            return [str(x).strip() for x in parsed]
        raise ValueError("LLM returned mismatched subtitle translation count")


def translate_batch_nmt(
    texts: List[str],
    *,
    source_language: str,
    target_language: str,
) -> List[str]:
    """Translate a batch of subtitle lines using deep-translator GoogleTranslator."""
    try:
        from deep_translator import GoogleTranslator
    except ImportError as exc:
        raise RuntimeError(
            "deep-translator is not installed. Install with: pip install deep-translator"
        ) from exc

    src = "auto" if not source_language or source_language == "auto" else source_language
    translator = GoogleTranslator(source=src, target=target_language)
    results: List[str] = []
    for line in texts:
        stripped = line.strip()
        if not stripped:
            results.append("")
        else:
            results.append(translator.translate(stripped) or stripped)
    return results


async def translate_segments(
    segments: List[Dict[str, Any]],
    *,
    source_language: str = "auto",
    target_language: str = "km",
    api_key: Optional[str] = None,
    batch_size: int = 20,
    on_progress: Optional[Callable[[float, str], Coroutine[Any, Any, None]]] = None,
) -> List[Dict[str, Any]]:
    """Translate subtitle segments in batches while preserving timestamps and speakers."""
    if not segments:
        return []

    translated_segments = [dict(seg) for seg in segments]
    total = len(translated_segments)

    for start_idx in range(0, total, batch_size):
        end_idx = min(start_idx + batch_size, total)
        batch_texts = [
            str(s.get("text") or s.get("original_text") or "")
            for s in translated_segments[start_idx:end_idx]
        ]

        if api_key:
            translated_batch = await translate_batch_openai_compatible(
                batch_texts,
                source_language=source_language,
                target_language=target_language,
                api_key=api_key,
            )
        else:
            translated_batch = translate_batch_nmt(
                batch_texts,
                source_language=source_language,
                target_language=target_language,
            )

        for offset, trans_text in enumerate(translated_batch):
            translated_segments[start_idx + offset]["translated_text"] = trans_text

        if on_progress:
            await on_progress(
                end_idx / total,
                f"Step 8: Translated {end_idx}/{total} segments -> {target_language}",
            )

    return translated_segments
