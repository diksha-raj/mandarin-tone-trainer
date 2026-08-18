"""
Generates Mandarin audio for vocab words using edge-tts (free, no API key,
uses Microsoft's neural voices) and caches the result on disk so each word
is only synthesized once.
"""
from pathlib import Path

import edge_tts

AUDIO_DIR = Path(__file__).resolve().parent.parent / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Female voice, standard Mandarin. Swap for "zh-CN-YunxiNeural" (male) if you prefer.
VOICE = "zh-CN-XiaoxiaoNeural"


def audio_path_for(word_id: str) -> Path:
    return AUDIO_DIR / f"{word_id}.mp3"


async def ensure_audio(word_id: str, hanzi: str) -> str:
    """
    Returns a relative URL path to the cached audio file, generating it
    first if it doesn't exist yet.
    """
    path = audio_path_for(word_id)
    if not path.exists():
        communicate = edge_tts.Communicate(hanzi, VOICE)
        await communicate.save(str(path))
    return f"/static/audio/{word_id}.mp3"
