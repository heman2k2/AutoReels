python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt# AutoReels 🎬 — Faceless AI Shorts / Reels Generator

> Turn any topic into a viral YouTube Short, Instagram Reel, or TikTok video in minutes — **100% free, no paid APIs required**.

---

## ✨ What It Does

Enter a single topic (e.g. *"Top 3 Mysterious Temples in India"*) and AutoReels will automatically:

1. **Write a 4-5 scene script** with narration + image prompts using **Gemini 2.5 Flash**
2. **Generate realistic voiceovers** (Hindi or English) using **edge-tts**
3. **Create stunning vertical images** (1080×1920) using **Pollinations.ai** (no API key needed)
4. **Stitch everything** into a 30-45 second `.mp4` with a Ken Burns zoom effect using **MoviePy**
5. **Preview & download** the final video directly in the browser

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/your-username/AutoReels.git
cd AutoReels
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> [!IMPORTANT]
> `moviepy==1.0.3` and `Pillow==9.5.0` are pinned intentionally. Do **not** upgrade them or you will hit `Image.ANTIALIAS` deprecation errors and MoviePy v2 API breaking changes.

### 4. Set your Gemini API key

Copy `.env.example` to `.env` and fill in your key:

```bash
cp .env.example .env
# Edit .env and add your key
```

Get a **free** Gemini API key at: https://aistudio.google.com/

> [!NOTE]
> You can also paste the key directly in the Streamlit sidebar — no `.env` file needed.

### 5. Run the app

```bash
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

---

## 📁 Project Structure

```
AutoReels/
├── app.py                  # Streamlit UI (main entry point)
├── requirements.txt        # Pinned dependencies
├── .env.example            # Environment variable template
├── README.md               # This file
├── core/
│   ├── __init__.py
│   ├── llm_script.py       # Gemini script generation (structured JSON)
│   ├── tts_engine.py       # edge-tts voiceover synthesis
│   ├── image_gen.py        # Pollinations.ai image downloader
│   └── video_maker.py      # MoviePy video assembly + Ken Burns
├── temp/                   # Auto-created; cleared on each run
└── output/                 # Final MP4 saved here
```

---

## 🎙️ Available Voices

| Label | Voice Name | Language |
|-------|-----------|----------|
| Hindi - Male (Madhur) | `hi-IN-MadhurNeural` | Hindi 🇮🇳 |
| Hindi - Female (Swara) | `hi-IN-SwaraNeural` | Hindi 🇮🇳 |
| English - Male (Christopher) | `en-US-ChristopherNeural` | English 🇺🇸 |
| English - Female (Jenny) | `en-US-JennyNeural` | English 🇺🇸 |
| English - Male (Guy) | `en-US-GuyNeural` | English 🇺🇸 |

---

## ☁️ Deployment

### Streamlit Cloud (Free)

1. Push the repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) → New App
3. Select your repo and set `app.py` as the entry point
4. Add `GEMINI_API_KEY` in **Secrets** (Settings → Secrets)
5. Click **Deploy**

> [!TIP]
> Add `packages.txt` with `ffmpeg` if Streamlit Cloud doesn't bundle it automatically.

### Hugging Face Spaces (Free)

1. Create a new Space with **Streamlit SDK**
2. Upload all project files
3. Add `GEMINI_API_KEY` in Space **Secrets**
4. HF Spaces automatically runs `streamlit run app.py`

---

## ⚙️ Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | — | **Required.** Your Google Gemini API key |

---

## 🧰 Tech Stack

| Component | Library | Why |
|-----------|---------|-----|
| UI | Streamlit | Fast, beautiful Python web UI |
| LLM | google-genai (Gemini 2.5 Flash) | Best free structured JSON output |
| TTS | edge-tts | Free, realistic Microsoft neural voices |
| Images | Pollinations.ai | Free AI image API, no key needed |
| Video | MoviePy 1.0.3 | Reliable Python video editing |
| Encoding | imageio-ffmpeg | Bundled FFmpeg, no install needed |

---

## 🐛 Troubleshooting

**`Image.ANTIALIAS` error:**
Ensure `Pillow==9.5.0` is installed. If using a different version, the code auto-patches `Image.ANTIALIAS = Image.LANCZOS`.

**`moviepy` import errors:**
Ensure you are on `moviepy==1.0.3`, not v2.x.

**Pollinations.ai timeout:**
The free image API can be slow (20-60s per image). This is normal. The app retries 3 times automatically.

**Hindi text not generating:**
Gemini responds in Hindi only when a Hindi voice is selected. If the output is in English, switch to a Hindi voice in the sidebar.

---

## 📄 License

MIT — free to use, modify, and distribute.
