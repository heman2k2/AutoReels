"""
core/tts_engine.py
------------------
Async edge-tts wrapper that converts narration text to MP3 audio.
Returns the audio file path and the duration of the clip in seconds.
"""

import asyncio
import os
import time
from pathlib import Path
from typing import Tuple

import edge_tts


# ---------------------------------------------------------------------------
# Voice map
# ---------------------------------------------------------------------------

VOICE_OPTIONS = {
    "Hindi - Male (Madhur)":   "hi-IN-MadhurNeural",
    "Hindi - Female (Swara)":  "hi-IN-SwaraNeural",
    "English - Male (Christopher)":  "en-US-ChristopherNeural",
    "English - Female (Jenny)":      "en-US-JennyNeural",
    "English - Male (Guy)":          "en-US-GuyNeural",
}


# ---------------------------------------------------------------------------
# Core TTS function
# ---------------------------------------------------------------------------

async def _synthesize(text: str, voice: str, output_path: str) -> None:
    """Runs edge-tts synthesis and saves to output_path."""
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(output_path)


def text_to_speech(
    text: str,
    voice: str,
    output_path: str,
) -> Tuple[str, float]:
    """
    Synchronous wrapper around the async edge-tts call.

    Args:
        text:        The narration text to speak.
        voice:       edge-tts voice name (e.g. 'hi-IN-MadhurNeural').
        output_path: Full path where the MP3 will be saved.

    Returns:
        (output_path, duration_seconds)
    """
    # Run async function in a new event loop (safe in threads/Streamlit)
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_synthesize(text, voice, output_path))
    finally:
        loop.close()

    # Get audio duration using moviepy AudioFileClip
    from moviepy.editor import AudioFileClip
    clip = AudioFileClip(output_path)
    duration = clip.duration
    clip.close()

    return output_path, duration


def get_audio_duration(audio_path: str) -> float:
    """Returns the duration of an audio file in seconds."""
    from moviepy.editor import AudioFileClip
    clip = AudioFileClip(audio_path)
    dur = clip.duration
    clip.close()
    return dur
