"""
app.py — AutoReels: Faceless AI Shorts / Reels Generator
=========================================================
Streamlit frontend that orchestrates:
  1. Script generation  (Gemini 2.5 Flash)
  2. Voiceover         (edge-tts)
  3. Image generation  (Pollinations.ai)
  4. Video assembly    (MoviePy 1.0.3)
"""

import logging
import math
import os
import shutil
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

logger = logging.getLogger(__name__)

# Patch Pillow ANTIALIAS *before* moviepy is imported anywhere
from PIL import Image
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Load .env if present (local dev convenience)
# ---------------------------------------------------------------------------
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY", "").strip()
if not api_key:
    try:
        secret_api_key = str(st.secrets["GEMINI_API_KEY"]).strip()
    except (KeyError, StreamlitSecretNotFoundError):
        secret_api_key = ""
    if secret_api_key:
        api_key = secret_api_key
        os.environ["GEMINI_API_KEY"] = api_key

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AutoReels – AI Shorts Generator",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* Gradient header */
    .hero-title {
        font-size: 2.6rem;
        font-weight: 800;
        background: linear-gradient(90deg, #FF6B6B, #FFE66D, #4ECDC4);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.2rem;
    }
    .hero-sub {
        text-align: center;
        color: #888;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }
    /* Step badge */
    .step-badge {
        display: inline-block;
        background: linear-gradient(90deg, #667eea, #764ba2);
        color: white;
        border-radius: 20px;
        padding: 2px 14px;
        font-size: 0.82rem;
        font-weight: 600;
        margin-bottom: 4px;
    }
    /* Scene card */
    .scene-card {
        background: #1a1a2e;
        border-left: 4px solid #667eea;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 10px;
        color: #e0e0e0;
    }
    .scene-num {
        font-weight: 700;
        color: #a78bfa;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown('<p class="hero-title">🎬 AutoReels</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-sub">Turn any topic into a viral AI Short / Reel in minutes — 100% free</p>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar — settings
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    st.markdown("---")

    # Optional user-provided key; configured server key is used as fallback
    user_api_key = st.text_input(
        "🔑 Gemini API Key",
        type="password",
        placeholder="Paste your key here",
        help="Optional. Your key is hidden and only used for this session.",
    )
    if user_api_key.strip():
        api_key = user_api_key.strip()
    st.caption("[Get a free Gemini API Key →](https://aistudio.google.com/)")

    # Voice selection
    from core.tts_engine import VOICE_OPTIONS
    voice_label = st.selectbox(
        "🎙️ Voiceover Voice",
        options=list(VOICE_OPTIONS.keys()),
        index=0,
        help="Choose the language and voice for narration.",
    )
    selected_voice = VOICE_OPTIONS[voice_label]

    # Language hint for Gemini
    language = "Hindi" if "Hindi" in voice_label else "English"

    st.markdown("---")
    st.markdown(
        """
        **How it works:**
        1. Enter a topic below
        2. AI writes a 4-5 scene script
        3. Each scene gets a voiceover & image
        4. Everything is stitched into an MP4
        """,
        unsafe_allow_html=False,
    )
    st.markdown("---")
    st.caption("Built with Gemini · edge-tts · Pollinations · MoviePy")

# ---------------------------------------------------------------------------
# Main area — topic input
# ---------------------------------------------------------------------------
col1, col2 = st.columns([3, 1])
with col1:
    topic = st.text_input(
        "🎯 Video Topic",
        placeholder='e.g. "Top 3 Mysterious Temples in India" or "The Rabbit Who Learned to Share"',
        label_visibility="visible",
    )
with col2:
    st.write("")
    st.write("")
    generate_btn = st.button("🚀 Generate Video", type="primary", use_container_width=True)

st.markdown("---")

# ---------------------------------------------------------------------------
# Generation pipeline
# ---------------------------------------------------------------------------
if generate_btn:
    # ── Validation ──────────────────────────────────────────────────────────
    if not topic.strip():
        st.error(" Please enter a video topic first.")
        st.stop()
    if not api_key:
        st.error("❌ Gemini API key is not configured. Set GEMINI_API_KEY in the .env file or Streamlit Secrets.")
        st.stop()

    # ── Fresh temp directory ─────────────────────────────────────────────────
    temp_dir = Path("temp")
    output_dir = Path("output")

    for folder in [temp_dir, output_dir]:
        if folder.exists():
            try:
                if folder.is_dir():
                    shutil.rmtree(folder)
                else:
                    folder.unlink()
            except OSError as e:
                st.warning(f"Could not clean {folder}: {e}")

    temp_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    # ── State containers ─────────────────────────────────────────────────────
    status_box   = st.empty()
    progress_bar = st.progress(0, text="Starting …")
    log_box      = st.empty()

    def update_progress(step: int, total: int, message: str):
        pct = int((step / total) * 100)
        progress_bar.progress(pct, text=message)
        log_box.info(f"**Step {step}/{total}:** {message}")

    try:
        # ════════════════════════════════════════════════════════════════════
        # STEP 1 — Generate script with Gemini
        # ════════════════════════════════════════════════════════════════════
        update_progress(1, 5, "🤖 Generating script with Gemini 2.5 Flash …")
        from core.llm_script import generate_script

        with st.spinner("Gemini is writing your script…"):
            script = generate_script(topic, language, api_key)

        num_scenes = len(script.scenes)
        if num_scenes == 0:
            raise ValueError("The generated script did not contain any scenes.")
        st.success(f"✅ Script ready: **{script.title}** ({num_scenes} scenes)")

        # Display script preview
        with st.expander("📝 Script Preview", expanded=True):
            for scene in script.scenes:
                st.markdown(
                    f'<div class="scene-card">'
                    f'<span class="scene-num">Scene {scene.scene_number}</span><br>'
                    f'<strong>Narration:</strong> {scene.narration_text}<br>'
                    f'<em style="color:#888;font-size:0.85rem;">Image: {scene.image_prompt[:120]}…</em>'
                    f"</div>",
                    unsafe_allow_html=True,
                )

        # ════════════════════════════════════════════════════════════════════
        # STEP 2 — Generate voiceovers (edge-tts)
        # ════════════════════════════════════════════════════════════════════
        update_progress(2, 5, "🎙️ Generating voiceovers with edge-tts …")
        from core.tts_engine import text_to_speech

        audio_paths = []
        audio_durations = []
        tts_cols = st.columns(num_scenes)

        for i, scene in enumerate(script.scenes):
            audio_path = str(temp_dir / f"scene_{i+1}_audio.mp3")
            estimated_duration = max(
                1.0, len(scene.narration_text.split()) / 2.5
            )
            with st.spinner(f"  Voiceover for Scene {scene.scene_number} …"):
                try:
                    path, duration = text_to_speech(
                        text=scene.narration_text,
                        voice=selected_voice,
                        output_path=audio_path,
                    )
                    duration = float(duration)
                    if not Path(path).is_file():
                        raise FileNotFoundError(f"Voiceover was not created: {path}")
                    if not math.isfinite(duration) or duration <= 0:
                        raise ValueError(f"Voiceover has an invalid duration: {duration}")
                except Exception as exc:
                    logger.warning(
                        "[app] Scene %s voiceover failed; video will use silence: %s",
                        scene.scene_number,
                        exc,
                    )
                    audio_paths.append(audio_path)
                    audio_durations.append(estimated_duration)
                    with tts_cols[i]:
                        st.caption(f"Scene {scene.scene_number}")
                        st.warning("Voiceover unavailable; this scene will be silent.")
                else:
                    audio_paths.append(str(path))
                    audio_durations.append(duration)
                    with tts_cols[i]:
                        st.caption(f"Scene {scene.scene_number}")
                        st.audio(path)

        st.success(f"✅ {num_scenes} voiceover clips ready")

        # ════════════════════════════════════════════════════════════════════
        # STEP 3 — Generate images (Pollinations.ai)
        # ════════════════════════════════════════════════════════════════════
        update_progress(3, 5, "🖼️ Generating AI images via Pollinations.ai …")
        from core.image_gen import download_image

        image_paths = []
        img_placeholder = st.empty()

        for i, scene in enumerate(script.scenes):
            image_path = str(temp_dir / f"scene_{i+1}_image.jpg")
            img_placeholder.info(
                f"🎨 Generating image for Scene {scene.scene_number} "
                f"({i+1}/{num_scenes}) — this may take 20-60s …"
            )
            path = download_image(
                prompt=scene.image_prompt,
                output_path=image_path,
            )
            image_paths.append(path)

        img_placeholder.empty()
        st.success(f"✅ {num_scenes} images downloaded")

        # Thumbnail preview
        with st.expander("🖼️ Scene Images", expanded=False):
            thumb_cols = st.columns(num_scenes)
            for i, img_path in enumerate(image_paths):
                with thumb_cols[i]:
                    st.image(img_path, caption=f"Scene {i+1}", use_container_width=True)

        # ════════════════════════════════════════════════════════════════════
        # STEP 4 — Assemble video (MoviePy)
        # ════════════════════════════════════════════════════════════════════
        update_progress(4, 5, "🎬 Assembling final video with MoviePy …")
        from core.video_maker import build_video

        scenes_for_video = [
            {
                "image_path": image_paths[i],
                "audio_path": audio_paths[i],
                "duration": audio_durations[i],
            }
            for i in range(num_scenes)
        ]
        output_path = "output/final_short.mp4"

        with st.spinner("Stitching clips — this may take a minute …"):
            video_path = build_video(scenes_for_video, output_path=output_path)

        # ════════════════════════════════════════════════════════════════════
        # STEP 5 — Display result
        # ════════════════════════════════════════════════════════════════════
        update_progress(5, 5, "✅ Video generation complete!")
        progress_bar.progress(100, text="Done! 🎉")
        log_box.empty()

        st.balloons()
        st.markdown("---")
        st.subheader("🎉 Your AI Short is Ready!")

        col_vid, col_dl = st.columns([2, 1])
        with col_vid:
            st.video(video_path)
        with col_dl:
            st.markdown("### ⬇️ Download")
            st.markdown(f"**Title:** {script.title}")
            st.markdown(f"**Scenes:** {num_scenes}")
            st.markdown(f"**Language:** {language}")
            st.markdown(f"**Voice:** {voice_label}")

            with open(video_path, "rb") as f:
                video_bytes = f.read()
            safe_title = "".join(
                c if c.isalnum() or c in " _-" else "_" for c in script.title
            )[:50]
            st.download_button(
                label="⬇️ Download MP4",
                data=video_bytes,
                file_name=f"{safe_title}.mp4",
                mime="video/mp4",
                type="primary",
                use_container_width=True,
            )

    except Exception as exc:
        progress_bar.empty()
        logger.exception("[app] Video generation failed.")
        st.error(f"❌ Video generation failed: {exc}")
    finally:
        try:
            shutil.rmtree(temp_dir)
        except FileNotFoundError:
            pass
        except OSError as exc:
            logger.warning("[app] Could not clean temporary files: %s", exc)
            st.warning(f"Could not clean temporary files: {exc}")

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#666;font-size:0.8rem;'>"
    "AutoReels · Powered by Gemini 2.5 Flash · edge-tts · Pollinations.ai · MoviePy"
    "</div>",
    unsafe_allow_html=True,
)
