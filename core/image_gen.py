"""
core/image_gen.py
------------------
Downloads validated vertical scene images and creates a local poster fallback.
"""

import logging
import random
import textwrap
import time
import urllib.parse
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

logger = logging.getLogger(__name__)
REQUEST_TIMEOUT = 25


def download_image(
    prompt: str,
    output_path_or_scene=1,
    output_dir: str = "temp",
    width: int = 1080,
    height: int = 1920,
    **kwargs,
) -> str:
    """Fetch one scene image, falling back to a styled local poster if needed."""
    if width <= 0 or height <= 0:
        raise ValueError("Image dimensions must be positive.")

    if isinstance(output_path_or_scene, (str, Path)) and (
        str(output_path_or_scene).lower().endswith((".jpg", ".jpeg", ".png"))
        or "/" in str(output_path_or_scene)
        or "\\" in str(output_path_or_scene)
    ):
        output_path = Path(output_path_or_scene)
    else:
        scene_num = kwargs.get("scene_number", output_path_or_scene)
        output_path = Path(output_dir) / f"scene_{scene_num}.jpg"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean_prompt = " ".join((prompt or "").split()) or "A cinematic scene"
    short_prompt = " ".join(clean_prompt.split()[:22])
    encoded_prompt = urllib.parse.quote(short_prompt, safe="")
    seed = random.randint(10, 99999)

    sources = (
        (
            "Pollinations (vertical)",
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width=720&height=1280&seed={seed}&nologo=true",
        ),
        (
            "Pollinations (default)",
            f"https://image.pollinations.ai/prompt/{encoded_prompt}",
        ),
        ("Pollinations mirror", f"https://pollinations.ai/p/{encoded_prompt}"),
        ("Picsum", f"https://picsum.photos/seed/{seed}/1080/1920"),
    )
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "Chrome/125.0.0.0 Safari/537.36"
        )
    }

    for index, (source_name, url) in enumerate(sources):
        try:
            response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()

            # PIL rejects HTML error pages; verify also catches truncated images.
            with Image.open(BytesIO(response.content)) as downloaded:
                downloaded.verify()
            with Image.open(BytesIO(response.content)) as downloaded:
                image = downloaded.convert("RGB")

            if image.getbbox() is None:
                raise ValueError("Downloaded image is completely black or blank.")

            image = ImageOps.fit(
                image,
                (width, height),
                method=Image.Resampling.LANCZOS,
            )
            image.save(output_path, "JPEG", quality=92)
            logger.info(
                "[image_gen] Saved %s image (%sx%s) to %s",
                source_name,
                width,
                height,
                output_path,
            )
            return str(output_path)
        except Exception as exc:
            logger.warning(
                "[image_gen] %s source %s/%s failed: %s",
                source_name,
                index + 1,
                len(sources),
                exc,
            )
            if index < len(sources) - 1:
                time.sleep(1)

    logger.warning(
        "[image_gen] All image sources failed for %s; creating a local poster card.",
        output_path,
    )
    _create_styled_poster(short_prompt, str(output_path), width, height)
    return str(output_path)


def _create_styled_poster(
    prompt: str, output_path: str, width: int, height: int
) -> None:
    """Create a locally generated, nonblank poster for a scene."""
    image = Image.new("RGB", (width, height), color=(30, 40, 80))
    draw = ImageDraw.Draw(image)

    for y in range(height):
        progress = y / max(height - 1, 1)
        color = (
            int(45 + progress * 90),
            int(25 + progress * 50),
            int(95 + progress * 110),
        )
        draw.line([(0, y), (width, y)], fill=color)

    draw.rectangle(
        [60, 120, width - 60, height - 120],
        outline=(255, 215, 0),
        width=max(1, width // 180),
    )
    wrapped_text = "\n".join(textwrap.wrap(prompt, width=26))
    try:
        font = ImageFont.truetype("arial.ttf", max(16, width // 22))
    except OSError:
        font = ImageFont.load_default()

    draw.multiline_text(
        (width // 9, height // 2 - 150),
        wrapped_text,
        fill=(255, 255, 255),
        font=font,
        spacing=16,
    )
    image.save(output_path, "JPEG", quality=92)


generate_image_for_scene = download_image
