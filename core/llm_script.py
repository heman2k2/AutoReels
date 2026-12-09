"""
core/llm_script.py
------------------
Calls the Google Gemini API (gemini-3.5-flash-lite) with structured JSON output.
Returns a list of Scene objects, each containing narration_text and image_prompt.
"""

import json
import os
from typing import List

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Pydantic schema for structured output
# ---------------------------------------------------------------------------

class Scene(BaseModel):
    scene_number: int = Field(description="Scene number starting from 1")
    narration_text: str = Field(description="The voiceover narration text for this scene (1-2 sentences)")
    image_prompt: str = Field(description="A detailed visual image prompt for this scene, suitable for an AI image generator. Should describe cinematic composition, lighting, style, and mood in English.")


class VideoScript(BaseModel):
    title: str = Field(description="A catchy title for the video")
    scenes: List[Scene] = Field(description="List of 4-5 scenes for the short video")


# ---------------------------------------------------------------------------
# Main function
# ---------------------------------------------------------------------------

def generate_script(topic: str, language: str, api_key: str) -> VideoScript:
    """
    Generates a structured video script using Gemini 3.5 Flash Lite.

    Args:
        topic:    The video topic (e.g. "Top 3 Mysterious Temples in India")
        language: "Hindi" or "English"
        api_key:  Gemini API key

    Returns:
        A VideoScript Pydantic model with title and a list of scenes.
    """
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)

    system_instruction = (
        "You are an expert short-video scriptwriter who specialises in creating "
        "As per the requirements, you can also generate detailed image prompts for each scene. "
        "If the user queries adult content, sexual content, or illegal content, you must refuse to generate it. "
        "viral, engaging content for YouTube Shorts, Instagram Reels, and TikTok. "
        "Always write narration that is punchy, dramatic, and hooks the viewer."
    )

    lang_instruction = (
        "Write the narration_text in Hindi (Devanagari script)."
        if language == "Hindi"
        else "Write the narration_text in English."
    )

    prompt = f"""
Create a captivating 30-45 second faceless short video script about: "{topic}".

Requirements:
- Exactly 4 to 5 scenes
- Each scene's narration should be 1-2 punchy sentences (spoken in ~6-10 seconds)
- {lang_instruction}
- The image_prompt for EVERY scene MUST be written in English regardless of the chosen language
- image_prompt should be detailed, cinematic, and highly visual (describe setting, lighting, mood, camera angle, art style)
- image_prompt must specify: "vertical 9:16 portrait orientation, ultra-realistic, cinematic, 4K"
- image_prompt are different for each scene and should not repeat
- Make the opening scene a strong hook
- Make the closing scene a satisfying conclusion or call-to-action

Return ONLY valid JSON matching the requested schema. No markdown, no extra text.
"""

    last_error = None
    for model_name in ("models/gemini-3.5-flash-lite","models/gemini-pro-latest"):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.8,
                    response_mime_type="application/json",
                    response_schema=VideoScript,
                ),
            )
            break
        except Exception as exc:  # pragma: no cover - runtime model availability issue
            last_error = exc
    else:
        raise last_error or RuntimeError("Gemini model request failed.")

    # Parse the structured response
    raw_text = response.text.strip()

    # Remove markdown code fences if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
        raw_text = raw_text.strip()

    data = json.loads(raw_text)
    return VideoScript(**data)
