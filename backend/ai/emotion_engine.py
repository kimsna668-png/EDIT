from typing import Any, Dict, List

SUPPORTED_EMOTIONS: List[str] = [
    "Happy",
    "Sad",
    "Angry",
    "Fear",
    "Excited",
    "Surprised",
    "Serious",
    "Romantic",
    "Whispering",
    "Crying",
    "Neutral",
]

# Maps KIKSMA emotion labels to Azure SSML mstts:express-as style names
AZURE_STYLE_MAP: Dict[str, str] = {
    "Happy": "cheerful",
    "Sad": "sad",
    "Angry": "angry",
    "Fear": "terrified",
    "Excited": "excited",
    "Surprised": "excited",
    "Serious": "serious",
    "Romantic": "affectionate",
    "Whispering": "whispering",
    "Crying": "sad",
    "Neutral": "general",
}

PROVIDER_CAPABILITIES: Dict[str, Dict[str, Any]] = {
    "edge_tts": {
        "name": "Edge TTS (Khmer Natural)",
        "supports_khmer": True,
        "supports_emotion": False,
        "supports_pitch": True,
        "supports_speed": True,
        "supported_emotions": ["Neutral"],
    },
    "azure_speech": {
        "name": "Azure AI Speech",
        "supports_khmer": True,
        "supports_emotion": True,  # Only for voices that declare StyleList
        "supports_pitch": True,
        "supports_speed": True,
        "supported_emotions": SUPPORTED_EMOTIONS,
    },
    "google_cloud_tts": {
        "name": "Google Cloud TTS",
        "supports_khmer": True,
        "supports_emotion": False,
        "supports_pitch": True,
        "supports_speed": True,
        "supported_emotions": ["Neutral"],
    },
    "mms_tts_khm": {
        "name": "Meta MMS-TTS Khmer (Local)",
        "supports_khmer": True,
        "supports_emotion": False,
        "supports_pitch": False,
        "supports_speed": True,
        "supported_emotions": ["Neutral"],
    },
}

_EMOTION_KEYWORDS: Dict[str, tuple[str, ...]] = {
    "Angry": ("angry", "hate", "furious", "stop it", "shut up", "ខឹង", "ស្អប់"),
    "Sad": ("sad", "sorry", "miss you", "alone", "lost", "សោកស្តាយ", "កំសត់"),
    "Crying": ("cry", "tears", "sobbing", "please don't leave", "យំ", "ទឹកភ្នែក"),
    "Fear": ("scared", "afraid", "help!", "monster", "run!", "ខ្លាច", "ភ័យ"),
    "Happy": ("happy", "glad", "wonderful", "haha", "love it", "សប្បាយ", "រីករាយ"),
    "Excited": ("amazing!", "awesome!", "we won", "incredible!", "អស្ចារ្យ"),
    "Surprised": ("what?!", "no way", "really?!", "oh my", "មែនឬ"),
    "Romantic": ("i love you", "darling", "forever", "heart", "ស្រឡាញ់"),
    "Whispering": ("quiet", "shh", "whisper", "don't tell", "ស្ងាត់"),
    "Serious": ("listen carefully", "warning", "mission", "truth", "សំខាន់"),
}


def detect_segment_emotion(text: str) -> Dict[str, Any]:
    """Detect emotion from dialogue text using lexical + punctuation cues."""
    lower = text.lower().strip()
    for emotion, keywords in _EMOTION_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return {"emotion": emotion, "confidence": 0.78}
    if lower.endswith("?!"):
        return {"emotion": "Surprised", "confidence": 0.65}
    if lower.endswith("!"):
        return {"emotion": "Excited", "confidence": 0.6}
    return {"emotion": "Neutral", "confidence": 0.9}


def build_azure_ssml(
    *,
    text: str,
    voice: str,
    emotion: str = "Neutral",
    intensity: float = 1.0,
    speed: float = 1.0,
    pitch: float = 0.0,
    voice_supports_style: bool = True,
) -> str:
    """Build Azure SSML; only emits mstts:express-as when voice_supports_style is True."""
    rate_pct = int(round((speed - 1.0) * 100))
    pitch_hz = int(round(pitch))
    prosody = (
        f'<prosody rate="{rate_pct:+d}%" pitch="{pitch_hz:+d}Hz">{text}</prosody>'
    )
    if voice_supports_style and emotion != "Neutral":
        style = AZURE_STYLE_MAP.get(emotion, "general")
        deg = max(0.01, min(2.0, intensity))
        body = (
            f'<mstts:express-as style="{style}" styledegree="{deg:.2f}">'
            f"{prosody}</mstts:express-as>"
        )
    else:
        body = prosody

    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="en-US">'
        f'<voice name="{voice}">{body}</voice></speak>'
    )
