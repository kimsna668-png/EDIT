import re
from typing import Any, Dict, List


def format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def format_vtt_timestamp(seconds: float) -> str:
    return format_srt_timestamp(seconds).replace(",", ".")


def format_ass_timestamp(seconds: float) -> str:
    cs_total = max(0, int(round(seconds * 100)))
    hours, rem = divmod(cs_total, 360_000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def parse_srt_timestamp(ts: str) -> float:
    m = re.match(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})", ts.strip())
    if not m:
        return 0.0
    h, m_, s, ms = (int(x) for x in m.groups())
    return h * 3600 + m_ * 60 + s + ms / 1000.0


def _segment_text(seg: Dict[str, Any], bilingual: bool = False) -> str:
    orig = str(seg.get("text") or seg.get("original_text") or "").strip()
    trans = str(seg.get("translated_text") or "").strip()
    if bilingual and trans:
        return f"{orig}\n{trans}" if orig else trans
    return trans or orig


def export_subtitles(
    segments: List[Dict[str, Any]],
    *,
    fmt: str = "srt",
    bilingual: bool = False,
) -> str:
    fmt = fmt.lower().strip()
    if fmt == "srt":
        blocks = []
        for idx, seg in enumerate(segments, start=1):
            start = format_srt_timestamp(float(seg.get("start", 0.0)))
            end = format_srt_timestamp(float(seg.get("end", 0.0)))
            text = _segment_text(seg, bilingual=bilingual)
            blocks.append(f"{idx}\n{start} --> {end}\n{text}")
        return "\n\n".join(blocks) + ("\n" if blocks else "")

    if fmt == "vtt":
        blocks = ["WEBVTT\n"]
        for seg in segments:
            start = format_vtt_timestamp(float(seg.get("start", 0.0)))
            end = format_vtt_timestamp(float(seg.get("end", 0.0)))
            text = _segment_text(seg, bilingual=bilingual)
            blocks.append(f"{start} --> {end}\n{text}")
        return "\n\n".join(blocks) + "\n"

    if fmt == "ass":
        header = (
            "[Script Info]\n"
            "ScriptType: v4.00+\n"
            "PlayResX: 1920\n"
            "PlayResY: 1080\n\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, BackColour, Bold, Italic, Alignment, MarginV, Encoding\n"
            "Style: Default,Noto Sans Khmer,48,&H00FFFFFF,&H80000000,0,0,2,40,1\n\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )
        lines = []
        for seg in segments:
            start = format_ass_timestamp(float(seg.get("start", 0.0)))
            end = format_ass_timestamp(float(seg.get("end", 0.0)))
            speaker = str(seg.get("speaker", "Speaker 1"))
            text = _segment_text(seg, bilingual=bilingual).replace("\n", "\\N")
            lines.append(f"Dialogue: 0,{start},{end},Default,{speaker},0,0,0,,{text}")
        return header + "\n".join(lines) + "\n"

    if fmt == "txt":
        return "\n".join(_segment_text(seg, bilingual=bilingual) for seg in segments) + "\n"

    raise ValueError(f"Unsupported subtitle format: {fmt}")


def parse_srt(content: str) -> List[Dict[str, Any]]:
    blocks = re.split(r"\r?\n\r?\n+", content.strip())
    segments: List[Dict[str, Any]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        start_str, end_str = [p.strip() for p in lines[1].split("-->", 1)]
        segments.append(
            {
                "index": len(segments) + 1,
                "start": parse_srt_timestamp(start_str),
                "end": parse_srt_timestamp(end_str),
                "text": "\n".join(lines[2:]),
                "speaker": "Speaker 1",
            }
        )
    return segments
