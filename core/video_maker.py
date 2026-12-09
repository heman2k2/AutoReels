"""
core/video_maker.py
--------------------
Assembles scene images and narration into a 1080x1920, 24 FPS MP4.
"""

import logging
import math
from pathlib import Path
from typing import List, Tuple, Union

import numpy as np
from PIL import Image, ImageOps

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS  # type: ignore[attr-defined]

from moviepy.editor import (
    AudioClip,
    AudioFileClip,
    ImageClip,
    concatenate_videoclips,
    vfx,
)

logger = logging.getLogger(__name__)

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24
ZOOM_RATIO = 0.05
TRANSITION_DURATION = 0.6
DEFAULT_SCENE_DURATION = 5.0


def _make_zoomed_clip(image_path: str, duration: float) -> ImageClip:
    """Create an exact-size image clip with a gentle center zoom."""
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Scene image not found: {image_path}")

    with Image.open(path) as source:
        image = ImageOps.fit(
            source.convert("RGB"),
            (VIDEO_WIDTH, VIDEO_HEIGHT),
            method=Image.Resampling.LANCZOS,
        )
    base_frame = np.asarray(image, dtype=np.uint8)
    base_clip = ImageClip(base_frame).set_duration(duration)

    def zoom_filter(get_frame, t):
        progress = min(max(t / max(duration, 0.001), 0.0), 1.0)
        zoom = 1.0 + ZOOM_RATIO * progress
        new_width = int(VIDEO_WIDTH * zoom)
        new_height = int(VIDEO_HEIGHT * zoom)

        frame_image = Image.fromarray(get_frame(t))
        resized = frame_image.resize(
            (new_width, new_height), Image.Resampling.LANCZOS
        )
        frame = np.asarray(resized, dtype=np.uint8)
        x_offset = (new_width - VIDEO_WIDTH) // 2
        y_offset = (new_height - VIDEO_HEIGHT) // 2
        return frame[
            y_offset : y_offset + VIDEO_HEIGHT,
            x_offset : x_offset + VIDEO_WIDTH,
        ]

    return base_clip.fl(zoom_filter).set_fps(FPS)


def _make_silent_audio(duration: float) -> AudioClip:
    """Create stereo silence so a missing voiceover does not drop the scene."""
    def silent_frame(t):
        if np.isscalar(t):
            return np.zeros(2, dtype=np.float32)
        return np.zeros((len(t), 2), dtype=np.float32)

    return AudioClip(silent_frame, duration=duration, fps=44100)


def _load_scene_audio(audio_path: str, fallback_duration: float, scene_number: int):
    """Load narration, replacing a missing/unreadable track with silence."""
    try:
        if not audio_path or not Path(audio_path).is_file():
            raise FileNotFoundError(audio_path or "No audio path supplied")
        audio_clip = AudioFileClip(audio_path)
        if (
            audio_clip.duration is None
            or not math.isfinite(audio_clip.duration)
            or audio_clip.duration <= 0
        ):
            audio_clip.close()
            raise ValueError(f"Audio has invalid duration: {audio_path}")
        return audio_clip, max(audio_clip.duration, 0.5)
    except FileNotFoundError as exc:
        logger.warning(
            "[video_maker] Scene %s voiceover is missing (%s); using %.2fs of silence.",
            scene_number,
            exc,
            fallback_duration,
        )
    except (OSError, ValueError) as exc:
        logger.warning(
            "[video_maker] Scene %s voiceover could not be read (%s); "
            "using %.2fs of silence.",
            scene_number,
            exc,
            fallback_duration,
        )
    duration = max(fallback_duration, 0.5)
    return _make_silent_audio(duration), duration


def _unpack_scene(item: Union[Tuple[str, str], dict], index: int):
    """Accept the legacy (image, audio) tuple and richer scene dictionaries."""
    if isinstance(item, dict):
        image_path = item.get("image_path")
        audio_path = item.get("audio_path")
        duration = item.get("duration", DEFAULT_SCENE_DURATION)
    elif isinstance(item, (tuple, list)) and len(item) >= 2:
        image_path, audio_path = item[:2]
        duration = item[2] if len(item) > 2 else DEFAULT_SCENE_DURATION
    else:
        raise ValueError(f"Scene {index + 1} must contain an image and audio path.")

    if not image_path:
        raise ValueError(f"Scene {index + 1} has no image path.")
    try:
        duration = float(duration)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Scene {index + 1} has an invalid fallback duration.") from exc
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Scene {index + 1} fallback duration must be positive.")
    return str(image_path), str(audio_path or ""), duration


def build_video(
    scenes: List[Union[Tuple[str, str], dict]],
    output_path: str = "output/final_short.mp4",
) -> str:
    """Combine all scene assets with fades and overlapping visual crossfades."""
    if not scenes:
        raise ValueError("At least one scene is required to build a video.")

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    Path("temp").mkdir(parents=True, exist_ok=True)

    video_clips = []
    audio_clips = []
    final_video = None

    try:
        durations = []
        for index, item in enumerate(scenes):
            image_path, audio_path, fallback_duration = _unpack_scene(item, index)
            audio_clip, duration = _load_scene_audio(
                audio_path, fallback_duration, index + 1
            )
            audio_clips.append(audio_clip)
            video_clip = _make_zoomed_clip(image_path, duration).set_audio(audio_clip)
            video_clips.append(video_clip)
            durations.append(duration)
            logger.info(
                "[video_maker] Prepared scene %s: image=%s, duration=%.2fs",
                index + 1,
                image_path,
                duration,
            )

        shortest_scene = min(durations)
        fade_duration = min(0.5, shortest_scene / 2)
        transition_duration = (
            min(TRANSITION_DURATION, shortest_scene / 2)
            if len(video_clips) > 1
            else 0
        )

        edited_clips = []
        for index, clip in enumerate(video_clips):
            clip = clip.fx(vfx.fadein, fade_duration).fx(
                vfx.fadeout, fade_duration
            )
            if index > 0 and transition_duration > 0:
                clip = clip.crossfadein(transition_duration)
            edited_clips.append(clip)

        logger.info("[video_maker] Concatenating %s scenes.", len(edited_clips))
        final_video = concatenate_videoclips(
            edited_clips,
            method="compose",
            padding=-transition_duration,
        )
        final_video.write_videofile(
            str(destination),
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile=str(
                destination.with_name(f"{destination.stem}.temp_audio.m4a")
            ),
            remove_temp=True,
            preset="ultrafast",
            ffmpeg_params=["-pix_fmt", "yuv420p", "-crf", "23"],
        )
    finally:
        if final_video is not None:
            final_video.close()
        for clip in video_clips:
            clip.close()
        for audio_clip in audio_clips:
            audio_clip.close()

    logger.info("[video_maker] Video saved to %s", destination)
    return str(destination)


create_video = build_video
