# Antigravity AI Video Studio

## About

A **100% local AI video editing studio + multi-agent orchestration** to create, cut, caption, and animate **YouTube, Reels/Shorts/TikTok, tutorials, vlogs, and motion graphics** videos simply by chatting with AI — featuring reference video reverse-engineering, word-level audio synchronization, **HyperFrames / Remotion / Three.js** animations, and on-demand asset generation.

<video src="assets/showcase.mp4" controls width="100%"></video>

*[Watch the presentation video (`assets/showcase.mp4`)](assets/showcase.mp4)*

A **100% local and free** skill pack and workflow (Mac, Windows, and Linux) designed for creators to edit **YouTube videos, vlogs, gameplay, tutorials, Reels/Shorts/TikTok, and motion graphics** — with full visual preview and review in **HyperFrames**.

No subscriptions, no paid APIs required, with a **clean neutral visual style by default** (easy to adapt to your brand or any reference video) and zero complicated timeline tools to learn.

---

## How It Works (3 Simple Steps)

1. **Install in one sentence:** open Antigravity (or Claude Code, Cursor, Codex) in a folder and send:
   > `Install the skills and environment from this repository: https://github.com/PedroJVDV/antigravity-ai-video-studio`
2. **Place your footage in `projects/my-video/raw/`** *(if you record screen/game and camera as separate files in OBS or [OpenScreen](https://github.com/getopenscreen/openscreen), the AI automatically switches between fullscreen camera and circular bubble!).*
3. **Chat with the AI in plain language:** it removes silences and speech mistakes, builds custom motion graphics, applies real zooms, levels the audio, and **opens the live preview in HyperFrames** so you can watch, request tweaks in chat, and only then export the final video.

---

## Supported Video Formats

- **YouTube / Talking Head:** dynamic cuts, smooth framing alternation on cuts, explanatory motion graphics (comparisons, charts, diagrams, kinetic typography), and background music with automatic ducking.
- **Vlogs & Lifestyle:** cleans up stumbles without cutting the atmosphere/scenery, soft background music preserving ambient sound, and clean titles.
- **Gameplay & Reactions:** removes dead air while keeping plays and reactions, quick facecam zooms, and fast extraction of highlight clips for Shorts/Reels/TikTok.
- **Tutorials & Screen Recordings:** dynamic camera (fullscreen intro/outro + open circular bubble during demos), short chapters, and real zooms on key clicks.
- **Short-Form Vertical (`9:16`):** Reels, Shorts, and TikTok from scratch or automatically reframed from long-form videos, with animated on-screen captions.
- **Custom Motion Graphics:** comparisons, data bars, animated diagrams, optional 3D, and adaptation to any reference video you provide.

---

## Example Prompts

- **Edit a YouTube / Vlog / Gameplay video:**
  > *"Edit the video in `projects/my-video/raw/`. Remove dead air and speech mistakes, add clean motion graphics on key points, add soft background music, and open the preview for me to review."*
- **Edit a tutorial (separate screen + camera):**
  > *"Edit `projects/lesson-01/raw/screen.mp4` and `cam.mp4`. Open and close with me fullscreen, circular bubble during the lesson, zoom in on key clicks, and export captions as an SRT file for YouTube."*
- **Edit in the style of YOUR reference:**
  > *"Edit `projects/my-video/raw/video.mp4` using emerald green as the accent color (or using this reference video/screenshot as the style guide)."*

---

## Included Skills & Integrations

- **Local Video Editing & Audio:** `video-editor-method`, `rea-video`, `sound-fx-for-video`, `watch`
- **Motion Graphics & 3D:** `hyperframes-motion-library`, `animejs`, `remotion-*`, `threejs-*`
- **AI Media & Production:** `scenario-*`, `varg-*`, `ai-tech-news-video`, `product-intro-video`
